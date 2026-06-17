"""Taxonomia, limpieza y carga del transformer del analizador final."""

from __future__ import annotations

import os
import re
import unicodedata

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

DESCARTADAS_META = os.path.join(BASE_DIR, "canciones_descartadas_meta.txt")

MODELO_ZERO_SHOT = "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"

GOEMOTIONS_CANCIONES = [
    {
        "id": 0,
        "clave": "admiracion_aprecio",
        "label": "admiracion, aprecio o reconocimiento",
        "prompt": "La letra expresa admiracion, aprecio, reconocimiento o respeto hacia alguien.",
        "grupo": "positiva",
        "descripcion": "valora, admira o reconoce a alguien; amor incondicional o respeto",
    },
    {
        "id": 1,
        "clave": "diversion_ironia",
        "label": "diversion, humor o ironia",
        "prompt": "La letra tiene diversion, humor, juego, burla o ironia.",
        "grupo": "positiva",
        "descripcion": "tono jugueton, burlesco, ligero o ironico",
    },
    {
        "id": 2,
        "clave": "ira",
        "label": "ira, enojo o rabia",
        "prompt": "La letra expresa ira, enojo, rabia o confrontacion intensa.",
        "grupo": "negativa",
        "descripcion": "furia directa, confrontacion o reclamo intenso",
    },
    {
        "id": 3,
        "clave": "molestia_fastidio",
        "label": "molestia, fastidio o irritacion",
        "prompt": "La letra expresa molestia, fastidio, irritacion, hartazgo o cansancio emocional.",
        "grupo": "negativa",
        "descripcion": "enojo leve, cansancio emocional o hartazgo",
    },
    {
        "id": 4,
        "clave": "aprobacion_validacion",
        "label": "aprobacion, apoyo o validacion",
        "prompt": "La letra expresa aprobacion, apoyo, validacion o aceptacion.",
        "grupo": "positiva",
        "descripcion": "apoyo, respaldo, aceptacion o afirmacion de otra persona",
    },
    {
        "id": 5,
        "clave": "cuidado_carino",
        "label": "cuidado, ternura o carino",
        "prompt": "La letra expresa cuidado, ternura, carino, proteccion o compania.",
        "grupo": "amor_apego",
        "descripcion": "proteccion, ternura, cuidado afectivo o compania estable",
    },
    {
        "id": 6,
        "clave": "confusion",
        "label": "confusion o desconcierto",
        "prompt": "La letra expresa confusion, desconcierto, contradiccion o no entender lo que ocurre.",
        "grupo": "respuesta",
        "descripcion": "no entender lo que ocurre, contradiccion o paradoja",
    },
    {
        "id": 7,
        "clave": "curiosidad_busqueda",
        "label": "curiosidad, busqueda o pregunta",
        "prompt": "La letra expresa curiosidad real, busqueda de respuestas, preguntas o exploracion.",
        "grupo": "respuesta",
        "descripcion": "busqueda de respuestas, duda activa o exploracion",
    },
    {
        "id": 8,
        "clave": "deseo_anhelo",
        "label": "deseo, anhelo o nostalgia por alguien",
        "prompt": "La letra expresa deseo, anhelo, nostalgia, necesidad o extranar a alguien.",
        "grupo": "amor_apego",
        "descripcion": "querer a alguien ausente, necesidad, deseo romantico o espera",
    },
    {
        "id": 9,
        "clave": "decepcion_desamor",
        "label": "decepcion, desamor o desencanto",
        "prompt": "La letra expresa decepcion amorosa, desamor, ruptura, desencanto u orgullo herido.",
        "grupo": "negativa",
        "descripcion": "ruptura, orgullo herido, relacion fallida o amor no correspondido",
    },
    {
        "id": 10,
        "clave": "desaprobacion_rechazo",
        "label": "desaprobacion, rechazo o critica",
        "prompt": "La letra expresa desaprobacion, rechazo, critica social o juicio negativo.",
        "grupo": "negativa",
        "descripcion": "rechazo moral, critica social o juicio negativo",
    },
    {
        "id": 11,
        "clave": "asco_repulsion",
        "label": "asco, repulsion o desprecio",
        "prompt": "La letra expresa asco, repulsion, desprecio, corrupcion o rechazo moral intenso.",
        "grupo": "negativa",
        "descripcion": "rechazo intenso, corrupcion, degradacion o desprecio",
    },
    {
        "id": 12,
        "clave": "verguenza_vulnerabilidad",
        "label": "verguenza, pudor o vulnerabilidad",
        "prompt": "La letra expresa verguenza, pudor, vulnerabilidad, secreto o dignidad expuesta.",
        "grupo": "negativa",
        "descripcion": "exposicion emocional, dignidad herida o secreto incomodo",
    },
    {
        "id": 13,
        "clave": "entusiasmo_emocion",
        "label": "entusiasmo, emocion o euforia",
        "prompt": "La letra expresa entusiasmo, euforia, celebracion, energia positiva o exaltacion.",
        "grupo": "positiva",
        "descripcion": "intensidad positiva, exaltacion, celebracion o impulso",
    },
    {
        "id": 14,
        "clave": "miedo_angustia",
        "label": "miedo, temor o angustia",
        "prompt": "La letra expresa miedo, temor, angustia, peligro, amenaza o panico.",
        "grupo": "negativa",
        "descripcion": "amenaza, oscuridad, ansiedad intensa o peligro",
    },
    {
        "id": 15,
        "clave": "gratitud",
        "label": "gratitud o agradecimiento",
        "prompt": "La letra expresa gratitud, agradecimiento o reconocimiento por algo recibido.",
        "grupo": "positiva",
        "descripcion": "dar gracias, valorar lo recibido o reconocer un regalo emocional",
    },
    {
        "id": 16,
        "clave": "duelo_pena",
        "label": "duelo, pena profunda o perdida",
        "prompt": "La letra expresa duelo, pena profunda, perdida, muerte o despedida dolorosa.",
        "grupo": "negativa",
        "descripcion": "perdida, muerte, despedida o dolor profundo",
    },
    {
        "id": 17,
        "clave": "alegria",
        "label": "alegria o felicidad",
        "prompt": "La letra expresa alegria, felicidad, gozo o bienestar.",
        "grupo": "positiva",
        "descripcion": "felicidad general, bienestar o gozo",
    },
    {
        "id": 18,
        "clave": "amor",
        "label": "amor romantico o amor profundo",
        "prompt": "La letra expresa amor romantico, amor profundo, entrega afectiva o amor eterno.",
        "grupo": "amor_apego",
        "descripcion": "declaracion de amor, vinculo romantico o entrega afectiva",
    },
    {
        "id": 19,
        "clave": "nerviosismo_ansiedad",
        "label": "nerviosismo, ansiedad o inquietud",
        "prompt": "La letra expresa nerviosismo, ansiedad, inquietud, tension o incertidumbre.",
        "grupo": "negativa",
        "descripcion": "intranquilidad, tension interna o incertidumbre afectiva",
    },
    {
        "id": 20,
        "clave": "optimismo_esperanza",
        "label": "optimismo, esperanza o fe en el futuro",
        "prompt": "La letra expresa optimismo, esperanza, fe en el futuro, promesa o superacion.",
        "grupo": "positiva",
        "descripcion": "esperanza, reconciliacion, promesa, futuro o superacion",
    },
    {
        "id": 21,
        "clave": "orgullo_autovaloracion",
        "label": "orgullo, dignidad o autovaloracion",
        "prompt": "La letra expresa orgullo, dignidad, autovaloracion, desafio o seguridad personal.",
        "grupo": "positiva",
        "descripcion": "afirmacion personal, dignidad, desafio o seguridad de valor propio",
    },
    {
        "id": 22,
        "clave": "realizacion_darse_cuenta",
        "label": "realizacion, revelacion o darse cuenta",
        "prompt": "La letra expresa realizacion, revelacion, aceptar una verdad o darse cuenta.",
        "grupo": "respuesta",
        "descripcion": "comprender una verdad, aceptar un destino o tomar conciencia",
    },
    {
        "id": 23,
        "clave": "alivio_liberacion",
        "label": "alivio, liberacion o descanso",
        "prompt": "La letra expresa alivio, liberacion, descanso, soltar una carga o dejar atras.",
        "grupo": "positiva",
        "descripcion": "soltar una carga, dejar atras o sentirse libre",
    },
    {
        "id": 24,
        "clave": "remordimiento_culpa",
        "label": "remordimiento, culpa o arrepentimiento",
        "prompt": "La letra expresa remordimiento, culpa, arrepentimiento, error o pedir perdon.",
        "grupo": "negativa",
        "descripcion": "culpa, pedir perdon, reconocer error o arrepentirse",
    },
    {
        "id": 25,
        "clave": "tristeza",
        "label": "tristeza o melancolia",
        "prompt": "La letra expresa tristeza, melancolia, soledad o abatimiento.",
        "grupo": "negativa",
        "descripcion": "melancolia, soledad, tristeza de fondo o abatimiento",
    },
    {
        "id": 26,
        "clave": "sorpresa_asombro",
        "label": "sorpresa o asombro",
        "prompt": "La letra expresa sorpresa, asombro, impacto o un giro inesperado.",
        "grupo": "respuesta",
        "descripcion": "impacto por algo inesperado, asombro o giro emocional",
    },
    {
        "id": 27,
        "clave": "neutral_contemplativa",
        "label": "neutralidad, contemplacion o narracion sin emocion dominante",
        "prompt": "La letra es neutral, contemplativa, atmosferica o narrativa sin emocion dominante.",
        "grupo": "neutral",
        "descripcion": "relato descriptivo, atmosfera contemplativa o emocion poco definida",
    },
]

