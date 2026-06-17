"""Procesamiento aislado por lotes con cache y salidas CSV.

Este modulo no modifica moodtracker.db ni se conecta a main.py. La base solo
se usa como fuente de letras y metadatos.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Iterable

from . import config
from .clasificacion_contextual import CATEGORIAS_FRASES
from .modelo_emocional import limpiar_letra_cruda, leer_descartadas
from .pipeline import analizar_texto_jerarquico, crear_clasificador


BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "moodtracker.db")
OUT_DIR = os.path.join(BASE_DIR, "resultados_analizador_emocional")
ANALYZER_VERSION = "jerarquico-1.7"

META_FIELDS = [
    "spotify_track_id",
    "nombre",
    "artista",
    "album",
    "primera_reproduccion",
    "ultima_reproduccion",
    "reproducciones",
    "letra_hash",
    "analizador_version",
    "modelo",
    "origen_resultado",
]


def _parse_fecha(valor: str) -> datetime | None:
    if not valor:
        return None
    texto = str(valor)
    if texto.endswith("Z"):
        texto = texto[:-1] + "+00:00"
    try:
        fecha = datetime.fromisoformat(texto)
    except ValueError:
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc)


def hash_letra(letra: str) -> str:
    limpia = limpiar_letra_cruda(letra)
    return hashlib.sha256(limpia.encode("utf-8")).hexdigest()


def _actualizar_rango_fechas(cancion: dict, fecha_texto: str):
    fecha = _parse_fecha(fecha_texto)
    if fecha is None:
        return
    primera = _parse_fecha(cancion.get("primera_reproduccion", ""))
    ultima = _parse_fecha(cancion.get("ultima_reproduccion", ""))
    if primera is None or fecha < primera:
        cancion["primera_reproduccion"] = fecha_texto
    if ultima is None or fecha > ultima:
        cancion["ultima_reproduccion"] = fecha_texto


def cargar_canciones_desde_db(
        db_path: str = DB_PATH,
        horas: int | None = 24,
        limite: int | None = None) -> list[dict]:
    """Obtiene una sola entrada por track y conserva el numero de reproducciones."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"No se encontro la base: {db_path}")

    descartadas = leer_descartadas()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT MAX(fecha_reproduccion) FROM canciones")
    row = cur.fetchone()
    ancla = _parse_fecha(row[0] if row else "")
    inicio = ancla - timedelta(hours=horas) if ancla and horas is not None else None

    cur.execute("""
        SELECT spotify_track_id, nombre, artista, album, fecha_reproduccion, letra
        FROM canciones
        WHERE letra IS NOT NULL
          AND letra != ''
          AND COALESCE(usar_en_matriz, 1) = 1
        ORDER BY fecha_reproduccion DESC
    """)

    agrupadas: dict[str, dict] = {}
    orden = []
    for row in cur.fetchall():
        fecha = _parse_fecha(row["fecha_reproduccion"] or "")
        if inicio and (fecha is None or fecha < inicio or fecha > ancla):
            continue

        track_id = str(row["spotify_track_id"] or "").strip()
        if not track_id or track_id in descartadas:
            continue

        letra = limpiar_letra_cruda(row["letra"] or "")
        if len(letra) < 20:
            continue

        if track_id not in agrupadas:
            agrupadas[track_id] = {
                "spotify_track_id": track_id,
                "nombre": row["nombre"] or "",
                "artista": row["artista"] or "",
                "album": row["album"] or "",
                "letra": letra,
                "primera_reproduccion": row["fecha_reproduccion"] or "",
                "ultima_reproduccion": row["fecha_reproduccion"] or "",
                "reproducciones": 0,
            }
            orden.append(track_id)

        cancion = agrupadas[track_id]
        cancion["reproducciones"] += 1
        _actualizar_rango_fechas(cancion, row["fecha_reproduccion"] or "")

    conn.close()
    canciones = [agrupadas[track_id] for track_id in orden]
    return canciones[:limite] if limite else canciones


