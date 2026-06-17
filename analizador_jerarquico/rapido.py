"""Modo rapido experimental para comparar contra el analisis jerarquico completo."""

from __future__ import annotations

from . import config
from .clasificacion_contextual import clasificar_segmento, normalizar_simple
from .core import (
    agregar_funciones_narrativas_cancion,
    agrupar_en_estrofas,
    ajustar_vector_cancion_por_coherencia,
    ajustar_vector_cancion_por_funcion_narrativa,
    ajustar_vector_cancion_por_modo_devastacion,
    ajustar_vector_cancion_por_modo_narrativo,
    ajustar_vector_cancion_por_modo_paradoja,
    ajustar_vector_cancion_por_modo_protesta,
    ajustar_vector_cancion_por_modo_resiliencia,
    ajustar_vector_cancion_por_patrones_afectivos,
    ajustar_vector_coherencia_contextual,
    ajustar_vector_por_consenso_jerarquico,
    calcular_calidad_textual_estrofa,
    combinar_vectores,
    detectar_funcion_narrativa_estrofa,
    detectar_modo_conflicto_relacional,
    detectar_modo_devastacion_interna,
    detectar_modo_protesta_social,
    detectar_modo_resiliencia_amorosa,
    detectar_paradoja_placer_danio,
    evaluar_estado_semantico,
    grupo_emocional,
    lineas_desde_texto,
    modo_paradoja_dominante,
    normalizar_vector,
    peso_emocional_por_funcion,
    texto_con_contenido,
    tipo_y_peso_frase,
    top_vector,
    vector_a_texto,
    vector_desde_etiquetas,
)
from .seleccion_impacto import seleccionar_frases_impactantes


PESO_FUNCION_RAPIDA = {
    "transformacion_positiva": 1.00,
    "autoconciencia_problematica": 1.00,
    "advertencia_afectiva": 0.95,
    "confesion_vulnerable": 0.90,
    "contradiccion_afectiva": 0.88,
    "no_compromiso": 0.82,
    "deseo_sin_apego": 0.76,
    "alarde_ego": 0.66,
    "enumeracion_relacional": 0.55,
    "emocion_directa": 0.45,
    "jerga_fragmentada": 0.20,
    "baja_densidad_semantica": 0.15,
    "coro_repetitivo": 0.08,
    "tarareo_ruido": 0.0,
}


def _penalizacion_paratexto(frases: list[str]) -> float:
    """Detecta bloques tipo ficha/credito para que no dominen el modo rapido."""
    limpias = [frase.strip() for frase in frases if frase.strip()]
    if not limpias:
        return 0.0

    total = len(limpias)
    con_dos_puntos = sum(1 for frase in limpias if ":" in frase)
    tokens = normalizar_simple(" ".join(limpias)).split()
    tokens_por_frase = len(tokens) / max(1, total)
    parentesis = sum(frase.count("(") + frase.count(")") for frase in limpias)
    densidad_parentesis = parentesis / max(1, len(tokens))

    senal_ficha = (con_dos_puntos / total) * 0.75
    if con_dos_puntos >= 2:
        senal_ficha += 0.25
    if con_dos_puntos >= 1 and tokens_por_frase <= 6.0:
        senal_ficha += 0.18
    if densidad_parentesis >= 0.08:
        senal_ficha += 0.12
    return min(0.65, senal_ficha)


def _similitud_textual(a: str, b: str) -> float:
    tokens_a = {
        token for token in normalizar_simple(a).split()
        if len(token) > 2
    }
    tokens_b = {
        token for token in normalizar_simple(b).split()
        if len(token) > 2
    }
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def _similitud_vectorial(
        vector_a: dict[str, float],
        vector_b: dict[str, float]) -> float:
    claves = set(vector_a) | set(vector_b)
    if not claves:
        return 0.0
    normalizado_a = normalizar_vector(vector_a)
    normalizado_b = normalizar_vector(vector_b)
    distancia_total = 0.5 * sum(
        abs(normalizado_a.get(clave, 0.0) - normalizado_b.get(clave, 0.0))
        for clave in claves
    )
    top_a = {clave for clave, _ in top_vector(normalizado_a, 5)}
    top_b = {clave for clave, _ in top_vector(normalizado_b, 5)}
    acuerdo_top = len(top_a & top_b) / max(1, len(top_a | top_b))
    acuerdo_distribucion = max(0.0, 1.0 - distancia_total)
    return (0.65 * acuerdo_distribucion) + (0.35 * acuerdo_top)


