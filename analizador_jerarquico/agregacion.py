"""Combinacion de vectores, resumen emocional y modo narrativo."""

from .core import (
    ajustar_vector_cancion_por_coherencia,
    ajustar_vector_cancion_por_funcion_narrativa,
    ajustar_vector_cancion_por_modo_devastacion,
    ajustar_vector_cancion_por_modo_narrativo,
    ajustar_vector_cancion_por_modo_paradoja,
    ajustar_vector_cancion_por_modo_protesta,
    ajustar_vector_cancion_por_modo_resiliencia,
    ajustar_vector_por_consenso_jerarquico,
    calcular_peso_estrofa_resumen,
    combinar_vectores,
    evaluar_estado_semantico,
    normalizar_vector,
    top_vector,
    vector_a_texto,
)

__all__ = [
    "combinar_vectores",
    "normalizar_vector",
    "top_vector",
    "vector_a_texto",
    "calcular_peso_estrofa_resumen",
    "evaluar_estado_semantico",
    "ajustar_vector_cancion_por_coherencia",
    "ajustar_vector_cancion_por_modo_narrativo",
    "ajustar_vector_cancion_por_modo_devastacion",
    "ajustar_vector_cancion_por_modo_resiliencia",
    "ajustar_vector_cancion_por_modo_protesta",
    "ajustar_vector_cancion_por_modo_paradoja",
    "ajustar_vector_cancion_por_funcion_narrativa",
    "ajustar_vector_por_consenso_jerarquico",
]