def _firma_cache(cancion: dict, modelo: str) -> tuple[str, str]:
    letra_hash = hash_letra(cancion["letra"])
    material = "|".join([
        cancion["spotify_track_id"],
        letra_hash,
        ANALYZER_VERSION,
        modelo,
        str(config.FRASES_POR_ESTROFA),
        str(config.TOP_K_FRASE),
        str(config.TOP_K_ESTROFA),
        str(config.PESO_ESTROFA_COMPLETA),
        str(config.PESO_PROMEDIO_FRASES),
        str(config.PESO_CONTEXTO_ESTROFAS),
    ])
    return hashlib.sha256(material.encode("utf-8")).hexdigest(), letra_hash


def _ruta_cache(cache_dir: str, firma: str) -> str:
    return os.path.join(cache_dir, f"{firma}.json")


def _leer_cache(path: str) -> dict | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except (OSError, json.JSONDecodeError):
        return None


def _guardar_cache(path: str, resultado: dict):
    with open(path, "w", encoding="utf-8") as archivo:
        json.dump(resultado, archivo, ensure_ascii=False, indent=2)


def _parse_top_emociones(texto: str) -> list[tuple[str, float]]:
    emociones = []
    for parte in str(texto or "").split(";"):
        match = re.match(r"\s*([a-z0-9_]+)\s*:\s*([0-9.]+)%", parte)
        if match:
            emociones.append((match.group(1), float(match.group(2))))
    return emociones


def _metadata_salida(cancion: dict, letra_hash: str, modelo: str, origen: str) -> dict:
    return {
        "spotify_track_id": cancion["spotify_track_id"],
        "nombre": cancion.get("nombre", ""),
        "artista": cancion.get("artista", ""),
        "album": cancion.get("album", ""),
        "primera_reproduccion": cancion.get("primera_reproduccion", ""),
        "ultima_reproduccion": cancion.get("ultima_reproduccion", ""),
        "reproducciones": cancion.get("reproducciones", 1),
        "letra_hash": letra_hash,
        "analizador_version": ANALYZER_VERSION,
        "modelo": modelo,
        "origen_resultado": origen,
    }


def consolidar_canciones(canciones: list[dict]) -> list[dict]:
    """Agrupa entradas repetidas para que cada track se analice una sola vez."""
    consolidadas: dict[str, dict] = {}
    orden = []
    for original in canciones:
        cancion = dict(original)
        track_id = str(cancion.get("spotify_track_id") or "").strip()
        if not track_id:
            continue
        cancion["spotify_track_id"] = track_id
        cancion["letra"] = limpiar_letra_cruda(cancion.get("letra") or "")
        cancion.setdefault("reproducciones", 1)
        cancion.setdefault("primera_reproduccion", "")
        cancion.setdefault("ultima_reproduccion", "")

        if track_id not in consolidadas:
            consolidadas[track_id] = cancion
            orden.append(track_id)
            continue

        actual = consolidadas[track_id]
        actual["reproducciones"] = (
            int(actual.get("reproducciones") or 1)
            + int(cancion.get("reproducciones") or 1)
        )
        _actualizar_rango_fechas(actual, cancion.get("primera_reproduccion", ""))
        _actualizar_rango_fechas(actual, cancion.get("ultima_reproduccion", ""))

        # Si la letra cambio, se conserva la asociada a la reproduccion mas reciente.
        if hash_letra(actual["letra"]) != hash_letra(cancion["letra"]):
            fecha_actual = _parse_fecha(actual.get("ultima_reproduccion", ""))
            fecha_nueva = _parse_fecha(cancion.get("ultima_reproduccion", ""))
            if fecha_nueva and (fecha_actual is None or fecha_nueva >= fecha_actual):
                for campo in ("nombre", "artista", "album", "letra"):
                    actual[campo] = cancion.get(campo, actual.get(campo, ""))

    return [consolidadas[track_id] for track_id in orden]


