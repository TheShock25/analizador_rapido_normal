"""Seleccion dinamica de frases que mejor justifican el resultado global."""

from __future__ import annotations

import csv
import re
from collections import Counter

from .clasificacion_contextual import normalizar_simple


def _parse_top_emociones(texto: str) -> list[tuple[str, float]]:
    emociones = []
    for parte in str(texto or "").split(";"):
        match = re.match(r"\s*([a-z0-9_]+)\s*:\s*([0-9.]+)%", parte)
        if match:
            emociones.append((match.group(1), float(match.group(2))))
    return emociones


def _funciones(texto: str) -> set[str]:
    return {
        parte.strip()
        for parte in re.split(r"\s*(?:/|\+)\s*", str(texto or ""))
        if parte.strip() and parte.strip() != "emocion_directa"
    }


def _tokens(texto: str) -> set[str]:
    return {
        token for token in normalizar_simple(texto).split()
        if len(token) > 2
    }


def _similitud(a: str, b: str) -> float:
    tokens_a = _tokens(a)
    tokens_b = _tokens(b)
    if not tokens_a or not tokens_b:
        return 1.0 if normalizar_simple(a) == normalizar_simple(b) else 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def _resumen_narrativo(filas_cancion: list[dict]) -> dict:
    return next(
        (fila for fila in filas_cancion if fila.get("modo") == "narrativo"),
        filas_cancion[0] if filas_cancion else {},
    )


def _narrativas_locales(texto: str, contexto: str) -> set[str]:
    from .core import (
        detectar_advertencia_afectiva,
        detectar_alarde_ego,
        detectar_autoconciencia_problematica,
        detectar_no_compromiso_afectivo,
    )

    narrativas = set()
    if detectar_advertencia_afectiva([texto], contexto):
        narrativas.add("advertencia_afectiva")
    if detectar_alarde_ego([texto], contexto):
        narrativas.add("alarde_ego")
    if detectar_autoconciencia_problematica([texto], contexto):
        narrativas.add("autoconciencia_problematica")
    if detectar_no_compromiso_afectivo([texto], contexto):
        narrativas.add("no_compromiso")
    return narrativas


