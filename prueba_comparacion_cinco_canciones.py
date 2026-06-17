#!/usr/bin/env python3
"""Compara los modos rapido y normal en las ultimas cincuenta guardadas."""

from __future__ import annotations

import os
import re
import sqlite3
import time
import unicodedata
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor

try:
    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter
except ImportError as exc:
    raise SystemExit(
        "Falta openpyxl. Instala la dependencia con: "
        "python -m pip install openpyxl"
    ) from exc

from analizador_jerarquico.lotes import DB_PATH, _actualizar_rango_fechas
from analizador_jerarquico.modelo_emocional import (
    leer_descartadas,
    limpiar_letra_cruda,
)
from analizador_jerarquico.pipeline import (
    analizar_texto_jerarquico,
    crear_clasificador,
)
from analizador_jerarquico.rapido import analizar_texto_rapido


BASE_DIR = os.path.dirname(__file__)
OUT_DIR = os.path.join(BASE_DIR, "resultados_prueba_ultimas_50_canciones")
LIMITE_CANCIONES = 50
META_FIELDS = [
    "db_ultimo_id",
    "spotify_track_id",
    "nombre",
    "artista",
    "album",
    "primera_reproduccion",
    "ultima_reproduccion",
    "reproducciones",
]


def top_claves(resumen: dict, limite: int = 3) -> list[str]:
    return [
        parte.split(":", 1)[0].strip()
        for parte in str(resumen.get("top_emociones", "")).split(";")[:limite]
        if parte.strip()
    ]


def resumen_normal(resultado: dict) -> dict:
    return next(
        (
            fila
            for fila in resultado["cancion"]
            if fila.get("modo") == "narrativo"
        ),
        resultado["cancion"][0],
    )


def metadata(cancion: dict) -> dict:
    return {
        campo: cancion.get(campo, "")
        for campo in META_FIELDS
    }


def cargar_ultimas_guardadas_desde_db(
        db_path: str = DB_PATH,
        limite: int | None = None) -> list[dict]:
    """Obtiene tracks unicos desde las filas mas recientes guardadas."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"No se encontro la base: {db_path}")

    descartadas = leer_descartadas()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT id, spotify_track_id, nombre, artista, album,
               fecha_reproduccion, letra
        FROM canciones
        WHERE letra IS NOT NULL
          AND letra != ''
          AND COALESCE(usar_en_matriz, 1) = 1
        ORDER BY id DESC
    """)

    agrupadas: dict[str, dict] = {}
    orden = []
    for row in cur.fetchall():
        track_id = str(row["spotify_track_id"] or "").strip()
        if not track_id or track_id in descartadas:
            continue

        letra = limpiar_letra_cruda(row["letra"] or "")
        if len(letra) < 20:
            continue

        if track_id not in agrupadas:
            agrupadas[track_id] = {
                "db_ultimo_id": row["id"],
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


def clave_titulo(cancion: dict) -> str:
    return normalizar_texto(cancion.get("nombre") or "")


def normalizar_texto(texto: str) -> str:
    texto = str(texto or "").strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def clave_titulo_equivalencia(cancion: dict) -> str:
    texto = str(cancion.get("nombre") or "").strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"\([^)]*\)", " ", texto)
    texto = re.sub(r"\s+-\s+.*$", " ", texto)
    return normalizar_texto(texto)


def tokens_letra(cancion: dict) -> set[str]:
    return {
        token
        for token in normalizar_texto(cancion.get("letra") or "").split()
        if len(token) > 2
    }


def similitud_letra(cancion: dict, referencia: dict) -> tuple[float, float, float]:
    tokens_cancion = tokens_letra(cancion)
    tokens_referencia = tokens_letra(referencia)
    if not tokens_cancion or not tokens_referencia:
        return 0.0, 0.0, 0.0
    comunes = len(tokens_cancion & tokens_referencia)
    union = len(tokens_cancion | tokens_referencia)
    menor = min(len(tokens_cancion), len(tokens_referencia))
    mayor = max(len(tokens_cancion), len(tokens_referencia))
    return comunes / union, comunes / menor, comunes / mayor