def procesar_canciones(
        canciones: list[dict],
        out_dir: str = OUT_DIR,
        modelo: str = config.MODELO_ZERO_SHOT,
        reprocesar: bool = False,
        top_categorias: int = 3) -> dict:
    """Procesa canciones unicas y reutiliza el analisis de repeticiones."""
    canciones = consolidar_canciones(canciones)
    out_dir = os.path.abspath(out_dir)
    cache_dir = os.path.join(out_dir, "cache")
    categorias_dir = os.path.join(out_dir, "categorias")
    os.makedirs(cache_dir, exist_ok=True)
    os.makedirs(categorias_dir, exist_ok=True)

    preparados = []
    pendientes = []
    for cancion in canciones:
        firma, letra_hash = _firma_cache(cancion, modelo)
        cache_path = _ruta_cache(cache_dir, firma)
        cache = None if reprocesar else _leer_cache(cache_path)
        item = {
            "cancion": cancion,
            "firma": firma,
            "letra_hash": letra_hash,
            "cache_path": cache_path,
            "resultado": cache,
            "desde_cache": cache is not None,
        }
        preparados.append(item)
        if cache is None:
            pendientes.append(item)

    classifier = crear_clasificador(modelo) if pendientes else None
    for indice, item in enumerate(pendientes, start=1):
        cancion = item["cancion"]
        print(
            f"[Emociones {indice}/{len(pendientes)}] "
            f"{cancion.get('artista', '')} - {cancion.get('nombre', '')}"
        )
        metadata = {
            clave: valor
            for clave, valor in cancion.items()
            if clave != "letra"
        }
        resultado = analizar_texto_jerarquico(
            cancion["letra"],
            metadata=metadata,
            classifier=classifier,
            modelo=modelo,
        )
        item["resultado"] = resultado

    for item in preparados:
        resultado = item["resultado"]
        resultado["metadata"] = {
            clave: valor
            for clave, valor in item["cancion"].items()
            if clave != "letra"
        }
        resultado["cache_info"] = {
            "firma": item["firma"],
            "letra_hash": item["letra_hash"],
            "analizador_version": ANALYZER_VERSION,
            "modelo": modelo,
        }
        _guardar_cache(item["cache_path"], resultado)

    exportacion = _construir_exportacion(preparados, modelo, top_categorias)
    _guardar_exportacion(exportacion, out_dir)
    catalogo = _construir_exportacion(
        _cargar_catalogo_cache(cache_dir, modelo),
        modelo,
        top_categorias,
    )
    _guardar_exportacion(
        catalogo,
        out_dir,
        prefijo="catalogo_",
        guardar_categorias=False,
    )
    return {
        "out_dir": out_dir,
        "canciones": len(preparados),
        "analizadas": len(pendientes),
        "reutilizadas": len(preparados) - len(pendientes),
    }


def _cargar_catalogo_cache(cache_dir: str, modelo: str) -> list[dict]:
    """Reconstruye un catalogo acumulado desde los analisis ya almacenados."""
    por_track = {}
    for nombre in os.listdir(cache_dir):
        if not nombre.endswith(".json"):
            continue
        cache_path = os.path.join(cache_dir, nombre)
        resultado = _leer_cache(cache_path)
        if not resultado:
            continue
        info = resultado.get("cache_info") or {}
        if info.get("analizador_version") != ANALYZER_VERSION:
            continue
        if info.get("modelo") != modelo:
            continue
        metadata = dict(resultado.get("metadata") or {})
        track_id = str(metadata.get("spotify_track_id") or "").strip()
        if not track_id:
            continue

        item = {
            "cancion": metadata,
            "firma": info.get("firma", ""),
            "letra_hash": info.get("letra_hash", ""),
            "cache_path": cache_path,
            "resultado": resultado,
            "desde_cache": True,
        }
        actual = por_track.get(track_id)
        if actual is None:
            por_track[track_id] = item
            continue
        fecha_actual = _parse_fecha(
            actual["cancion"].get("ultima_reproduccion", "")
        )
        fecha_nueva = _parse_fecha(metadata.get("ultima_reproduccion", ""))
        if fecha_nueva and (fecha_actual is None or fecha_nueva >= fecha_actual):
            por_track[track_id] = item
    return list(por_track.values())