def seleccionar_frases_impactantes(
        filas_frases: list[dict],
        filas_estrofas: list[dict],
        filas_cancion: list[dict],
        limite: int = 3) -> list[dict]:
    """Elige frases representativas, relevantes y no repetidas."""
    if limite < 1 or not filas_frases:
        return []

    resumen = _resumen_narrativo(filas_cancion)
    emociones_globales = _parse_top_emociones(resumen.get("top_emociones", ""))
    rango_emocion = {
        emocion: max(0.25, 1.0 - (posicion * 0.15))
        for posicion, (emocion, _) in enumerate(emociones_globales)
    }
    narrativas_globales = {
        resumen.get("modo_narrativo", ""),
        *_funciones(resumen.get("submodos_narrativos", "")),
    }
    narrativas_globales.discard("")
    narrativas_globales.discard("no_definido")

    por_estrofa = {
        int(fila.get("estrofa", 0)): fila
        for fila in filas_estrofas
    }
    candidatos = []
    for fila in filas_frases:
        peso = float(fila.get("peso_frase") or 0.0)
        dominante = str(fila.get("dominante") or "")
        texto = str(fila.get("texto") or "").strip()
        if (
            peso <= 0
            or not texto
            or dominante in {"neutral_sin_contenido", "sin_etiqueta"}
        ):
            continue

        estrofa = por_estrofa.get(int(fila.get("estrofa", 0)), {})
        funciones_estrofa = (
            _funciones(estrofa.get("funcion_narrativa", ""))
            | _funciones(estrofa.get("aporte_global", ""))
        )
        coincidencias_locales = (
            narrativas_globales
            & _narrativas_locales(texto, str(fila.get("contexto") or texto))
        )
        coincidencias_estrofa = narrativas_globales & funciones_estrofa
        alineacion_narrativa = (
            1.0 if coincidencias_locales
            else 0.45 if coincidencias_estrofa
            else 0.20 if funciones_estrofa
            else 0.0
        )
        alineacion_emocional = rango_emocion.get(dominante, 0.0)
        fuerza = min(1.0, float(fila.get("dominante_pct") or 0.0) / 30.0)
        calidad = min(1.0, float(estrofa.get("calidad_score") or 0.5))
        peso_estrofa = {
            "alto": 1.0,
            "normal": 0.70,
            "bajo": 0.40,
            "nulo": 0.0,
        }.get(str(estrofa.get("peso_emocional") or ""), 0.55)
        peso_tipo = {
            "nucleo": 1.0,
            "motivo_tematico_repetido": 0.85,
            "soporte": 0.60,
            "fragmento_incompleto": 0.45,
        }.get(str(fila.get("tipo_frase") or ""), 0.65)

        impacto = (
            (0.25 * fuerza)
            + (0.20 * min(1.0, peso))
            + (0.22 * alineacion_narrativa)
            + (0.15 * alineacion_emocional)
            + (0.10 * peso_estrofa)
            + (0.05 * calidad)
            + (0.03 * peso_tipo)
        )
        candidatos.append({
            **fila,
            "_impacto": impacto,
            "_coincidencias_locales": sorted(coincidencias_locales),
            "_coincidencias_estrofa": sorted(coincidencias_estrofa),
            "_alineacion_emocional": alineacion_emocional,
        })

    if not candidatos:
        return []

    frecuencia = Counter(normalizar_simple(item["texto"]) for item in candidatos)
    for item in candidatos:
        repeticiones = frecuencia[normalizar_simple(item["texto"])]
        if repeticiones > 1:
            item["_impacto"] += min(0.05, 0.015 * (repeticiones - 1))

    seleccionados = []
    restantes = sorted(candidatos, key=lambda item: item["_impacto"], reverse=True)
    while restantes and len(seleccionados) < limite:
        mejor = None
        mejor_ajustado = -1.0
        for candidato in restantes:
            similitud = max(
                (_similitud(candidato["texto"], elegido["texto"]) for elegido in seleccionados),
                default=0.0,
            )
            misma_estrofa = any(
                candidato.get("estrofa") == elegido.get("estrofa")
                for elegido in seleccionados
            )
            ajustado = (
                candidato["_impacto"]
                - (0.30 * similitud)
                - (0.12 if misma_estrofa else 0.0)
            )
            if ajustado > mejor_ajustado:
                mejor = candidato
                mejor_ajustado = ajustado
        if mejor is None:
            break
        restantes.remove(mejor)
        if any(_similitud(mejor["texto"], elegido["texto"]) >= 0.82 for elegido in seleccionados):
            continue
        mejor["_impacto_seleccion"] = mejor_ajustado
        seleccionados.append(mejor)

    salida = []
    for posicion, fila in enumerate(seleccionados, start=1):
        motivos = []
        if fila["_coincidencias_locales"]:
            motivos.append(
                "representa " + ", ".join(fila["_coincidencias_locales"])
            )
        elif fila["_coincidencias_estrofa"]:
            motivos.append(
                "forma parte de una estrofa de "
                + ", ".join(fila["_coincidencias_estrofa"])
            )
        if fila["_alineacion_emocional"] > 0:
            motivos.append(f"apoya {fila['dominante']} en el perfil global")
        if not motivos:
            motivos.append("concentra una de las señales emocionales más fuertes")
        salida.append({
            "posicion": posicion,
            "estrofa": fila.get("estrofa", ""),
            "frase": fila.get("frase", ""),
            "texto": fila.get("texto", ""),
            "emocion": fila.get("dominante", ""),
            "porcentaje_emocion": fila.get("dominante_pct", 0.0),
            "tipo_frase": fila.get("tipo_frase", ""),
            "peso_frase": fila.get("peso_frase", 0.0),
            "impacto": round(
                fila.get("_impacto_seleccion", fila["_impacto"]) * 100,
                2,
            ),
            "justificacion": "; ".join(motivos),
        })
    return salida


def guardar_frases_impactantes(path: str, filas: list[dict]):
    campos = [
        "posicion", "estrofa", "frase", "texto", "emocion",
        "porcentaje_emocion", "tipo_frase", "peso_frase",
        "impacto", "justificacion",
    ]
    with open(path, "w", encoding="utf-8", newline="") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=campos)
        writer.writeheader()
        for fila in filas:
            writer.writerow({campo: fila.get(campo, "") for campo in campos})