def _ajustar_por_consenso_afectivo(
        vector: dict[str, float],
        items: list[dict]) -> dict[str, float]:
    """Modula familias emocionales por acuerdo entre bloques inferidos."""
    if not vector or len(items) < 2:
        return vector

    masas = {"positivo": 0.0, "negativo": 0.0, "ambiguo": 0.0}
    votos = {"positivo": 0.0, "negativo": 0.0}
    peso_total = 0.0
    for item in items:
        fuente = normalizar_vector(item.get("vector") or {})
        if not fuente:
            continue
        peso = max(0.1, float(item.get("frases") or 1.0))
        ranking = top_vector(fuente, 2)
        margen = (
            ranking[0][1] - ranking[1][1]
            if len(ranking) > 1
            else 0.0
        )
        confianza = 0.65 + min(0.35, max(0.0, margen) * 5.0)
        peso *= confianza
        peso_total += peso
        masa_fuente = {"positivo": 0.0, "negativo": 0.0, "ambiguo": 0.0}
        for clave, valor in fuente.items():
            masa_fuente[grupo_emocional(clave)] += valor
        for grupo in masas:
            masas[grupo] += masa_fuente[grupo] * peso
        diferencia = masa_fuente["positivo"] - masa_fuente["negativo"]
        if abs(diferencia) >= 0.025:
            ganador = "positivo" if diferencia > 0 else "negativo"
            votos[ganador] += peso

    if peso_total <= 0:
        return vector
    masas = {grupo: valor / peso_total for grupo, valor in masas.items()}
    votos_validos = votos["positivo"] + votos["negativo"]
    if votos_validos <= 0:
        return vector

    grupo_dominante = (
        "positivo"
        if votos["positivo"] >= votos["negativo"]
        else "negativo"
    )
    grupo_opuesto = (
        "negativo" if grupo_dominante == "positivo" else "positivo"
    )
    proporcion_votos = votos[grupo_dominante] / votos_validos
    ventaja_masa = masas[grupo_dominante] - masas[grupo_opuesto]
    if proporcion_votos < 0.58 or ventaja_masa < 0.025:
        return vector

    fuerza = min(
        1.0,
        ((proporcion_votos - 0.50) * 1.8)
        + (ventaja_masa * 2.5),
    )
    ajustado = dict(vector)
    for clave in list(ajustado):
        grupo = grupo_emocional(clave)
        if grupo == grupo_dominante:
            ajustado[clave] *= 1.0 + (0.55 * fuerza)
        elif grupo == grupo_opuesto:
            ajustado[clave] *= 1.0 - (0.38 * fuerza)
    return normalizar_vector(ajustado)


def _ajustar_mixto_romantico_rapido(vector: dict[str, float]) -> dict[str, float]:
    """Evita que una mezcla romantica nostalgica se vuelva desamor puro."""
    if not vector:
        return vector
    ajustado = dict(vector)
    romance = sum(ajustado.get(clave, 0.0) for clave in {
        "amor", "deseo_anhelo", "cuidado_carino",
        "admiracion_aprecio", "gratitud",
    })
    duelo = sum(ajustado.get(clave, 0.0) for clave in {
        "decepcion_desamor", "melancolia_nostalgia",
        "tristeza", "aceptacion_desapego",
    })
    irritacion = sum(ajustado.get(clave, 0.0) for clave in {
        "molestia_fastidio", "ira", "desaprobacion_rechazo",
    })
    top = top_vector(ajustado, 1)
    if (
        top
        and top[0][0] == "decepcion_desamor"
        and romance >= 0.18
        and duelo >= 0.16
        and romance >= irritacion * 1.20
    ):
        ajustado["decepcion_desamor"] *= 0.72
        ajustado["amor"] = max(ajustado.get("amor", 0.0), romance * 0.34)
        ajustado["deseo_anhelo"] = max(
            ajustado.get("deseo_anhelo", 0.0),
            romance * 0.22,
        )
        ajustado["melancolia_nostalgia"] = max(
            ajustado.get("melancolia_nostalgia", 0.0),
            duelo * 0.24,
        )
    return normalizar_vector(ajustado)


