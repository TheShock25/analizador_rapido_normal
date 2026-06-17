"""Funciones narrativas: alarde, no compromiso, advertencia y autocritica."""

from .core import (
    agregar_funciones_narrativas_cancion,
    aporte_global_por_funcion,
    detectar_advertencia_afectiva,
    detectar_alarde_ego,
    detectar_autoconciencia_problematica,
    detectar_enumeracion_relacional,
    detectar_funcion_narrativa_estrofa,
    detectar_hedonismo_afectivo_cancion,
    detectar_no_compromiso_afectivo,
    funcion_narrativa_a_texto,
    funcion_principal,
    modo_narrativo_dominante,
    peso_emocional_por_funcion,
)

__all__ = [
    "detectar_funcion_narrativa_estrofa",
    "detectar_enumeracion_relacional",
    "detectar_alarde_ego",
    "detectar_no_compromiso_afectivo",
    "detectar_advertencia_afectiva",
    "detectar_autoconciencia_problematica",
    "detectar_hedonismo_afectivo_cancion",
    "agregar_funciones_narrativas_cancion",
    "modo_narrativo_dominante",
    "funcion_principal",
    "funcion_narrativa_a_texto",
    "aporte_global_por_funcion",
    "peso_emocional_por_funcion",
]