GENIUS_NOISE = re.compile(
    r"(\d+\s*Contributors?.*?Lyrics|"
    r"\[.*?\]|"
    r"You might also like|"
    r"Embed$)",
    re.IGNORECASE | re.MULTILINE,
)

LEXICOS_CANCIONES = {}

def reparar_mojibake(texto: str) -> str:
    if not isinstance(texto, str):
        return texto
    if "Ãƒ" not in texto and "Ã‚" not in texto:
        return texto
    for encoding in ("latin1", "cp1252"):
        try:
            reparado = texto.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        if reparado.count("Ãƒ") + reparado.count("Ã‚") < texto.count("Ãƒ") + texto.count("Ã‚"):
            return reparado
    return texto

def limpiar_letra_cruda(letra: str) -> str:
    letra = reparar_mojibake(letra or "")
    letra = GENIUS_NOISE.sub(" ", letra)
    letra = re.sub(r"^\s*\d+\s*$", "", letra, flags=re.MULTILINE)
    letra = re.sub(r"\r\n?", "\n", letra)
    letra = re.sub(r"\n{3,}", "\n\n", letra)
    letra = re.sub(r"[ \t]{2,}", " ", letra)
    return letra.strip()

def limpiar_nombre_archivo(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-zA-Z0-9_]+", "_", texto.lower()).strip("_")
    return texto