def _perfil_vectorial_items(items: list[dict]) -> dict[str, float]:
    acumulado: dict[str, float] = {}
    peso_total = 0.0
    pesos_emocionales = {
        "alto": 1.0,
        "normal": 0.72,
        "bajo": 0.42,
        "nulo": 0.12,
    }
    for item in items:
        fuente = normalizar_vector(item.get("vector") or {})
        if not fuente:
            continue
        calidad = item.get("calidad_textual") or {}
        peso_emocional = item.get("peso_emocional") or 0.5
        if isinstance(peso_emocional, str):
            peso_emocional = pesos_emocionales.get(
                peso_emocional.lower(),
                0.5,
            )
        peso = (
            max(0.1, float(item.get("frases") or 1.0))
            * max(0.12, float(peso_emocional))
            * max(0.25, float(calidad.get("score") or 0.5))
        )
        peso_total += peso
        for clave, valor in fuente.items():
            acumulado[clave] = acumulado.get(clave, 0.0) + (valor * peso)
    if peso_total <= 0:
        return {}
    return normalizar_vector({
        clave: valor / peso_total
        for clave, valor in acumulado.items()
    })


def _ajustar_conflicto_con_culpa_rapido(
        vector: dict[str, float],
        items: list[dict]) -> dict[str, float]:
    if not vector or not items:
        return vector

    peso_total = 0.0
    peso_conflicto = 0.0
    for item in items:
        peso = max(0.1, float(item.get("frases") or 1.0))
        peso_total += peso
        funciones = set(item.get("funciones_narrativas") or [])
        if funciones & {
            "autoconciencia_problematica",
            "advertencia_afectiva",
            "contradiccion_afectiva",
        }:
            peso_conflicto += peso
    if peso_total <= 0 or (peso_conflicto / peso_total) < 0.45:
        return vector

    perfil = _perfil_vectorial_items(items)
    if not perfil:
        return vector

    culpa = perfil.get("remordimiento_culpa", 0.0)
    molestia = perfil.get("molestia_fastidio", 0.0)
    rechazo = perfil.get("desaprobacion_rechazo", 0.0)
    deseo = perfil.get("deseo_anhelo", 0.0)
    desamor = perfil.get("decepcion_desamor", 0.0)
    vulnerabilidad = perfil.get("verguenza_vulnerabilidad", 0.0)
    irritacion = molestia + rechazo
    conflicto_intimo = culpa + deseo + desamor + vulnerabilidad

    if conflicto_intimo < 0.22 or culpa < molestia * 0.55:
        return vector
    if irritacion > conflicto_intimo * 1.35 and culpa < 0.12:
        return vector

    ajustado = dict(vector)
    fuerza = min(
        1.0,
        ((peso_conflicto / peso_total) - 0.40)
        + max(0.0, conflicto_intimo - irritacion) * 1.6
        + culpa * 1.2,
    )
    for clave in {"molestia_fastidio", "desaprobacion_rechazo", "ira"}:
        if clave in ajustado:
            ajustado[clave] *= 1.0 - (0.34 * fuerza)
    for clave in {"confusion", "nerviosismo_ansiedad"}:
        if clave in ajustado:
            ajustado[clave] *= 1.0 - (0.16 * fuerza)

    ajustado["remordimiento_culpa"] = max(
        ajustado.get("remordimiento_culpa", 0.0),
        culpa * (1.18 + 0.20 * fuerza),
    )
    ajustado["decepcion_desamor"] = max(
        ajustado.get("decepcion_desamor", 0.0),
        desamor * (1.04 + 0.12 * fuerza),
    )
    if deseo >= 0.045:
        ajustado["deseo_anhelo"] = max(
            ajustado.get("deseo_anhelo", 0.0),
            deseo * (1.02 + 0.10 * fuerza),
        )
    return normalizar_vector(ajustado)


