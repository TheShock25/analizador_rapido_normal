"""Lectura, limpieza y escritura de salidas."""

from .core import (
    guardar_csv,
    guardar_reporte,
    leer_lineas_letra,
    limpiar_letra_cruda,
    preparar_salida,
    reparar_texto_mojibake,
)

__all__ = [
    "leer_lineas_letra",
    "limpiar_letra_cruda",
    "reparar_texto_mojibake",
    "preparar_salida",
    "guardar_csv",
    "guardar_reporte",
]