def canciones_equivalentes(cancion: dict, referencia: dict) -> bool:
    track_id = str(cancion.get("spotify_track_id") or "")
    referencia_id = str(referencia.get("spotify_track_id") or "")
    if track_id and track_id == referencia_id:
        return True

    titulo = clave_titulo(cancion)
    titulo_referencia = clave_titulo(referencia)
    titulo_base = clave_titulo_equivalencia(cancion)
    titulo_base_referencia = clave_titulo_equivalencia(referencia)
    artista = normalizar_texto(cancion.get("artista") or "")
    artista_referencia = normalizar_texto(referencia.get("artista") or "")
    titulo_compatible = (
        titulo == titulo_referencia
        or (
            titulo_base
            and titulo_base == titulo_base_referencia
        )
        or (
            artista
            and artista == artista_referencia
            and titulo_base
            and titulo_base == titulo_base_referencia
        )
    )
    if not titulo_compatible:
        return False

    jaccard, cobertura_menor, cobertura_mayor = similitud_letra(
        cancion,
        referencia,
    )
    return (
        jaccard >= 0.82
        or (
            cobertura_menor >= 0.94
            and cobertura_mayor >= 0.70
        )
    )


def buscar_reutilizable(
        cancion: dict,
        cache: list[tuple[dict, str]]) -> tuple[dict, str] | None:
    for referencia, track_id in cache:
        if canciones_equivalentes(cancion, referencia):
            return referencia, track_id
    return None


def enriquecer_filas(
        cancion: dict,
        metodo: str,
        filas: Iterable[dict]) -> list[dict]:
    meta = metadata(cancion)
    return [
        {**meta, "metodo_analisis": metodo, **fila}
        for fila in filas
    ]


def analizar_rapido(cancion: dict, classifier) -> tuple[dict, float]:
    inicio = time.perf_counter()
    resultado = analizar_texto_rapido(cancion["letra"], classifier)
    return resultado, time.perf_counter() - inicio


def analizar_normal(cancion: dict, classifier) -> tuple[dict, float]:
    inicio = time.perf_counter()
    resultado = analizar_texto_jerarquico(
        cancion["letra"],
        metadata=metadata(cancion),
        classifier=classifier,
    )
    return resultado, time.perf_counter() - inicio


def construir_comparacion(
        cancion: dict,
        rapido: dict,
        normal: dict,
        segundos_rapido: float,
        segundos_normal: float) -> dict:
    resumen_r = rapido["cancion"][0]
    resumen_n = resumen_normal(normal)
    top_r = top_claves(resumen_r)
    top_n = top_claves(resumen_n)
    inferencias_normal = (
        sum(
            1
            for fila in normal["frases"]
            if float(fila.get("peso_frase") or 0.0) > 0
        )
        + (2 * len(normal["estrofas"]))
    )
    return {
        **metadata(cancion),
        "segundos_rapido": round(segundos_rapido, 3),
        "segundos_normal": round(segundos_normal, 3),
        "aceleracion": round(
            segundos_normal / max(segundos_rapido, 0.001),
            2,
        ),
        "inferencias_rapido": rapido["inferencias"],
        "inferencias_normal_estimadas": inferencias_normal,
        "bloques_totales": rapido["bloques_totales"],
        "bloques_rapidos": rapido["bloques_analizados"],
        "top_real_rapido": resumen_r["emocion_top_real"],
        "top_real_rapido_pct": resumen_r["emocion_top_real_pct"],
        "top_real_normal": resumen_n["emocion_top_real"],
        "top_real_normal_pct": resumen_n["emocion_top_real_pct"],
        "coincide_top_real": int(
            resumen_r["emocion_top_real"] == resumen_n["emocion_top_real"]
        ),
        "top3_rapido": " / ".join(top_r),
        "top3_normal": " / ".join(top_n),
        "coincidencias_top3": len(set(top_r) & set(top_n)),
        "narrativa_rapida": resumen_r["modo_narrativo"],
        "narrativa_normal": resumen_n["modo_narrativo"],
        "coincide_narrativa": int(
            resumen_r["modo_narrativo"] == resumen_n["modo_narrativo"]
        ),
        "estado_rapido": resumen_r["estado_semantico"],
        "estado_normal": resumen_n["estado_semantico"],
    }


def campos_ordenados(filas: list[dict], preferidos: list[str]) -> list[str]:
    campos = []
    vistos = set()
    for campo in preferidos:
        if any(campo in fila for fila in filas):
            campos.append(campo)
            vistos.add(campo)
    for fila in filas:
        for campo in fila:
            if campo not in vistos:
                campos.append(campo)
                vistos.add(campo)
    return campos


def valor_excel(valor):
    if valor is None:
        return ""
    if isinstance(valor, (dict, list, tuple, set)):
        return str(valor)
    if isinstance(valor, str) and valor.startswith("="):
        return "'" + valor
    return valor