def _describir_bloque(estrofa: dict, total_estrofas: int) -> dict:
    frases = estrofa["frases"]
    texto = texto_con_contenido(frases) or estrofa["texto"]
    calidad = calcular_calidad_textual_estrofa(frases)
    funciones = detectar_funcion_narrativa_estrofa(texto, frases, texto)
    pesos_frase = [tipo_y_peso_frase(frase)[1] for frase in frases]
    densidad = min(1.0, len(normalizar_simple(texto).split()) / 28.0)
    relevancia_funcion = max(
        (PESO_FUNCION_RAPIDA.get(funcion, 0.35) for funcion in funciones),
        default=0.35,
    )
    posicion = (estrofa["estrofa"] - 1) / max(1, total_estrofas - 1)
    bono_posicion = 0.10 if posicion >= 0.66 else 0.04 if posicion <= 0.20 else 0.0
    peso_util = sum(pesos_frase) / max(1, len(pesos_frase))
    penalizacion_paratexto = _penalizacion_paratexto(frases)
    puntuacion = (
        (0.35 * relevancia_funcion)
        + (0.25 * float(calidad["score"]))
        + (0.20 * densidad)
        + (0.15 * min(1.0, peso_util))
        + bono_posicion
    )
    puntuacion *= 1.0 - penalizacion_paratexto
    return {
        "estrofa": estrofa["estrofa"],
        "frases": frases,
        "texto": texto,
        "calidad_textual": calidad,
        "funciones_narrativas": funciones,
        "puntuacion_seleccion": puntuacion,
        "penalizacion_paratexto": penalizacion_paratexto,
    }


def seleccionar_bloques_rapidos(
        letra: str,
        frases_por_estrofa: int = config.FRASES_POR_ESTROFA,
        limite: int = 3) -> tuple[list[dict], list[dict]]:
    estrofas = agrupar_en_estrofas(
        lineas_desde_texto(letra),
        frases_por_estrofa,
    )
    candidatos = [
        _describir_bloque(estrofa, len(estrofas))
        for estrofa in estrofas
    ]
    restantes = sorted(
        candidatos,
        key=lambda item: item["puntuacion_seleccion"],
        reverse=True,
    )
    seleccionados = []
    while restantes and len(seleccionados) < limite:
        mejor = max(
            restantes,
            key=lambda item: item["puntuacion_seleccion"] - (
                0.30 * max(
                    (
                        _similitud_textual(item["texto"], elegido["texto"])
                        for elegido in seleccionados
                    ),
                    default=0.0,
                )
            ),
        )
        restantes.remove(mejor)
        if any(
            _similitud_textual(mejor["texto"], elegido["texto"]) >= 0.78
            for elegido in seleccionados
        ):
            continue
        seleccionados.append(mejor)
    return seleccionados, candidatos


def _analizar_texto(classifier, texto: str, top_k: int) -> dict[str, float]:
    etiquetas = clasificar_segmento(
        classifier,
        texto,
        texto,
        threshold=0.0,
        top_k=top_k,
    )
    vector = vector_desde_etiquetas(etiquetas, normalizar=True)
    return ajustar_vector_coherencia_contextual(
        vector,
        texto,
        texto,
        nivel="rapido",
    )