def normalizar_para_lexico(texto: str) -> str:
    texto = reparar_mojibake(texto or "").lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto

def calcular_score_lexico(letra: str, clave: str) -> float:
    texto = normalizar_para_lexico(letra)
    terminos = LEXICOS_CANCIONES.get(clave, [])
    if not terminos:
        return 0.0

    coincidencias = 0
    peso = 0.0
    for termino in terminos:
        termino_norm = normalizar_para_lexico(termino)
        if not termino_norm:
            continue
        if termino_norm in texto:
            coincidencias += 1
            peso += 1.5 if " " in termino_norm else 1.0

    if coincidencias == 0:
        return 0.0
    return min(1.0, peso / 4.0)

def leer_descartadas() -> set[str]:
    ids = set()
    if not os.path.exists(DESCARTADAS_META):
        return ids
    with open(DESCARTADAS_META, "r", encoding="utf-8") as archivo:
        next(archivo, None)
        for linea in archivo:
            partes = linea.strip().split("|")
            if len(partes) >= 2 and partes[1].strip():
                ids.add(partes[1].strip())
    return ids

def cargar_zero_shot(modelo: str):
    try:
        import torch
        from transformers import pipeline
    except ImportError as exc:
        raise SystemExit(
            "Faltan dependencias. Ejecuta:\n"
            "  .\\venv\\Scripts\\python.exe -m pip install transformers torch tqdm\n"
        ) from exc

    device = 0 if torch.cuda.is_available() else -1
    print(f"[Zero-shot] Modelo: {modelo}")
    print(f"[Zero-shot] Dispositivo: {'cuda' if device == 0 else 'cpu'}")
    return pipeline(
        "zero-shot-classification",
        model=modelo,
        device=device,
    )
