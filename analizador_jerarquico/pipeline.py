"""API publica del analizador jerarquico."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Iterable

from . import config
from .core import analizar_jerarquico
from .modelo_emocional import cargar_zero_shot
from .seleccion_impacto import (
    guardar_frases_impactantes,
    seleccionar_frases_impactantes,
)


def analizar_letra_jerarquica(
        archivo_txt: str = config.DEFAULT_TXT,
        out_dir: str = config.OUT_DIR,
        modelo: str = config.MODELO_ZERO_SHOT,
        frases_por_estrofa: int = config.FRASES_POR_ESTROFA,
        top_k_frase: int = config.TOP_K_FRASE,
        top_k_estrofa: int = config.TOP_K_ESTROFA,
        peso_estrofa_completa: float = config.PESO_ESTROFA_COMPLETA,
        peso_promedio_frases: float = config.PESO_PROMEDIO_FRASES,
        peso_contexto_estrofas: float = config.PESO_CONTEXTO_ESTROFAS) -> dict:
    """Analiza una letra desde un TXT y devuelve resultados estructurados.

    Tambien escribe las salidas CSV y el reporte en out_dir, igual que la prueba
    original, para poder comparar resultados sin cambiar el flujo actual.
    """
    filas_frases, filas_estrofas, filas_cancion = analizar_jerarquico(
        archivo_txt=archivo_txt,
        out_dir=out_dir,
        modelo=modelo,
        frases_por_estrofa=frases_por_estrofa,
        top_k_frase=top_k_frase,
        top_k_estrofa=top_k_estrofa,
        peso_estrofa_completa=peso_estrofa_completa,
        peso_promedio_frases=peso_promedio_frases,
        peso_contexto_estrofas=peso_contexto_estrofas,
    )
    frases_impactantes = seleccionar_frases_impactantes(
        filas_frases,
        filas_estrofas,
        filas_cancion,
    )
    guardar_frases_impactantes(
        os.path.join(os.path.abspath(out_dir), "frases_impactantes.csv"),
        frases_impactantes,
    )
    return {
        "frases": filas_frases,
        "frases_impactantes": frases_impactantes,
        "estrofas": filas_estrofas,
        "cancion": filas_cancion,
        "out_dir": os.path.abspath(out_dir),
        "archivo_txt": os.path.abspath(archivo_txt),
    }


def crear_clasificador(modelo: str = config.MODELO_ZERO_SHOT):
    """Carga una sola vez el transformer para reutilizarlo en un lote."""
    return cargar_zero_shot(modelo)


def analizar_texto_jerarquico(
        letra: str,
        metadata: dict | None = None,
        classifier=None,
        modelo: str = config.MODELO_ZERO_SHOT,
        frases_por_estrofa: int = config.FRASES_POR_ESTROFA,
        top_k_frase: int = config.TOP_K_FRASE,
        top_k_estrofa: int = config.TOP_K_ESTROFA,
        peso_estrofa_completa: float = config.PESO_ESTROFA_COMPLETA,
        peso_promedio_frases: float = config.PESO_PROMEDIO_FRASES,
        peso_contexto_estrofas: float = config.PESO_CONTEXTO_ESTROFAS) -> dict:
    """Analiza una letra en memoria sin crear archivos temporales."""
    metadata = dict(metadata or {})
    nombre = metadata.get("nombre") or "cancion_sin_nombre"
    artista = metadata.get("artista") or "artista_desconocido"
    fuente = f"{nombre} - {artista}"
    filas_frases, filas_estrofas, filas_cancion = analizar_jerarquico(
        archivo_txt=None,
        texto_letra=letra,
        out_dir=config.OUT_DIR,
        modelo=modelo,
        classifier=classifier,
        escribir_salidas=False,
        nombre_fuente=fuente,
        frases_por_estrofa=frases_por_estrofa,
        top_k_frase=top_k_frase,
        top_k_estrofa=top_k_estrofa,
        peso_estrofa_completa=peso_estrofa_completa,
        peso_promedio_frases=peso_promedio_frases,
        peso_contexto_estrofas=peso_contexto_estrofas,
    )
    frases_impactantes = seleccionar_frases_impactantes(
        filas_frases,
        filas_estrofas,
        filas_cancion,
    )
    return {
        "metadata": metadata,
        "frases": filas_frases,
        "frases_impactantes": frases_impactantes,
        "estrofas": filas_estrofas,
        "cancion": filas_cancion,
    }


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clasificacion jerarquica frase->estrofa->cancion para prueba_cancion_24h.txt."
    )
    parser.add_argument("--archivo-txt", default=config.DEFAULT_TXT)
    parser.add_argument("--out-dir", default=config.OUT_DIR)
    parser.add_argument("--modelo", default=config.MODELO_ZERO_SHOT)
    parser.add_argument(
        "--frases-por-estrofa",
        type=int,
        default=config.FRASES_POR_ESTROFA,
        help="Fallback: agrupa cada N frases solo si el TXT no trae lineas vacias entre estrofas.",
    )
    parser.add_argument("--top-k-frase", type=int, default=config.TOP_K_FRASE)
    parser.add_argument("--top-k-estrofa", type=int, default=config.TOP_K_ESTROFA)
    parser.add_argument("--peso-estrofa-completa", type=float, default=config.PESO_ESTROFA_COMPLETA)
    parser.add_argument("--peso-promedio-frases", type=float, default=config.PESO_PROMEDIO_FRASES)
    parser.add_argument("--peso-contexto-estrofas", type=float, default=config.PESO_CONTEXTO_ESTROFAS)
    return parser.parse_args(list(argv))


def imprimir_resumen(resultado: dict):
    filas_frases = resultado["frases"]
    filas_estrofas = resultado["estrofas"]
    filas_cancion = resultado["cancion"]
    out_dir = resultado["out_dir"]

    print("\n=== Resumen ===")
    print(f"Frases clasificadas: {len(filas_frases)}")
    print(f"Estrofas clasificadas: {len(filas_estrofas)}")
    for fila in filas_cancion:
        print(
            f"Cancion ({fila['modo']}): {fila['dominante']} "
            f"| Estado: {fila.get('estado_semantico', 'definido')} "
            f"| Top real: {fila.get('emocion_top_real', fila['dominante'])} "
            f"({fila.get('emocion_top_real_pct', fila['dominante_pct']):.2f}%) "
            f"| Narrativa: {fila.get('modo_narrativo', 'no_definido')} "
            f"({fila.get('submodos_narrativos', '')}) | "
            f"{fila['top_emociones']}"
        )
    print(f"\nRevisa: {os.path.join(out_dir, 'reporte_jerarquico.txt')}")


def main(argv: Iterable[str] = sys.argv[1:]):
    args = parse_args(argv)
    out_dir = os.path.abspath(args.out_dir)
    archivo_txt = os.path.abspath(args.archivo_txt)

    print("=== Prueba aislada: clasificacion jerarquica frase -> estrofa -> cancion ===")
    print(f"Archivo: {archivo_txt}")
    print(f"Salida: {out_dir}")
    print("Segmentacion: estrofas por lineas vacias si existen")
    print(f"Frases por estrofa fallback: {args.frases_por_estrofa}\n")

    resultado = analizar_letra_jerarquica(
        archivo_txt=archivo_txt,
        out_dir=out_dir,
        modelo=args.modelo,
        frases_por_estrofa=args.frases_por_estrofa,
        top_k_frase=args.top_k_frase,
        top_k_estrofa=args.top_k_estrofa,
        peso_estrofa_completa=args.peso_estrofa_completa,
        peso_promedio_frases=args.peso_promedio_frases,
        peso_contexto_estrofas=args.peso_contexto_estrofas,
    )
    imprimir_resumen(resultado)


if __name__ == "__main__":
    main()