def _crear_item_bloque(bloque: dict, vector: dict[str, float]) -> dict:
    texto = bloque["texto"]
    funciones = bloque["funciones_narrativas"]
    calidad = bloque["calidad_textual"]
    return {
        "estrofa": bloque["estrofa"],
        "texto": texto,
        "frases": max(
            0.5,
            sum(tipo_y_peso_frase(frase)[1] for frase in bloque["frases"]),
        ),
        "vector": vector,
        "modo_conflicto": detectar_modo_conflicto_relacional(texto, texto),
        "modo_devastacion": detectar_modo_devastacion_interna(texto, texto),
        "modo_resiliencia": detectar_modo_resiliencia_amorosa(texto, texto),
        "modo_protesta": detectar_modo_protesta_social(texto, texto),
        "modo_paradoja": detectar_paradoja_placer_danio(texto, texto),
        "funciones_narrativas": funciones,
        "calidad_textual": calidad,
        "peso_emocional": peso_emocional_por_funcion(funciones, calidad),
    }


def _ajustar_vector_global(
        vector: dict[str, float],
        items: list[dict],
        vector_total: dict[str, float],
) -> dict[str, float]:
    fuentes_consenso = [
        {"vector": vector_total, "frases": 2.0},
        *items,
    ]
    vector = ajustar_vector_por_consenso_jerarquico(
        vector,
        fuentes_consenso,
    )
    vector = ajustar_vector_cancion_por_coherencia(normalizar_vector(vector))
    vector = ajustar_vector_cancion_por_modo_narrativo(vector, items)
    vector = ajustar_vector_cancion_por_modo_devastacion(vector, items)
    vector = ajustar_vector_cancion_por_modo_resiliencia(vector, items)
    vector = ajustar_vector_cancion_por_modo_protesta(vector, items)
    vector = ajustar_vector_cancion_por_modo_paradoja(vector, items)
    vector = ajustar_vector_cancion_por_funcion_narrativa(vector, items)
    vector = _ajustar_por_consenso_afectivo(vector, items)
    vector = _ajustar_conflicto_con_culpa_rapido(vector, items)
    vector = ajustar_vector_cancion_por_patrones_afectivos(vector, items)
    return _ajustar_mixto_romantico_rapido(vector)