def _construir_exportacion(preparados: list[dict], modelo: str, top_categorias: int) -> dict:
    filas_cancion = []
    filas_emociones = []
    filas_estrofas = []
    filas_frases = []
    filas_impactantes = []
    categorias = defaultdict(list)
    narrativas = defaultdict(list)
    baja_confianza = []

    for item in preparados:
        cancion = item["cancion"]
        resultado = item["resultado"]
        origen = "cache" if item["desde_cache"] else "analizado"
        meta = _metadata_salida(cancion, item["letra_hash"], modelo, origen)

        resumen_narrativo = None
        for resumen in resultado.get("cancion", []):
            fila = {**meta, **resumen}
            filas_cancion.append(fila)
            emociones = _parse_top_emociones(resumen.get("top_emociones", ""))
            resumen_confiable = (
                resumen.get("dominante") != "sin_dominante_clara"
                and "baja_confianza" not in resumen.get("estado_semantico", "")
            )
            for posicion, (emocion, porcentaje) in enumerate(emociones, start=1):
                filas_emociones.append({
                    **meta,
                    "modo": resumen.get("modo", ""),
                    "emocion": emocion,
                    "porcentaje": porcentaje,
                    "posicion": posicion,
                    "asignada_categoria": int(
                        resumen.get("modo") == "narrativo"
                        and resumen_confiable
                        and posicion <= top_categorias
                    ),
                })
            if resumen.get("modo") == "narrativo":
                resumen_narrativo = resumen

        resumen_categoria = resumen_narrativo
        if resumen_categoria is None and resultado.get("cancion"):
            resumen_categoria = resultado["cancion"][0]
        estado = (resumen_categoria or {}).get("estado_semantico", "")
        dominante = (resumen_categoria or {}).get("dominante", "")
        clasificacion_confiable = (
            dominante != "sin_dominante_clara"
            and "baja_confianza" not in estado
        )
        if clasificacion_confiable:
            for emocion, porcentaje in _parse_top_emociones(
                    (resumen_categoria or {}).get("top_emociones", ""))[:top_categorias]:
                categorias[emocion].append({
                    **meta,
                    "porcentaje": porcentaje,
                    "estado_semantico": estado,
                })
        else:
            baja_confianza.append({
                **meta,
                "emocion_top_real": (resumen_categoria or {}).get("emocion_top_real", ""),
                "porcentaje": (resumen_categoria or {}).get("emocion_top_real_pct", 0.0),
                "estado_semantico": estado,
            })

        if resumen_narrativo:
            modos = [resumen_narrativo.get("modo_narrativo", "")]
            modos.extend(
                parte.strip()
                for parte in str(resumen_narrativo.get("submodos_narrativos", "")).split("/")
            )
            for modo_narrativo in {modo for modo in modos if modo}:
                narrativas[modo_narrativo].append({
                    **meta,
                    "estado_semantico": estado,
                    "lectura_narrativa": resumen_narrativo.get("lectura_narrativa", ""),
                })

        for estrofa in resultado.get("estrofas", []):
            filas_estrofas.append({**meta, **estrofa})
        for frase in resultado.get("frases", []):
            filas_frases.append({**meta, **frase})
        for frase in resultado.get("frases_impactantes", []):
            filas_impactantes.append({**meta, **frase})

    return {
        "canciones": filas_cancion,
        "emociones": filas_emociones,
        "estrofas": filas_estrofas,
        "frases": filas_frases,
        "impactantes": filas_impactantes,
        "categorias": categorias,
        "narrativas": narrativas,
        "baja_confianza": baja_confianza,
    }


def _guardar_csv(path: str, filas: list[dict]):
    if not filas:
        return
    campos = []
    vistos = set()
    for campo in META_FIELDS:
        if any(campo in fila for fila in filas):
            campos.append(campo)
            vistos.add(campo)
    for fila in filas:
        for campo in fila:
            if campo not in vistos:
                campos.append(campo)
                vistos.add(campo)

    with open(path, "w", encoding="utf-8", newline="") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=campos)
        writer.writeheader()
        for fila in filas:
            writer.writerow({campo: fila.get(campo, "") for campo in campos})


