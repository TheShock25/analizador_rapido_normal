"""Segmentacion de letra, coros, tarareos y pesos de frase."""

from .core import (
    agrupar_en_estrofas,
    calcular_calidad_textual_estrofa,
    canon_repeticion,
    contexto_estrofa_contenido,
    contexto_frase,
    es_adlib_o_fragmento_fonetico,
    es_coro_repetitivo_contextual,
    es_tarareo_o_vocalizacion,
    motivo_tematico_con_carga,
    tipo_y_peso_frase,
)

__all__ = [
    "agrupar_en_estrofas",
    "contexto_frase",
    "contexto_estrofa_contenido",
    "tipo_y_peso_frase",
    "es_tarareo_o_vocalizacion",
    "es_adlib_o_fragmento_fonetico",
    "es_coro_repetitivo_contextual",
    "motivo_tematico_con_carga",
    "canon_repeticion",
    "calcular_calidad_textual_estrofa",
]
