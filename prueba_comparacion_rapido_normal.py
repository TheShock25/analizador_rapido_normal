#!/usr/bin/env python3
"""Prueba aislada del modo rapido frente al analizador normal."""

from __future__ import annotations

import argparse
import csv
import json
import os
import time

from analizador_jerarquico.lotes import cargar_canciones_desde_db
from analizador_jerarquico.pipeline import (
    analizar_texto_jerarquico,
    crear_clasificador,
)
from analizador_jerarquico.rapido import analizar_texto_rapido


OUT_DIR = os.path.join(
    os.path.dirname(__file__),
    "prueba_comparacion_rapido_normal",
)


def guardar_csv(path: str, filas: list[dict]):
    if not filas:
        return
    campos = []
    vistos = set()
    for fila in filas:
        for campo in fila:
            if campo not in vistos:
                vistos.add(campo)
                campos.append(campo)
    with open(path, "w", encoding="utf-8", newline="") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=campos)
        writer.writeheader()
        writer.writerows(filas)


def top_claves(resumen: dict, limite: int = 3) -> list[str]:
    claves = []
    for parte in str(resumen.get("top_emociones", "")).split(";")[:limite]:
        clave = parte.split(":", 1)[0].strip()
        if clave:
            claves.append(clave)
    return claves


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--nombre", default="La Media Vuelta")
    parser.add_argument("--artista", default="Luis Miguel")
    parser.add_argument("--out-dir", default=OUT_DIR)
    return parser.parse_args()


def main():
    args = parse_args()
    canciones = cargar_canciones_desde_db(horas=None)
    coincidencias = [
        cancion for cancion in canciones
        if cancion["nombre"].strip().lower() == args.nombre.strip().lower()
        and args.artista.strip().lower() in cancion["artista"].lower()
    ]
    if not coincidencias:
        raise SystemExit("No se encontro la cancion solicitada en moodtracker.db")
    cancion = coincidencias[0]
    os.makedirs(args.out_dir, exist_ok=True)

    inicio_carga = time.perf_counter()
    classifier = crear_clasificador()
    segundos_carga = time.perf_counter() - inicio_carga

    inicio_rapido = time.perf_counter()
    rapido = analizar_texto_rapido(cancion["letra"], classifier)
    segundos_rapido = time.perf_counter() - inicio_rapido

    inicio_normal = time.perf_counter()
    normal = analizar_texto_jerarquico(
        cancion["letra"],
        metadata={
            clave: valor
            for clave, valor in cancion.items()
            if clave != "letra"
        },
        classifier=classifier,
    )
    segundos_normal = time.perf_counter() - inicio_normal

    resumen_rapido = rapido["cancion"][0]
    resumen_normal = next(
        (
            fila for fila in normal["cancion"]
            if fila.get("modo") == "narrativo"
        ),
        normal["cancion"][0],
    )
    top_rapido = top_claves(resumen_rapido)
    top_normal = top_claves(resumen_normal)
    coincidencias_top = len(set(top_rapido) & set(top_normal))
    inferencias_normal = (
        sum(
            1 for fila in normal["frases"]
            if float(fila.get("peso_frase") or 0.0) > 0
        )
        + (2 * len(normal["estrofas"]))
    )
    comparacion = [{
        "nombre": cancion["nombre"],
        "artista": cancion["artista"],
        "segundos_carga_modelo": round(segundos_carga, 3),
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
        "top_real_rapido": resumen_rapido["emocion_top_real"],
        "top_real_normal": resumen_normal["emocion_top_real"],
        "coincide_top_real": int(
            resumen_rapido["emocion_top_real"]
            == resumen_normal["emocion_top_real"]
        ),
        "top3_rapido": " / ".join(top_rapido),
        "top3_normal": " / ".join(top_normal),
        "coincidencias_top3": coincidencias_top,
        "narrativa_rapida": resumen_rapido["modo_narrativo"],
        "narrativa_normal": resumen_normal["modo_narrativo"],
        "coincide_narrativa": int(
            resumen_rapido["modo_narrativo"]
            == resumen_normal["modo_narrativo"]
        ),
        "estado_rapido": resumen_rapido["estado_semantico"],
        "estado_normal": resumen_normal["estado_semantico"],
    }]

    guardar_csv(
        os.path.join(args.out_dir, "comparacion.csv"),
        comparacion,
    )
    guardar_csv(
        os.path.join(args.out_dir, "rapido_cancion.csv"),
        rapido["cancion"],
    )
    guardar_csv(
        os.path.join(args.out_dir, "rapido_bloques.csv"),
        rapido["bloques"],
    )
    guardar_csv(
        os.path.join(args.out_dir, "rapido_frases_impactantes.csv"),
        rapido["frases_impactantes"],
    )
    guardar_csv(
        os.path.join(args.out_dir, "normal_cancion.csv"),
        normal["cancion"],
    )
    guardar_csv(
        os.path.join(args.out_dir, "normal_frases_impactantes.csv"),
        normal["frases_impactantes"],
    )
    with open(
        os.path.join(args.out_dir, "resultados_completos.json"),
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            {
                "comparacion": comparacion[0],
                "rapido": rapido,
                "normal": normal,
            },
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print(json.dumps(comparacion[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
