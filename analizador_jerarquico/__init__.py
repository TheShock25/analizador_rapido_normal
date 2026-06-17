"""Analizador jerarquico de emociones para letras de canciones.

Entradas publicas:
    analizar_texto_jerarquico: uso por lotes e integraciones.
    analizar_letra_jerarquica: compatibilidad con pruebas TXT.
"""

from .pipeline import (
    analizar_letra_jerarquica,
    analizar_texto_jerarquico,
    crear_clasificador,
)

__all__ = [
    "analizar_letra_jerarquica",
    "analizar_texto_jerarquico",
    "crear_clasificador",
]