def _guardar_exportacion(
        exportacion: dict,
        out_dir: str,
        prefijo: str = "",
        guardar_categorias: bool = True):
    _guardar_csv(
        os.path.join(out_dir, f"{prefijo}canciones_resumen.csv"),
        exportacion["canciones"],
    )
    _guardar_csv(
        os.path.join(out_dir, f"{prefijo}emociones_canciones.csv"),
        exportacion["emociones"],
    )
    _guardar_csv(
        os.path.join(out_dir, f"{prefijo}estrofas_resumen.csv"),
        exportacion["estrofas"],
    )
    ruta_frases_completas = os.path.join(
        out_dir,
        f"{prefijo}frases_clasificadas.csv",
    )
    if prefijo:
        # El catalogo acumulado conserva solo las frases justificativas.
        if os.path.exists(ruta_frases_completas):
            os.remove(ruta_frases_completas)
    else:
        _guardar_csv(ruta_frases_completas, exportacion["frases"])
    _guardar_csv(
        os.path.join(out_dir, f"{prefijo}frases_impactantes.csv"),
        exportacion["impactantes"],
    )

    if not guardar_categorias:
        return

    categorias = exportacion["categorias"]
    categorias_dir = os.path.join(out_dir, "categorias")
    os.makedirs(categorias_dir, exist_ok=True)
    for categoria in CATEGORIAS_FRASES:
        clave = categoria["clave"]
        ruta = os.path.join(categorias_dir, f"{clave}.txt")
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(
                "spotify_track_id | nombre | artista | album | porcentaje | "
                "reproducciones | estado_semantico\n"
            )
            for fila in sorted(
                    categorias.get(clave, []),
                    key=lambda item: item["porcentaje"],
                    reverse=True):
                archivo.write(
                    f"{fila['spotify_track_id']} | {fila['nombre']} | "
                    f"{fila['artista']} | {fila['album']} | "
                    f"{fila['porcentaje']:.2f} | {fila['reproducciones']} | "
                    f"{fila['estado_semantico']}\n"
                )

    narrativas_dir = os.path.join(out_dir, "narrativas")
    os.makedirs(narrativas_dir, exist_ok=True)
    for modo, filas in exportacion["narrativas"].items():
        nombre_archivo = re.sub(r"[^a-z0-9_]+", "_", modo.lower()).strip("_")
        ruta = os.path.join(narrativas_dir, f"{nombre_archivo}.txt")
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(
                "spotify_track_id | nombre | artista | album | reproducciones | "
                "estado_semantico | lectura_narrativa\n"
            )
            for fila in filas:
                archivo.write(
                    f"{fila['spotify_track_id']} | {fila['nombre']} | "
                    f"{fila['artista']} | {fila['album']} | "
                    f"{fila['reproducciones']} | {fila['estado_semantico']} | "
                    f"{fila['lectura_narrativa']}\n"
                )

    ruta_baja = os.path.join(categorias_dir, "mixto_baja_confianza.txt")
    with open(ruta_baja, "w", encoding="utf-8") as archivo:
        archivo.write(
            "spotify_track_id | nombre | artista | album | emocion_top_real | "
            "porcentaje | reproducciones | estado_semantico\n"
        )
        for fila in exportacion["baja_confianza"]:
            archivo.write(
                f"{fila['spotify_track_id']} | {fila['nombre']} | "
                f"{fila['artista']} | {fila['album']} | "
                f"{fila['emocion_top_real']} | {float(fila['porcentaje']):.2f} | "
                f"{fila['reproducciones']} | {fila['estado_semantico']}\n"
            )


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Procesa letras por lote sin modificar main.py ni moodtracker.db."
    )
    parser.add_argument("--db", default=DB_PATH)
    parser.add_argument("--out-dir", default=OUT_DIR)
    parser.add_argument("--horas", type=int, default=24)
    parser.add_argument(
        "--todas",
        action="store_true",
        help="Procesa todo el historial elegible en lugar de limitarse a una ventana.",
    )
    parser.add_argument("--limite", type=int, default=None)
    parser.add_argument("--modelo", default=config.MODELO_ZERO_SHOT)
    parser.add_argument("--reprocesar", action="store_true")
    parser.add_argument("--top-categorias", type=int, default=3)
    return parser.parse_args(list(argv))


def main(argv: Iterable[str] | None = None):
    args = parse_args(argv or [])
    canciones = cargar_canciones_desde_db(
        db_path=os.path.abspath(args.db),
        horas=None if args.todas else args.horas,
        limite=args.limite,
    )
    print(f"Canciones unicas elegibles: {len(canciones)}")
    resumen = procesar_canciones(
        canciones,
        out_dir=args.out_dir,
        modelo=args.modelo,
        reprocesar=args.reprocesar,
        top_categorias=args.top_categorias,
    )
    print(
        f"Listo: {resumen['analizadas']} analizadas, "
        f"{resumen['reutilizadas']} reutilizadas desde cache."
    )
    print(f"Salidas: {resumen['out_dir']}")


if __name__ == "__main__":
    import sys

    main(sys.argv[1:])