def crear_excel(
        ruta: str,
        nombre_hoja: str,
        filas: list[dict],
        preferidos: list[str]):
    workbook = Workbook()
    hoja = workbook.active
    hoja.title = nombre_hoja
    if not filas:
        hoja["A1"] = "Sin resultados"
        workbook.save(ruta)
        return

    campos = campos_ordenados(filas, preferidos)
    hoja.append(campos)
    for fila in filas:
        hoja.append([valor_excel(fila.get(campo, "")) for campo in campos])

    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = (
        f"A1:{get_column_letter(len(campos))}{hoja.max_row}"
    )
    for indice, campo in enumerate(campos, start=1):
        valores = [
            str(hoja.cell(fila, indice).value or "")
            for fila in range(1, min(hoja.max_row, 100) + 1)
        ]
        longitud = max(len(valor) for valor in valores)
        ancho = min(max(longitud + 2, 12), 48)
        if campo in {"letra", "texto", "contexto", "lectura_narrativa"}:
            ancho = 48
        hoja.column_dimensions[get_column_letter(indice)].width = ancho
    workbook.save(ruta)


def preparar_salida():
    os.makedirs(OUT_DIR, exist_ok=True)
    for nombre in os.listdir(OUT_DIR):
        if nombre.lower().endswith(".xlsx"):
            os.remove(os.path.join(OUT_DIR, nombre))


def guardar_fuentes(canciones: list[dict]):
    crear_excel(
        os.path.join(OUT_DIR, "canciones_fuente.xlsx"),
        "Canciones",
        [
            {
                **metadata(cancion),
                "titulo_normalizado": clave_titulo(cancion),
                "titulo_equivalencia": clave_titulo_equivalencia(cancion),
                "letra": cancion["letra"],
            }
            for cancion in canciones
        ],
        [*META_FIELDS, "titulo_normalizado", "titulo_equivalencia", "letra"],
    )


def guardar_resultados_rapidos(
        resumenes: list[dict],
        impactantes: list[dict],
        bloques: list[dict]):
    crear_excel(
        os.path.join(OUT_DIR, "resumen_rapido.xlsx"),
        "Resumen rapido",
        resumenes,
        [*META_FIELDS, "metodo_analisis", "modo"],
    )
    crear_excel(
        os.path.join(OUT_DIR, "frases_impactantes_rapido.xlsx"),
        "Impactantes rapido",
        impactantes,
        [
            *META_FIELDS,
            "metodo_analisis",
            "rango_impacto",
            "estrofa",
            "frase",
            "texto",
        ],
    )
    crear_excel(
        os.path.join(OUT_DIR, "bloques_rapidos.xlsx"),
        "Bloques rapido",
        bloques,
        [
            *META_FIELDS,
            "metodo_analisis",
            "estrofa",
            "seleccionado",
            "puntuacion_seleccion",
        ],
    )


def guardar_resultados_normales(
        resumenes: list[dict],
        impactantes: list[dict],
        estrofas: list[dict]):
    crear_excel(
        os.path.join(OUT_DIR, "resumen_normal.xlsx"),
        "Resumen normal",
        resumenes,
        [*META_FIELDS, "metodo_analisis", "modo"],
    )
    crear_excel(
        os.path.join(OUT_DIR, "frases_impactantes_normal.xlsx"),
        "Impactantes normal",
        impactantes,
        [
            *META_FIELDS,
            "metodo_analisis",
            "rango_impacto",
            "estrofa",
            "frase",
            "texto",
        ],
    )
    crear_excel(
        os.path.join(OUT_DIR, "estrofas_normal.xlsx"),
        "Estrofas normal",
        estrofas,
        [
            *META_FIELDS,
            "metodo_analisis",
            "estrofa",
            "funcion_narrativa",
            "dominante",
            "dominante_pct",
            "texto",
        ],
    )


def guardar_comparaciones(comparaciones: list[dict]):
    crear_excel(
        os.path.join(OUT_DIR, "comparacion_general.xlsx"),
        "Comparacion",
        comparaciones,
        META_FIELDS,
    )