def analizar_texto_rapido(
        letra: str,
        classifier,
        top_k: int = max(config.TOP_K_ESTROFA, 12),
        bloques_maximos: int = 5) -> dict:
    """Analiza la cancion completa y hasta cinco bloques representativos."""
    lineas = [linea for linea in lineas_desde_texto(letra) if linea.strip()]
    texto_total = " ".join(lineas)
    seleccionados, candidatos = seleccionar_bloques_rapidos(
        letra,
        limite=bloques_maximos,
    )

    vector_total = _analizar_texto(classifier, texto_total, top_k)
    items = []
    for bloque in seleccionados:
        vector = _analizar_texto(classifier, bloque["texto"], top_k)
        bloque["vector"] = vector
        items.append(_crear_item_bloque(bloque, vector))

    pesos_bloque = [
        max(0.10, bloque["puntuacion_seleccion"])
        for bloque in seleccionados
    ]
    suma_bloques = sum(pesos_bloque) or 1.0
    consenso_bloques = combinar_vectores(
        [bloque["vector"] for bloque in seleccionados],
        pesos_bloque,
    )
    acuerdo_global = _similitud_vectorial(
        vector_total,
        consenso_bloques,
    )
    peso_total = 0.28 + (0.27 * acuerdo_global)
    peso_bloques = 1.0 - peso_total
    pesos = [peso_total] + [
        peso_bloques * peso / suma_bloques
        for peso in pesos_bloque
    ]
    vector_global = combinar_vectores(
        [vector_total] + [bloque["vector"] for bloque in seleccionados],
        pesos,
    )
    vector_global = _ajustar_vector_global(
        vector_global,
        items,
        vector_total,
    )

    resumen_narrativo = agregar_funciones_narrativas_cancion(items)
    modo_paradoja = modo_paradoja_dominante(items)
    estado, lectura = evaluar_estado_semantico(
        vector_global,
        modo_paradoja=modo_paradoja,
    )
    top = top_vector(vector_global, 3)
    principal = top[0] if top else ("sin_etiqueta", 0.0)
    margen = top[0][1] - top[1][1] if len(top) > 1 else 1.0
    dominante = principal[0]
    dominante_pct = round(principal[1] * 100, 4)
    if principal[1] < 0.12 or margen < 0.025:
        dominante = "sin_dominante_clara"
        dominante_pct = 0.0
        estado = "mixto_baja_confianza"
        lectura = lectura or "perfil emocional provisional sin dominante fuerte"

    resumen = {
        "modo": "rapido_provisional",
        "dominante": dominante,
        "dominante_pct": dominante_pct,
        "emocion_top_real": principal[0],
        "emocion_top_real_pct": round(principal[1] * 100, 4),
        "modo_narrativo": resumen_narrativo.get("modo_dominante", "no_definido"),
        "submodos_narrativos": resumen_narrativo.get("submodos", ""),
        "perfil_narrativo": resumen_narrativo.get("perfil", ""),
        "lectura_narrativa": resumen_narrativo.get("lectura_sugerida", ""),
        "modo_paradoja": modo_paradoja,
        "estado_semantico": estado,
        "lectura_sugerida": lectura,
        "top_emociones": vector_a_texto(vector_global, 8),
    }

    filas_frases = []
    filas_estrofas = []
    for bloque in seleccionados:
        top_bloque = top_vector(bloque["vector"], 1)
        emocion = top_bloque[0][0] if top_bloque else "sin_etiqueta"
        porcentaje = round(top_bloque[0][1] * 100, 4) if top_bloque else 0.0
        filas_estrofas.append({
            "estrofa": bloque["estrofa"],
            "funcion_narrativa": " / ".join(bloque["funciones_narrativas"]),
            "aporte_global": " + ".join(bloque["funciones_narrativas"]),
            "calidad_score": bloque["calidad_textual"]["score"],
            "peso_emocional": peso_emocional_por_funcion(
                bloque["funciones_narrativas"],
                bloque["calidad_textual"],
            ),
        })
        for indice, frase in enumerate(bloque["frases"], start=1):
            tipo, peso = tipo_y_peso_frase(frase)
            filas_frases.append({
                "estrofa": bloque["estrofa"],
                "frase": indice,
                "texto": frase,
                # En modo rapido la emocion procede del bloque, pero la frase
                # debe justificar por si misma la funcion narrativa.
                "contexto": frase,
                "tipo_frase": tipo,
                "peso_frase": peso,
                "dominante": emocion,
                "dominante_pct": porcentaje,
                "top_emociones": vector_a_texto(bloque["vector"], 5),
            })
    impactantes = seleccionar_frases_impactantes(
        filas_frases,
        filas_estrofas,
        [resumen],
    )

    bloques_salida = []
    seleccionadas = {bloque["estrofa"] for bloque in seleccionados}
    for bloque in candidatos:
        fila = {
            "estrofa": bloque["estrofa"],
            "seleccionado": int(bloque["estrofa"] in seleccionadas),
            "puntuacion_seleccion": round(
                bloque["puntuacion_seleccion"] * 100,
                2,
            ),
            "funciones_narrativas": " / ".join(
                bloque["funciones_narrativas"]
            ),
            "calidad_score": bloque["calidad_textual"]["score"],
            "penalizacion_paratexto": round(
                bloque.get("penalizacion_paratexto", 0.0) * 100,
                2,
            ),
            "texto": bloque["texto"],
        }
        if bloque["estrofa"] in seleccionadas:
            fila["top_emociones"] = vector_a_texto(bloque["vector"], 7)
        bloques_salida.append(fila)

    return {
        "cancion": [resumen],
        "bloques": bloques_salida,
        "frases_impactantes": impactantes,
        "inferencias": 1 + len(seleccionados),
        "bloques_totales": len(candidatos),
        "bloques_analizados": len(seleccionados),
    }
