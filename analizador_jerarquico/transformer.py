"""Carga del modelo y clasificacion base con transformer."""

from .core import (
    CATEGORIAS_FRASES,
    MODELO_ZERO_SHOT,
    cargar_zero_shot,
    clasificar_segmento,
    clave_a_label,
    vector_desde_etiquetas,
)

__all__ = [
    "MODELO_ZERO_SHOT",
    "CATEGORIAS_FRASES",
    "cargar_zero_shot",
    "clasificar_segmento",
    "vector_desde_etiquetas",
    "clave_a_label",
]