def procesar_normales(canciones: list[dict], classifier) -> dict:
    resultados = {}
    tiempos = {}
    cache_reutilizables = []
    resumenes = []
    impactantes = []
    estrofas = []
    for indice, cancion in enumerate(canciones, start=1):
        descripcion = f"{cancion['artista']} - {cancion['nombre']}"
        track_id = cancion["spotify_track_id"]
        reutilizable = buscar_reutilizable(cancion, cache_reutilizables)
        if reutilizable:
            referencia, referencia_id = reutilizable
            normal = resultados[referencia_id]
            segundos = 0.0
            print(
                f"[{indice}/{LIMITE_CANCIONES}] Completo reutilizado por "
                f"letra/titulo: {descripcion} <= "
                f"{referencia['artista']} - {referencia['nombre']}"
            )
        else:
            print(f"[{indice}/{LIMITE_CANCIONES}] Completo: {descripcion}")
            normal, segundos = analizar_normal(cancion, classifier)
            cache_reutilizables.append((cancion, track_id))
        resultados[track_id] = normal
        tiempos[track_id] = segundos
        resumenes.extend(
            enriquecer_filas(cancion, "normal", normal["cancion"])
        )
        impactantes.extend(
            enriquecer_filas(
                cancion,
                "normal",
                normal["frases_impactantes"],
            )
        )
        estrofas.extend(
            enriquecer_filas(cancion, "normal", normal["estrofas"])
        )
        guardar_resultados_normales(
            resumenes,
            impactantes,
            estrofas,
        )
        print(f"  Completo disponible ({segundos:.2f}s)")
    return {
        "resultados": resultados,
        "tiempos": tiempos,
    }


def main():
    canciones = cargar_ultimas_guardadas_desde_db(
        limite=LIMITE_CANCIONES,
    )
    if len(canciones) != LIMITE_CANCIONES:
        raise SystemExit(
            f"Solo se encontraron {len(canciones)} canciones elegibles; "
            f"se necesitan {LIMITE_CANCIONES}"
        )

    preparar_salida()
    guardar_fuentes(canciones)
    print(f"Carpeta de resultados: {OUT_DIR}")
    print("Origen canciones: ultimas filas guardadas en moodtracker.db por id DESC")

    inicio_carga = time.perf_counter()
    classifier = crear_clasificador()
    segundos_carga = time.perf_counter() - inicio_carga

    resumenes_rapidos = []
    impactantes_rapidos = []
    bloques = []
    rapidos_por_id = {}
    tiempos_rapidos = {}
    cache_rapidos = []

    with ThreadPoolExecutor(max_workers=2) as executor:
        normales_future = executor.submit(
            procesar_normales,
            canciones,
            classifier,
        )
        for indice, cancion in enumerate(canciones, start=1):
            descripcion = f"{cancion['artista']} - {cancion['nombre']}"
            track_id = cancion["spotify_track_id"]
            reutilizable = buscar_reutilizable(cancion, cache_rapidos)
            if reutilizable:
                referencia, referencia_id = reutilizable
                rapido = rapidos_por_id[referencia_id]
                segundos_rapido = 0.0
                print(
                    f"[{indice}/{LIMITE_CANCIONES}] Rapido reutilizado por "
                    f"letra/titulo: {descripcion} <= "
                    f"{referencia['artista']} - {referencia['nombre']}"
                )
            else:
                print(f"[{indice}/{LIMITE_CANCIONES}] Rapido: {descripcion}")
                rapido, segundos_rapido = analizar_rapido(cancion, classifier)
                cache_rapidos.append((cancion, track_id))
            rapidos_por_id[track_id] = rapido
            tiempos_rapidos[track_id] = segundos_rapido
            resumenes_rapidos.extend(
                enriquecer_filas(cancion, "rapido", rapido["cancion"])
            )
            impactantes_rapidos.extend(
                enriquecer_filas(
                    cancion,
                    "rapido",
                    rapido["frases_impactantes"],
                )
            )
            bloques.extend(
                enriquecer_filas(cancion, "rapido", rapido["bloques"])
            )
            guardar_resultados_rapidos(
                resumenes_rapidos,
                impactantes_rapidos,
                bloques,
            )
            print(
                f"  Rapido disponible ({segundos_rapido:.2f}s): {OUT_DIR}"
            )
        normales = normales_future.result()

    comparaciones = []
    for cancion in canciones:
        track_id = cancion["spotify_track_id"]
        rapido = rapidos_por_id[track_id]
        segundos_rapido = tiempos_rapidos[track_id]
        normal = normales["resultados"][track_id]
        segundos_normal = normales["tiempos"][track_id]
        comparacion = construir_comparacion(
            cancion,
            rapido,
            normal,
            segundos_rapido,
            segundos_normal,
        )
        comparacion["segundos_carga_modelo_compartida"] = round(
            segundos_carga,
            3,
        )
        comparaciones.append(comparacion)
    guardar_comparaciones(comparaciones)

    print(f"Excels generados en: {OUT_DIR}")


if __name__ == "__main__":
    main()
