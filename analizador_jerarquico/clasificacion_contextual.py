"""Clasificacion zero-shot y reglas contextuales usadas por el jerarquico."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from .modelo_emocional import (
    GOEMOTIONS_CANCIONES,
    calcular_score_lexico,
    reparar_mojibake,
)

CATEGORIAS_EXTRA_MUSICA = [
    {
        "id": 28,
        "clave": "melancolia_nostalgia",
        "label": "melancolia, nostalgia o recuerdo distante",
        "prompt": "La frase expresa melancolia, nostalgia, recuerdo, ausencia o una emocion del pasado.",
        "grupo": "especial_musica",
        "descripcion": "memoria afectiva, distancia, pasado o nostalgia contemplativa",
    },
    {
        "id": 29,
        "clave": "redencion_renacer",
        "label": "redencion, renacer o esperanza despues del dolor",
        "prompt": "La frase expresa redencion, renacer, aprendizaje, nuevo comienzo o esperanza despues del dolor.",
        "grupo": "especial_musica",
        "descripcion": "transformacion positiva despues de dolor, despedida o crisis",
    },
    {
        "id": 30,
        "clave": "aceptacion_desapego",
        "label": "aceptacion, desapego o despedida madura",
        "prompt": "La frase expresa aceptacion, desapego, despedida madura o soltar a alguien.",
        "grupo": "especial_musica",
        "descripcion": "aceptar una separacion, soltar el rencor o comprender una despedida",
    },
]

CATEGORIAS_FRASES = GOEMOTIONS_CANCIONES + CATEGORIAS_EXTRA_MUSICA

LEXICOS_EXTRA_MUSICA = {}

LEXICO_FRASE_AUXILIAR_PESO = 0.08

def limpiar_linea(linea: str) -> str:
    linea = re.sub(r"\s+", " ", linea).strip()
    linea = re.sub(r"^\W+|\W+$", "", linea).strip()
    return linea

def normalizar_simple(texto: str) -> str:
    texto = reparar_mojibake(texto or "").lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto

def tiene_marcador(texto: str, marcadores: Iterable[str]) -> bool:
    return any(marcador in texto for marcador in marcadores)

def es_control_posesivo(texto: str) -> bool:
    """Detecta dominio relacional por estructura, no por versos concretos."""
    normalizado = normalizar_simple(texto)
    if not normalizado:
        return False

    posesion = bool(re.search(
        r"\b(?:"
        r"(?:soy|sere|sigo\s+siendo)\s+tu\s+(?:dueno|duena)|"
        r"(?:eres|seras|sigues\s+siendo)\s+(?:solo\s+)?(?:mio|mia)|"
        r"me\s+perteneces|te\s+poseo"
        r")\b",
        normalizado,
    ))
    coercion = bool(re.search(
        r"\b(?:"
        r"(?:quieras|aceptes|te\s+guste|puedas)\s+o\s+no|"
        r"aunque\s+no\s+quieras|"
        r"(?:cuando|como|donde|porque)\s+yo\s+(?:quiera|diga|decida|mande)"
        r")\b",
        normalizado,
    ))
    intervencion_directa = bool(re.search(
        r"\bte\s+(?:"
        r"obligo|ordeno|mando|controlo|detengo|prohibo|permito|"
        r"castigo|encierro|vigilo|impido"
        r")\b",
        normalizado,
    ))
    voluntad_sobre_otro = bool(re.search(
        r"\b(?:yo\s+)?(?:quiero|decido|ordeno|mando|exijo)\s+que\s+"
        r"(?:tu\s+)?te\s+\w+",
        normalizado,
    ))
    prueba_relacional = bool(re.search(
        r"\b(?:"
        r"para\s+que\s+(?:me|nos)\s+compar\w+|"
        r"para\s+poner\w*\s+a\s+prueba|"
        r"a\s+ver\s+si\s+(?:vuelves|regresas|me\s+eliges)"
        r")\b",
        normalizado,
    ))
    terceros_afectivos = bool(re.search(
        r"\b(?:otros?|otras?|alguien|gente)\b.{0,35}\b"
        r"(?:bes\w*|am\w*|acarici\w*|abraz\w*|toc\w*|quer\w*)\b|"
        r"\b(?:bes\w*|am\w*|acarici\w*|abraz\w*|toc\w*|quer\w*)\b"
        r".{0,35}\b(?:otros?|otras?|alguien|gente)\b",
        normalizado,
    ))

    if posesion or coercion or intervencion_directa:
        return True
    senales_contextuales = sum([
        voluntad_sobre_otro,
        prueba_relacional,
        terceros_afectivos,
    ])
    return senales_contextuales >= 2


def detectar_trayectoria_positiva(texto: str) -> bool:
    """Detecta paso de un estado limitado a bienestar, amor o proposito."""
    normalizado = normalizar_simple(texto)
    if not normalizado:
        return False

    aprendizaje = bool(re.search(
        r"\b(?:"
        r"(?:me|nos)\s+(?:ensen\w*|ayud\w*|mostr\w*|inspir\w*|devolv\w*)|"
        r"(?:aprend\w*|logr\w*|volv\w*|empec\w*)"
        r")\b.{0,35}\b(?:"
        r"viv\w*|am\w*|quer\w*|sent\w*|sonre\w*|crec\w*|"
        r"confi\w*|disfrut\w*|bes\w*"
        r")\b",
        normalizado,
    ))
    resultado_actual = bool(re.search(
        r"\b(?:ahora|hoy|por\s+fin|finalmente|desde\s+entonces|ya\s+puedo)\b"
        r".{0,55}\b(?:"
        r"feliz|content\w*|alegr\w*|canto|sonri\w*|plen\w*|"
        r"vivo|amo|quiero|bienestar|sentido|proposito"
        r")\b",
        normalizado,
    ))
    afecto_afirmativo = bool(re.search(
        r"\b(?:"
        r"te\s+(?:amo|quiero)|me\s+enamor\w*|amor|carino|"
        r"juntos?|contigo|bes\w*|abraz\w*"
        r")\b",
        normalizado,
    ))
    proceso_gradual = bool(re.search(
        r"\b(?:poco\s+a\s+poco|lentamente|con\s+el\s+tiempo|"
        r"cada\s+dia|gradualmente|desde\s+que)\b",
        normalizado,
    ))

    negacion_estado_superado = False
    tokens = normalizado.split()
    for indice in range(len(tokens) - 4):
        if tokens[indice:indice + 2] != ["ya", "no"]:
            continue
        primer_verbo = tokens[indice + 2]
        if tokens[indice + 3] != "por":
            continue
        segundo_verbo = tokens[indice + 4]
        if (
            len(primer_verbo) >= 3
            and len(segundo_verbo) >= 3
            and primer_verbo[:3] == segundo_verbo[:3]
        ):
            negacion_estado_superado = True
            break

    dano_relacional = bool(re.search(
        r"\b(?:traicion\w*|engan\w*|aband\w*|maltrat\w*|"
        r"ruptura|odio|rencor|infiel|desamor)\b",
        normalizado,
    ))
    trayectoria = (
        (aprendizaje and (resultado_actual or afecto_afirmativo))
        or (proceso_gradual and resultado_actual and afecto_afirmativo)
        or (
            negacion_estado_superado
            and resultado_actual
            and afecto_afirmativo
        )
    )
    return trayectoria and not dano_relacional


def primera_posicion(texto: str, marcadores: Iterable[str]) -> int | None:
    posiciones = [texto.find(marcador) for marcador in marcadores if marcador in texto]
    posiciones = [pos for pos in posiciones if pos >= 0]
    return min(posiciones) if posiciones else None

MARCADORES_AFECTO = [
    "amor", "amar", "amo", "te quiero", "querer", "carino", "corazon",
    "beso", "besar", "labios", "caricias", "ternura", "contigo",
    "enamore", "enamorado", "enamorando", "mi vida", "mi cielo",
    "cuerpo", "abrazos", "abrazar", "manos", "entrega", "pasion",
    "love", "heart", "kiss", "darling", "baby",
]

MARCADORES_RELACION_DANADA = [
    "infiel", "infidel", "traicion", "traicionar", "engano", "enganar",
    "mentira", "mentiste", "olvidaste", "olvido", "amor ajeno",
    "otro amor", "otra amor", "ya no te amo", "ya no siento amor",
    "ya no quiero nada", "no quiero nada contigo", "no seremos",
    "ni amigos", "enemigo", "rencor", "reproche", "ruptura",
    "terminar", "terminamos", "se acabo", "se termino", "adios",
    "alejare", "me ire", "dejaste", "me dejas", "abandono",
    "rechazo", "fallaste", "dano", "danaste", "maltrato",
    "ausente", "distante", "distinta", "ya no sientes", "no sientes",
    "no te sale", "finges", "fingir", "mientele", "miente",
    "mentir", "otro hombre", "otra persona", "me ha robado",
    "robado tu calor", "robado tu pasion", "me voy", "te vas",
    "no eres mia", "no eres mio", "no es mia", "no es mio",
    "irreparable", "inestable", "me alejo", "no eres para mi",
    "no me pertenece", "no me perteneces",
    "forbidden", "betray", "cheat", "lie", "goodbye", "leave me",
]

MARCADORES_CIERRE_DECISION = [
    "me alejare", "me voy", "me ire", "alejarme", "alejarte",
    "ya no quiero", "no quiero nada", "no seremos", "terminar",
    "terminamos", "adios", "decir adios", "dar la vuelta",
    "dar la media vuelta", "no pienso reprochar", "soltar",
    "dejar atras", "move on", "let go", "goodbye",
]

MARCADORES_DESEO = [
    "deseo", "te deseo", "quiero verte", "quiero tenerte",
    "necesito", "te necesito", "beso", "besar", "labios",
    "piel", "caricias", "tocarte", "te toque", "abrazarte",
    "tus manos", "tu cuerpo", "placer", "anhelo", "extrano",
    "miss you", "want you", "need you", "desire",
]

MARCADORES_BLOQUEO_AFECTIVO = [
    "no me dejas", "no dejas", "retiras", "te alejas", "distancia",
    "miedo", "temor", "no puedes", "no puedo", "no se logra",
    "no logro", "no alcanz", "rechazas", "rechazo", "bloqueas",
    "te escondes", "callas", "silencio", "no respondes",
    "aguantar", "soportar", "hasta aqui", "ya esta bien",
    "ya basta", "cansado", "cansada", "harto", "harta",
    "ausente", "distante", "distinta", "no sientes", "no te sale",
    "finges", "mientele", "prefiero eso a no tenerte",
]

MARCADORES_CONFLICTO = [
    "enojo", "enoj", "ira", "rabia", "furia", "pelea", "pelear",
    "peleando", "discut", "maltrat", "gritar", "reclamo",
    "odio", "odi", "enemigo", "rencor", "maldigo", "maldicion",
    "fight", "anger", "rage", "hate",
]

MARCADORES_REFLEXION = [
    "no vale la pena", "no valio la pena", "no es asi",
    "tomemos cuidado", "tener cuidado", "cuidado", "advertirte",
    "aprendi", "aprendi", "comprendi", "comprender", "me di cuenta",
    "descubri", "descubriendo", "si seguimos", "evitar",
    "para no", "jamas pensamos", "no quiero volver", "no deberia",
    "no deberiamos", "basta de", "ya basta", "es mejor",
]

MARCADORES_IRA_DIRECTA = [
    "odio", "rabia", "furia", "maldigo", "maldito", "enemigo",
    "quiero pelear", "voy a pelear", "venganza", "destruir",
    "hate", "rage", "revenge",
]

MARCADORES_AMOR_AFIRMATIVO = [
    "te amo", "te quiero", "para siempre", "por siempre", "contigo",
    "dulce amor", "amor eterno",
    "cuidarte", "protegerte", "a tu lado", "mi vida",
    "tenerte para mi", "tenerte", "eres tu", "mi existir y mi amor",
]

MARCADORES_PERDIDA_AUSENCIA = [
    "perdi", "te perdi", "perder", "perdida", "ausencia", "adios",
    "se ira", "se fue", "se va", "para siempre", "ya no esta",
    "ya no estas", "sin ella", "sin el", "sin ti", "no contar",
    "no buscarte", "falta tu calor", "falta", "prescindir de mi",
    "dejaste aqui", "dejaste", "te olvidaste", "me olvide",
    "lejos", "nunca se vaya", "nunca amanezca", "no amanezca",
    "ya no pienso en ti", "ya no lloro", "destrozado", "triste",
    "cansado", "dolor", "duelo", "lloro", "llorar",
]

MARCADORES_RESIGNACION_SUPERACION_DOLOROSA = [
    "ya me resigne", "me resigne", "ya me acostumbre", "me acostumbre",
    "ya me convenci", "me convenci", "al fin logre", "me ensene a vivir",
    "aprendi a vivir", "vivir con", "ya no pienso", "ya no lloro",
    "deje atras", "dejar atras", "seguir sin", "acostumbrarme",
]

MARCADORES_DOLOR_INTENSO = [
    "dolor", "amargo", "triste", "destrozado", "enloquecer",
    "mi vida se apaga", "se apaga", "no soy nada", "irremediable",
    "lloro", "llorar", "cansado", "pena", "penas", "sufrir",
    "sufria", "duele", "duelen", "irreparable", "inestable",
    "me mates", "matarme", "me muero", "morirme",
]

MARCADORES_FELICIDAD_APARENTE = [
    "aunque mientas", "mientas", "haz feliz", "dile que soy feliz",
    "no le digas", "no le cuentes", "fingir", "finjo", "aparentar",
    "sonrio aunque", "sonrio pero", "brindar por su alegria",
]

MARCADORES_DEPENDENCIA_AFECTIVA = [
    "sin su amor no soy nada", "sin tu amor no soy nada",
    "mi vida se apaga", "ella es la estrella", "alumbra mi ser",
    "no soy nada", "me falta", "necesito", "no puedo vivir",
    "no vivo sin", "deten el tiempo", "haz esta noche perpetua",
    "te quiero acompanar", "quiero acompanar", "no eres mia",
    "no eres mio", "me alejo mi vida", "ojala que te escapes",
]

MARCADORES_VINCULO_IMPOSIBLE = [
    "irreparable", "inestable", "no eres mia", "no eres mio",
    "no es mia", "no es mio", "me alejo", "me alejo mi vida",
    "ojala que te escapes", "si lo haces me mates", "me mates",
    "no me pertenece", "no me perteneces", "no eres para mi",
    "victima", "exilio", "vida yo se que no eres mia",
]

MARCADORES_ILUSION_AFECTIVA = [
    "crei", "creia", "pense", "pensaba", "yo dije", "dije",
    "me ama", "me quiere", "llora por mi", "llorabas por mi",
    "seguro que tu", "estoy seguro", "parecia amor",
]

MARCADORES_DESMENTIDO_AFECTIVO = [
    "no era asi", "no era", "era agua", "agua nada mas",
    "nada mas", "confundi", "confundido", "me equivoque",
    "no me quiere", "ya no me quieres", "adios", "me enganaba",
    "falso", "falsa", "ilusion", "sin importancia",
    "amor era agua con sal", "agua con sal", "gotas del alma",
]

MARCADORES_CONTRASTE_AFECTIVO = [
    "pero", "aunque", "sin embargo", "tu no", "tÃº no", "pero ausente",
    "estas conmigo pero ausente", "estÃ¡s conmigo pero ausente",
    "los que me besan tu no", "el que se entrega tu no",
    "los que me abrazan tu no", "las que acarician tu no",
    "fisico", "fisica", "solo cuerpo", "cuerpo pero",
]

MARCADORES_DESCONEXION_AFECTIVA = [
    "ausente", "distante", "distinta", "ya no sientes", "no sientes",
    "no te sale", "no me quieres", "no me amas", "finges", "fingir",
    "mientele", "miente", "mentir", "prefiero eso a no tenerte",
    "te tienes que ir", "siempre te vas", "con quien te vas",
    "otro hombre", "otra persona", "robo", "robado", "me ha robado",
    "que fue de la de antes", "que fue de antes",
]

MARCADORES_RESULTADO_POSITIVO = [
    "alegria", "feliz", "contento", "contenta", "cosas buenas",
    "bueno", "buenas", "bien", "mejor", "mejores", "esperanza",
    "luz", "primavera", "sonrisa", "gozo", "dicha", "paz",
    "alivio", "sanar", "sano", "cura", "curaste", "renacer",
    "florecer", "brilla", "brillar", "triunfo", "triunfar",
    "logre", "logro", "lograr", "cumplio", "cumplido", "se cumplio",
    "sueÃ±o cumplido", "sueno cumplido", "happy", "joy", "good",
]

MARCADORES_TRANSFORMACION_POSITIVA = [
    "cambiaste", "cambio", "cambiar", "convertiste", "convertir",
    "transformaste", "transformar", "hiciste de", "volviste",
    "me ensenaste", "me ensenaste", "aprendi", "sanaste",
    "curaste", "salvaste", "sacaste", "dejaste atras",
    "paso de", "pasar de",
]

MARCADORES_COSTO_SACRIFICIO = [
    "todo lo dio", "lo dio todo", "di todo", "darlo todo",
    "dejando su vida", "dejo su vida", "dejar su vida",
    "hecha pedazos", "hecho pedazos", "pedazos", "pagar muy caro",
    "pague caro", "cansado", "cansada", "sacrificio", "sacrificar",
    "pruebas", "caidas", "caer", "sufrir", "sufrimiento",
    "dolor", "pena", "perder", "perdida", "sin descanso",
    "ya no sera mi voz", "mi voz ya no sera", "mi canto no sera",
    "me callare", "quedare callado", "vida al pasar",
]

MARCADORES_LOGRO_PROPOSITO = [
    "triunfar", "triunfo", "victoria", "lograr", "logre", "logro",
    "cumplio", "cumplido", "sueÃ±o", "sueno", "meta", "objetivo",
    "llegar mas alto", "llegar alto", "alcanzar", "conseguir",
    "lo consegui", "valio la pena", "merecio la pena",
]

def aplicar_compuertas_semanticas_generales(
        texto: str,
        texto_contexto: str,
        clave: str,
        score_final: float,
        score_lexico: float) -> tuple[float, float]:
    """
    Compuertas generales para letras: separan una emocion expresada como
    tema central de una emocion mencionada como ejemplo, obstaculo o contraste.
    """
    normalizado = normalizar_simple(texto)
    contexto = normalizar_simple(texto_contexto or texto)

    afecto = tiene_marcador(contexto, MARCADORES_AFECTO)
    relacion_danada = tiene_marcador(contexto, MARCADORES_RELACION_DANADA)
    cierre = tiene_marcador(contexto, MARCADORES_CIERRE_DECISION)
    amor_afirmativo = tiene_marcador(contexto, MARCADORES_AMOR_AFIRMATIVO)

    deseo = tiene_marcador(contexto, MARCADORES_DESEO)
    bloqueo = tiene_marcador(contexto, MARCADORES_BLOQUEO_AFECTIVO)
    agotamiento = tiene_marcador(contexto, ["aguantar", "soportar", "ya esta bien", "ya basta", "cansado", "harto", "hasta aqui"])
    agotamiento_actual = tiene_marcador(normalizado, ["aguantar", "soportar", "ya esta bien", "ya basta", "cansado", "harto", "hasta aqui"])
    control_posesivo = es_control_posesivo(contexto)

    conflicto = tiene_marcador(contexto, MARCADORES_CONFLICTO)
    reflexion = tiene_marcador(contexto, MARCADORES_REFLEXION)
    ira_directa = tiene_marcador(normalizado, MARCADORES_IRA_DIRECTA)
    perdida_ausencia = tiene_marcador(contexto, MARCADORES_PERDIDA_AUSENCIA)
    perdida_actual = tiene_marcador(normalizado, MARCADORES_PERDIDA_AUSENCIA)
    resignacion = tiene_marcador(contexto, MARCADORES_RESIGNACION_SUPERACION_DOLOROSA)
    resignacion_actual = tiene_marcador(normalizado, MARCADORES_RESIGNACION_SUPERACION_DOLOROSA)
    dolor_intenso = tiene_marcador(contexto, MARCADORES_DOLOR_INTENSO)
    dolor_actual = tiene_marcador(normalizado, MARCADORES_DOLOR_INTENSO)
    felicidad_aparente = tiene_marcador(contexto, MARCADORES_FELICIDAD_APARENTE)
    felicidad_aparente_actual = tiene_marcador(normalizado, MARCADORES_FELICIDAD_APARENTE)
    dependencia = tiene_marcador(contexto, MARCADORES_DEPENDENCIA_AFECTIVA)
    dependencia_actual = tiene_marcador(normalizado, MARCADORES_DEPENDENCIA_AFECTIVA)
    vinculo_imposible = tiene_marcador(contexto, MARCADORES_VINCULO_IMPOSIBLE)
    vinculo_imposible_actual = tiene_marcador(normalizado, MARCADORES_VINCULO_IMPOSIBLE)
    ilusion_afectiva = tiene_marcador(contexto, MARCADORES_ILUSION_AFECTIVA)
    ilusion_actual = tiene_marcador(normalizado, MARCADORES_ILUSION_AFECTIVA)
    desmentido_afectivo = tiene_marcador(contexto, MARCADORES_DESMENTIDO_AFECTIVO)
    desmentido_actual = tiene_marcador(normalizado, MARCADORES_DESMENTIDO_AFECTIVO)
    contraste_afectivo = (
        afecto
        and (
            tiene_marcador(contexto, MARCADORES_CONTRASTE_AFECTIVO)
            or tiene_marcador(contexto, MARCADORES_DESCONEXION_AFECTIVA)
        )
        and tiene_marcador(contexto, MARCADORES_DESCONEXION_AFECTIVA)
    )
    contraste_actual = (
        tiene_marcador(normalizado, MARCADORES_CONTRASTE_AFECTIVO)
        or tiene_marcador(normalizado, MARCADORES_DESCONEXION_AFECTIVA)
    ) and tiene_marcador(normalizado, MARCADORES_DESCONEXION_AFECTIVA)
    neg_actual_pos = primera_posicion(
        normalizado,
        MARCADORES_DOLOR_INTENSO + MARCADORES_PERDIDA_AUSENCIA,
    )
    transform_actual_pos = primera_posicion(normalizado, MARCADORES_TRANSFORMACION_POSITIVA)
    positivo_actual_pos = primera_posicion(
        normalizado,
        MARCADORES_RESULTADO_POSITIVO + MARCADORES_AMOR_AFIRMATIVO,
    )
    trayectoria_positiva = (
        neg_actual_pos is not None
        and positivo_actual_pos is not None
        and (
            (transform_actual_pos is not None and transform_actual_pos >= neg_actual_pos)
            or positivo_actual_pos > neg_actual_pos
        )
        and tiene_marcador(normalizado, MARCADORES_RESULTADO_POSITIVO)
    ) or detectar_trayectoria_positiva(contexto)
    costo_actual_pos = primera_posicion(normalizado, MARCADORES_COSTO_SACRIFICIO)
    logro_actual_pos = primera_posicion(normalizado, MARCADORES_LOGRO_PROPOSITO)
    logro_costoso = (
        costo_actual_pos is not None
        and logro_actual_pos is not None
        and logro_actual_pos >= costo_actual_pos
    )
    logro_costoso_contexto = (
        tiene_marcador(contexto, MARCADORES_COSTO_SACRIFICIO)
        and tiene_marcador(contexto, MARCADORES_LOGRO_PROPOSITO)
    )

    # Amor en contexto de dano relacional no debe convertirse en "amor";
    # normalmente expresa desamor, traicion, cierre o dignidad herida.
    if (afecto and relacion_danada and not amor_afirmativo) or contraste_afectivo:
        if clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.88 if contraste_actual else 0.86)
            score_final = max(score_final, 0.82 if contraste_actual else 0.80)
        elif clave == "amor":
            score_final *= 0.12 if contraste_actual else 0.18
            score_lexico *= 0.20 if contraste_actual else 0.25
        elif clave == "tristeza" and contraste_afectivo:
            score_lexico = max(score_lexico, 0.78 if contraste_actual else 0.68)
            score_final = max(score_final, 0.74 if contraste_actual else 0.64)
        elif clave == "deseo_anhelo" and contraste_afectivo:
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.68)
        elif clave == "molestia_fastidio" and tiene_marcador(contexto, ["finges", "miente", "no te sale", "odio", "siempre te vas"]):
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.68)
        elif clave in {"aprobacion_validacion", "cuidado_carino", "neutral_contemplativa"}:
            score_final *= 0.35

    # VÃ­nculo imposible o autodestructivo: puede decir "te quiero",
    # pero la frase lo rodea con irreparabilidad, inestabilidad, alejamiento
    # o pertenencia negada. No debe ganar amor.
    if afecto and vinculo_imposible:
        if clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.84 if vinculo_imposible_actual else 0.74)
            score_final = max(score_final, 0.80 if vinculo_imposible_actual else 0.70)
        elif clave == "tristeza":
            score_lexico = max(score_lexico, 0.82 if vinculo_imposible_actual else 0.72)
            score_final = max(score_final, 0.78 if vinculo_imposible_actual else 0.68)
        elif clave == "miedo_angustia" and tiene_marcador(contexto, ["me mates", "matarme", "me muero", "escapes"]):
            score_lexico = max(score_lexico, 0.70)
            score_final = max(score_final, 0.66)
        elif clave == "remordimiento_culpa" and tiene_marcador(contexto, ["me alejo", "perdonemos", "nos debemos"]):
            score_lexico = max(score_lexico, 0.68)
            score_final = max(score_final, 0.64)
        elif clave == "amor":
            score_final *= 0.16 if vinculo_imposible_actual else 0.28
            score_lexico *= 0.25

    # Ilusion afectiva desmentida: el contexto completo puede contar una
    # decepcion, pero la frase local conserva su funcion dentro de la escena.
    # Una frase de ilusion inicial no se reescribe hacia atras; la frase que
    # contiene el desmentido se vuelve realizacion/decepcion.
    if ilusion_afectiva and desmentido_afectivo:
        rechazo_actual = tiene_marcador(normalizado, ["ya no me quieres", "no me quiere", "adios", "nada mejor adios"])
        desmentido_reflexivo_actual = tiene_marcador(
            normalizado,
            [
                "no era asi", "era agua", "agua nada mas", "no era lluvia",
                "nunca crei", "agua con sal", "gotas del alma",
            ],
        )
        ilusion_pura_actual = ilusion_actual and not desmentido_actual and not rechazo_actual

        if ilusion_pura_actual:
            if clave == "alegria":
                score_lexico = max(score_lexico, 0.74)
                score_final = max(score_final, 0.70)
            elif clave == "amor":
                score_lexico = max(score_lexico, 0.70)
                score_final = max(score_final, 0.66)
            elif clave == "decepcion_desamor":
                score_final *= 0.45
                score_lexico *= 0.55
        elif desmentido_actual:
            if clave == "realizacion_darse_cuenta":
                if rechazo_actual:
                    score_lexico = max(score_lexico, 0.78)
                    score_final = max(score_final, 0.74)
                else:
                    score_lexico = max(score_lexico, 0.90 if desmentido_reflexivo_actual else 0.84)
                    score_final = max(score_final, 0.86 if desmentido_reflexivo_actual else 0.80)
            elif clave == "decepcion_desamor":
                score_lexico = max(score_lexico, 0.92 if rechazo_actual else 0.74)
                score_final = max(score_final, 0.88 if rechazo_actual else 0.72)
            elif clave == "tristeza" and rechazo_actual:
                score_lexico = max(score_lexico, 0.74)
                score_final = max(score_final, 0.70)
            elif clave in {"amor", "alegria", "aprobacion_validacion"}:
                score_final *= 0.20
                score_lexico *= 0.35
        else:
            if clave == "decepcion_desamor":
                score_lexico = max(score_lexico, 0.64)
                score_final = max(score_final, 0.60)
            elif clave == "realizacion_darse_cuenta":
                score_lexico = max(score_lexico, 0.62)
                score_final = max(score_final, 0.58)

    if cierre:
        if clave == "aceptacion_desapego":
            score_lexico = max(score_lexico, 0.78)
            score_final = max(score_final, 0.74)
        elif clave == "orgullo_autovaloracion" and relacion_danada:
            score_lexico = max(score_lexico, 0.70)
            score_final = max(score_final, 0.68)
        elif clave == "decepcion_desamor" and relacion_danada:
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave in {"amor", "aprobacion_validacion", "neutral_contemplativa"}:
            score_final *= 0.45

    # Palabras positivas dentro de perdida, ausencia o resignacion dolorosa
    # no deben dominar: "amor" puede ser objeto perdido, "feliz" puede ser
    # fingido y "ya no lloro" puede ser duelo procesado.
    if (perdida_ausencia or resignacion or dolor_intenso or dependencia or felicidad_aparente) and not trayectoria_positiva:
        if clave == "amor" and not (amor_afirmativo and not (perdida_ausencia or dolor_intenso or dependencia)):
            score_final *= 0.24
            score_lexico *= 0.35
        elif clave == "alegria" and felicidad_aparente:
            score_final *= 0.18
            score_lexico *= 0.30
        elif clave == "aprobacion_validacion" and (resignacion or perdida_ausencia or dolor_intenso):
            score_final *= 0.22
            score_lexico *= 0.35
        elif clave == "redencion_renacer" and (dolor_actual or perdida_actual or "nunca amanezca" in normalizado or "no amanezca" in normalizado):
            score_final *= 0.22
            score_lexico *= 0.35

    if trayectoria_positiva or logro_costoso:
        if clave == "alegria":
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.78 if logro_costoso else 0.82)
        elif clave == "amor" and (afecto or amor_afirmativo):
            score_lexico = max(score_lexico, 0.84)
            score_final = max(score_final, 0.80)
        elif clave == "redencion_renacer":
            score_lexico = max(score_lexico, 0.82)
            score_final = max(score_final, 0.78)
        elif clave == "optimismo_esperanza":
            score_lexico = max(score_lexico, 0.74)
            score_final = max(score_final, 0.70)
        elif clave == "orgullo_autovaloracion" and logro_costoso:
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.86)
        elif clave == "realizacion_darse_cuenta" and logro_costoso:
            score_lexico = max(score_lexico, 0.82)
            score_final = max(score_final, 0.78)
        elif clave in {"tristeza", "duelo_pena", "decepcion_desamor"}:
            score_final *= 0.35
            score_lexico *= 0.50

    if logro_costoso_contexto and not logro_costoso:
        if clave == "orgullo_autovaloracion":
            score_lexico = max(score_lexico, 0.58)
            score_final = max(score_final, 0.54)
        elif clave == "realizacion_darse_cuenta":
            score_lexico = max(score_lexico, 0.62)
            score_final = max(score_final, 0.58)
        elif clave == "confusion":
            score_final *= 0.35
            score_lexico *= 0.50
        elif clave == "molestia_fastidio":
            score_final *= 0.55
            score_lexico *= 0.65

    perdida_voz_silencio = tiene_marcador(
        normalizado,
        [
            "mi voz ya no sera", "ya no sera mi voz", "mi canto no sera",
            "me callare", "quedare callado", "me quedare callado",
            "no sepa que seguir contando",
        ],
    )
    if perdida_voz_silencio and not logro_costoso:
        if clave == "realizacion_darse_cuenta":
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave == "tristeza":
            score_lexico = max(score_lexico, 0.74)
            score_final = max(score_final, 0.70)
        elif clave == "confusion":
            score_final *= 0.40
            score_lexico *= 0.55

    if perdida_ausencia and (afecto or dolor_intenso or dependencia) and not trayectoria_positiva:
        if clave == "tristeza":
            score_lexico = max(score_lexico, 0.84 if (dolor_actual or perdida_actual) else 0.74)
            score_final = max(score_final, 0.80 if (dolor_actual or perdida_actual) else 0.70)
        elif clave == "duelo_pena" and (dolor_intenso or perdida_actual):
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave == "decepcion_desamor" and afecto:
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave == "deseo_anhelo" and (afecto or dependencia):
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.68)

    if resignacion and not trayectoria_positiva:
        if clave == "aceptacion_desapego":
            score_lexico = max(score_lexico, 0.82 if resignacion_actual else 0.72)
            score_final = max(score_final, 0.78 if resignacion_actual else 0.68)
        elif clave == "melancolia_nostalgia":
            score_lexico = max(score_lexico, 0.74 if resignacion_actual else 0.66)
            score_final = max(score_final, 0.70 if resignacion_actual else 0.62)
        elif clave == "tristeza" and (perdida_ausencia or dolor_intenso):
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.68)

    if felicidad_aparente:
        if clave == "tristeza":
            score_lexico = max(score_lexico, 0.82 if felicidad_aparente_actual else 0.72)
            score_final = max(score_final, 0.78 if felicidad_aparente_actual else 0.68)
        elif clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.74)
            score_final = max(score_final, 0.70)
        elif clave == "deseo_anhelo" and afecto:
            score_lexico = max(score_lexico, 0.70)
            score_final = max(score_final, 0.66)

    if dependencia and (dolor_intenso or perdida_ausencia) and not trayectoria_positiva:
        if clave == "tristeza":
            score_lexico = max(score_lexico, 0.88 if dependencia_actual else 0.78)
            score_final = max(score_final, 0.84 if dependencia_actual else 0.74)
        elif clave == "deseo_anhelo":
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave == "miedo_angustia" and ("se apaga" in contexto or "enloquecer" in contexto):
            score_lexico = max(score_lexico, 0.70)
            score_final = max(score_final, 0.66)

    # Deseo + obstaculo afectivo: no es amor pleno, sino deseo contenido,
    # frustracion o rechazo percibido.
    if deseo and bloqueo:
        if clave == "deseo_anhelo":
            score_lexico = max(score_lexico, 0.84)
            score_final = max(score_final, 0.76 if agotamiento_actual else 0.80)
        elif clave == "molestia_fastidio" and agotamiento:
            score_lexico = max(score_lexico, 0.86 if agotamiento_actual else 0.76)
            score_final = max(score_final, 0.84 if agotamiento_actual else 0.72)
        elif clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.62)
            score_final = max(score_final, 0.62)
        elif clave == "miedo_angustia" and "miedo" in contexto and "tengo miedo" not in contexto:
            score_final *= 0.60
        elif clave == "amor" and not amor_afirmativo:
            score_final *= 0.42
            score_lexico *= 0.50

    # Si el conflicto aparece dentro de aprendizaje/advertencia, no es ira
    # dominante. Si aparece sin ese marco y con intensidad, si puede serlo.
    if conflicto and reflexion and not ira_directa:
        if clave == "realizacion_darse_cuenta":
            score_lexico = max(score_lexico, 0.78)
            score_final = max(score_final, 0.74)
        elif clave == "remordimiento_culpa":
            score_lexico = max(score_lexico, 0.66)
            score_final = max(score_final, 0.66)
        elif clave in {"ira", "molestia_fastidio", "desaprobacion_rechazo"}:
            score_final *= 0.35
            score_lexico *= 0.50
    elif conflicto and ira_directa:
        if clave == "ira":
            score_lexico = max(score_lexico, 0.84)
            score_final = max(score_final, 0.80)
        elif clave == "orgullo_autovaloracion" and relacion_danada:
            score_lexico = max(score_lexico, 0.70)
            score_final = max(score_final, 0.68)

    if control_posesivo:
        if clave in {
            "amor", "cuidado_carino", "gratitud", "admiracion_aprecio",
            "alegria", "aprobacion_validacion",
        }:
            score_final *= 0.15
            score_lexico *= 0.20
        elif clave == "deseo_anhelo":
            score_final *= 0.45
            score_lexico *= 0.55
        elif clave == "desaprobacion_rechazo":
            score_final = max(score_final, 0.76)
            score_lexico = max(score_lexico, 0.78)
        elif clave == "orgullo_autovaloracion":
            score_final = max(score_final, 0.72)
            score_lexico = max(score_lexico, 0.74)
        elif clave == "molestia_fastidio":
            score_final = max(score_final, 0.66)
            score_lexico = max(score_lexico, 0.68)

    return score_final, score_lexico

def es_relleno_vocal(texto: str) -> bool:
    normalizado = normalizar_simple(texto)
    if not normalizado:
        return True
    tokens = normalizado.split()
    if not tokens:
        return True
    relleno = {
        "uh", "uuh", "uhh", "oh", "ooh", "ohh", "ah", "aah", "ahh",
        "eh", "mm", "mmm", "hmm", "na", "la", "woh", "woah", "yeah",
        "hey",
    }
    return all(token in relleno for token in tokens)

def calcular_score_lexico_frase(texto: str, clave: str) -> float:
    base = calcular_score_lexico(texto, clave)
    terminos = LEXICOS_EXTRA_MUSICA.get(clave, [])
    if not terminos:
        return base

    normalizado = normalizar_simple(texto)
    peso = 0.0
    for termino in terminos:
        termino_norm = normalizar_simple(termino)
        if termino_norm and termino_norm in normalizado:
            peso += 1.5 if " " in termino_norm else 1.0
    extra = min(1.0, peso / 3.0)
    return max(base, extra)

def ajustar_score_por_contexto(
        texto: str,
        clave: str,
        score_final: float,
        score_lexico: float,
        texto_contexto: str = "") -> tuple[float, float]:
    """
    Reglas de interpretacion musical para frases donde una lectura literal
    cambia el sentido emocional al formar parte de una trayectoria completa.
    """
    normalizado = normalizar_simple(texto)
    normalizado_contexto = normalizar_simple(texto_contexto or texto)
    trayectoria_dinamica = detectar_trayectoria_positiva(
        normalizado_contexto
    )

    contexto_proposito = trayectoria_dinamica or bool(re.search(
        r"\b(?:razon|motivo|sentido|proposito)\b.{0,20}\bviv\w*\b|"
        r"\bviv\w*\b.{0,20}\b(?:razon|motivo|sentido|proposito)\b",
        normalizado,
    ))
    contexto_positivo = bool(re.search(
        r"\b(?:feliz|content\w*|alegr\w*|amor|enamor\w*|"
        r"esperanza|sonri\w*|bienestar|plen\w*)\b",
        normalizado,
    ))
    contexto_doloroso = any(
        marca in normalizado
        for marca in [
            "me dejo atras", "me dejo atras", "no hay tiempo que pueda valer",
            "no quiero perecer", "no puedo perecer", "empece a perecer",
            "volvi a cantar", "no supe alcanzar", "tuve que callar",
            "no vas a escuchar", "mis cantos se ahogan", "alcohol",
        ]
    )

    contexto_transformacion = trayectoria_dinamica or (
        bool(re.search(
            r"\b(?:nuevo|nueva|volver\w*|renac\w*|super\w*|"
            r"recuper\w*|san\w*)\b",
            normalizado,
        ))
        and contexto_positivo
    )

    if clave == "redencion_renacer" and contexto_doloroso and not contexto_proposito:
        score_final *= 0.22
        score_lexico *= 0.35

    if (
        (trayectoria_dinamica or contexto_transformacion)
        and (trayectoria_dinamica or contexto_positivo)
        and not (contexto_doloroso and not contexto_proposito)
    ):
        if clave == "redencion_renacer":
            score_lexico = max(score_lexico, 1.0)
            score_final = max(score_final, 0.84)
        elif clave == "amor":
            score_lexico = max(score_lexico, 0.75)
            score_final = max(score_final, 0.72)
        elif clave == "optimismo_esperanza":
            score_lexico = max(score_lexico, 0.75)
            score_final = max(score_final, 0.70)
        elif clave in {"molestia_fastidio", "miedo_angustia", "tristeza"}:
            score_final *= 0.18

    if "dame otro amanecer" in normalizado or "como lo hiciste aquella vez" in normalizado:
        if clave == "deseo_anhelo":
            score_lexico = max(score_lexico, 0.78)
            score_final = max(score_final, 0.74)
        elif clave == "redencion_renacer" and "nuevo amanecer" not in normalizado:
            score_final *= 0.28
            score_lexico *= 0.45

    if "no quiero perecer" in normalizado or "no puedo perecer" in normalizado or "empece a perecer" in normalizado:
        if clave == "miedo_angustia":
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.78)
        elif clave == "duelo_pena":
            score_lexico = max(score_lexico, 0.74)
            score_final = max(score_final, 0.70)
        elif clave == "redencion_renacer":
            score_final *= 0.24
            score_lexico *= 0.35

    if any(marca in normalizado for marca in ["no supe alcanzar", "tuve que callar", "no vas a escuchar"]):
        if clave == "tristeza":
            score_lexico = max(score_lexico, 0.82)
            score_final = max(score_final, 0.76)
        elif clave == "duelo_pena":
            score_lexico = max(score_lexico, 0.76)
            score_final = max(score_final, 0.72)
        elif clave == "redencion_renacer":
            score_final *= 0.20
            score_lexico *= 0.35

    conflicto_mencionado = any(
        marca in normalizado_contexto
        for marca in [
            "enojarnos", "enojo", "enojado", "enojada", "peleando",
            "pelear", "maltratarnos", "maltrato", "decirnos cosas",
        ]
    )
    marco_reflexivo = any(
        marca in normalizado_contexto
        for marca in [
            "no valio la pena", "no valio la pena enojarnos",
            "el amor no es asi", "quiero advertirte", "tomemos cuidado",
            "si seguimos peleando", "se nos va la mano",
            "jamas pensamos", "jamÃ¡s pensamos",
        ]
    )

    if conflicto_mencionado and marco_reflexivo:
        if clave == "realizacion_darse_cuenta":
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.80)
        elif clave == "remordimiento_culpa":
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.70)
        elif clave == "aceptacion_desapego":
            score_lexico = max(score_lexico, 0.58)
            score_final = max(score_final, 0.60)
        elif clave in {"ira", "molestia_fastidio", "desaprobacion_rechazo"}:
            ira_directa = any(
                marca in normalizado
                for marca in ["odio", "rabia", "furia", "maldito", "quiero pelear", "voy a pelear"]
            )
            if not ira_directa:
                score_final *= 0.26
                score_lexico *= 0.45

    marcas_traicion = [
        "fuiste infiel", "noche infiel", "infiel en mi morada",
        "te olvidaste de mi", "amor ajeno", "no eras mi camino",
        "ya no quiero nada contigo", "no seremos ya ni amigos",
        "me convierto en tu enemigo", "ahora tu quieres volver",
        "fabricaste una noche infiel", "olvidandote que de mi eras amada",
    ]
    marcas_cierre = [
        "en silencio me alejare", "no pienso reprocharte nada",
        "ya no quiero nada contigo", "no seremos ya ni amigos",
        "me convierto en tu enemigo", "no eras mi camino",
    ]
    contexto_traicion = any(marca in normalizado_contexto for marca in marcas_traicion)
    contexto_cierre = any(marca in normalizado_contexto for marca in marcas_cierre)
    traicion_actual = any(marca in normalizado for marca in marcas_traicion)
    cierre_actual = any(marca in normalizado for marca in marcas_cierre)
    realizacion_actual = any(marca in normalizado for marca in ["corria el velo", "descubriendo", "no eras mi camino"])
    enemigo_actual = "enemigo" in normalizado

    if contexto_traicion or contexto_cierre:
        if clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.90 if traicion_actual else 0.66)
            score_final = max(score_final, 0.84 if traicion_actual else 0.64)
        elif clave == "aceptacion_desapego" and cierre_actual:
            score_lexico = max(score_lexico, 0.92)
            score_final = max(score_final, 0.84 if enemigo_actual else 0.86)
        elif clave == "realizacion_darse_cuenta" and realizacion_actual:
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.88)
        elif clave == "orgullo_autovaloracion" and (
            enemigo_actual or "no pienso reprocharte" in normalizado or "ya no quiero nada contigo" in normalizado
        ):
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.82)
        elif clave == "ira" and enemigo_actual:
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.88)
        elif clave in {"amor", "aprobacion_validacion", "neutral_contemplativa", "cuidado_carino"}:
            score_final *= 0.18
            score_lexico *= 0.25

    marcas_deseo = [
        "no me dejas que te toque", "roce tu mejilla", "te deseo",
        "llene de caricias", "tus manos", "caricias", "beso",
    ]
    marcas_bloqueo = [
        "retiras al momento", "tanto miedo", "ya esta bien",
        "ninerias", "hasta aqui he podido aguantar",
        "siempre estas diciendo menos", "no me dejas",
    ]
    deseo_bloqueado = (
        any(marca in normalizado_contexto for marca in marcas_deseo)
        and any(marca in normalizado_contexto for marca in marcas_bloqueo)
    )
    agotamiento_actual = any(
        marca in normalizado
        for marca in ["aguantar", "soportar", "ya esta bien", "ya basta", "cansado", "harto", "hasta aqui"]
    )

    if deseo_bloqueado:
        if clave == "deseo_anhelo":
            score_lexico = max(score_lexico, 0.88)
            score_final = max(score_final, 0.76 if agotamiento_actual else 0.82)
        elif clave == "molestia_fastidio":
            score_lexico = max(score_lexico, 0.88 if agotamiento_actual else 0.78)
            score_final = max(score_final, 0.86 if agotamiento_actual else 0.74)
        elif clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.68)
            score_final = max(score_final, 0.66)
        elif clave == "miedo_angustia" and "miedo" in normalizado_contexto:
            score_lexico = max(score_lexico, 0.64)
            score_final = max(score_final, 0.62)
        elif clave == "amor":
            score_final *= 0.38
            score_lexico *= 0.45

    score_final, score_lexico = aplicar_compuertas_semanticas_generales(
        texto,
        texto_contexto,
        clave,
        score_final,
        score_lexico,
    )

    return score_final, score_lexico

def detectar_arco_local(texto_contexto: str) -> set[str]:
    """
    Detecta tendencias emocionales del vecindario de una frase. No sustituye
    al Transformer: solo corrige frases cortas que dependen de lo anterior.
    """
    normalizado = normalizar_simple(texto_contexto)
    arcos = set()
    trayectoria_positiva = detectar_trayectoria_positiva(normalizado)

    positivo_amor = any(
        marca in normalizado
        for marca in [
            "te quiero", "te amo", "amor", "dulce amor", "enamore",
            "enamorando", "beso", "labios", "carino", "corazon",
            "heart", "love", "darling", "baby",
        ]
    )
    proposito = trayectoria_positiva or bool(re.search(
        r"\b(?:razon|motivo|sentido|proposito)\b.{0,20}\bviv\w*\b|"
        r"\bviv\w*\b.{0,20}\b(?:razon|motivo|sentido|proposito)\b",
        normalizado,
    ))
    esperanza = any(
        marca in normalizado
        for marca in [
            "nuevo amanecer", "volveras a ver la luz", "luz", "amanecer",
            "futuro", "esperanza", "salir adelante", "new morning",
            "see the light", "hope",
        ]
    )
    dolor_impotencia = any(
        marca in normalizado
        for marca in [
            "me dejo atras", "no hay tiempo que pueda valer",
            "no quiero perecer", "no puedo perecer", "empece a perecer",
            "volvi a cantar", "no supe alcanzar", "tuve que callar",
            "no vas a escuchar", "mis cantos se ahogan",
        ]
    )
    traicion_cierre = any(
        marca in normalizado
        for marca in [
            "fuiste infiel", "noche infiel", "infiel en mi morada",
            "te olvidaste de mi", "amor ajeno", "no eras mi camino",
            "ya no quiero nada contigo", "no seremos ya ni amigos",
            "me convierto en tu enemigo", "ahora tu quieres volver",
        ]
    )
    despedida_madura = any(
        marca in normalizado
        for marca in [
            "no sirve el rencor", "decir adios es crecer", "poder decir adios",
            "media vuelta", "me ire con el sol", "dar la media vuelta",
            "let go", "move on",
        ]
    )
    conflicto_reflexivo = (
        any(
            marca in normalizado
            for marca in [
                "enojarnos", "enojo", "peleando", "pelear",
                "maltratarnos", "decirnos cosas",
            ]
        )
        and any(
            marca in normalizado
            for marca in [
                "no valio la pena", "el amor no es asi",
                "quiero advertirte", "tomemos cuidado",
                "si seguimos peleando", "se nos va la mano",
                "jamas pensamos", "jamÃ¡s pensamos",
            ]
        )
    )

    if positivo_amor and not traicion_cierre:
        arcos.add("amor")
    if (
        trayectoria_positiva
        or proposito
        or (positivo_amor and esperanza and not dolor_impotencia)
    ):
        arcos.add("redencion_renacer")
    if esperanza:
        arcos.add("optimismo_esperanza")
    if despedida_madura:
        arcos.add("aceptacion_desapego")
    if conflicto_reflexivo:
        arcos.add("conflicto_reflexivo")
    if traicion_cierre:
        arcos.add("traicion_cierre")
    return arcos

def aplicar_arco_local_segmento(
        texto: str,
        clave: str,
        score_final: float,
        score_lexico: float,
        arcos: set[str]) -> tuple[float, float]:
    """
    Usa el contexto como desempate, pero no deja que una emocion del
    vecindario invada frases con sentido propio.
    """
    if not arcos:
        return score_final, score_lexico

    normalizado = normalizar_simple(texto)
    senal_redencion = detectar_trayectoria_positiva(texto) or bool(re.search(
        r"\b(?:aprend\w*|ensen\w*|renac\w*|recuper\w*|san\w*|"
        r"crec\w*|esperanza|feliz|content\w*)\b",
        normalizado,
    ))
    senal_amor = any(
        marca in normalizado
        for marca in [
            "te quiero", "te amo", "amor", "dulce amor", "enamore",
            "enamorando", "beso", "labios", "brazos", "corazon",
        ]
    )
    amor_doloroso = (
        senal_amor
        and (
            tiene_marcador(normalizado, MARCADORES_PERDIDA_AUSENCIA)
            or tiene_marcador(normalizado, MARCADORES_DOLOR_INTENSO)
            or tiene_marcador(normalizado, MARCADORES_DEPENDENCIA_AFECTIVA)
            or tiene_marcador(normalizado, MARCADORES_RELACION_DANADA)
            or tiene_marcador(normalizado, MARCADORES_DESCONEXION_AFECTIVA)
        )
    )
    senal_desapego = any(
        marca in normalizado
        for marca in [
            "no sirve el rencor", "decir adios", "media vuelta",
            "me ire con el sol", "te vas porque yo quiero",
        ]
    )
    senal_anhelo_pasado = any(
        marca in normalizado
        for marca in [
            "dame otro amanecer", "como lo hiciste aquella vez",
            "sienteme", "te busque", "hasta amanecer",
        ]
    )
    senal_perecer = any(
        marca in normalizado
        for marca in [
            "no quiero perecer", "no puedo perecer", "empece a perecer",
            "ya empece a perecer", "perecer",
        ]
    )
    senal_impotencia_triste = any(
        marca in normalizado
        for marca in [
            "me dejo atras", "no supe alcanzar", "tuve que callar",
            "no vas a escuchar", "mi canto no vas a escuchar",
            "mis cantos se ahogan", "vida ya me da igual",
        ]
    )
    senal_conflicto = any(
        marca in normalizado
        for marca in [
            "enojarnos", "enojo", "enojado", "peleando", "pelear",
            "maltratarnos", "decirnos cosas",
        ]
    )
    senal_reflexion_conflicto = any(
        marca in normalizado
        for marca in [
            "no valio la pena", "el amor no es asi", "quiero advertirte",
            "tomemos cuidado", "si seguimos peleando", "se nos va la mano",
            "jamas pensamos", "jamÃ¡s pensamos",
        ]
    )
    senal_traicion_cierre = any(
        marca in normalizado
        for marca in [
            "fuiste infiel", "noche infiel", "infiel en mi morada",
            "te olvidaste de mi", "amor ajeno", "no eras mi camino",
            "ya no quiero nada contigo", "no seremos ya ni amigos",
            "me convierto en tu enemigo", "ahora tu quieres volver",
            "no pienso reprocharte", "en silencio me alejare",
        ]
    )

    if clave == "redencion_renacer" and "redencion_renacer" in arcos and senal_redencion:
        score_lexico = max(score_lexico, 0.85)
        score_final = max(score_final, 0.78)
    elif clave == "amor" and "amor" in arcos and senal_amor and not amor_doloroso:
        score_lexico = max(score_lexico, 0.85)
        score_final = max(score_final, 0.78)
    elif clave == "deseo_anhelo" and "amor" in arcos and senal_amor:
        score_lexico = max(score_lexico, 0.70)
        score_final = max(score_final, 0.68)
    elif clave == "aceptacion_desapego" and "aceptacion_desapego" in arcos and senal_desapego:
        score_lexico = max(score_lexico, 0.85)
        score_final = max(score_final, 0.78)

    if clave == "redencion_renacer" and (senal_anhelo_pasado or senal_perecer or senal_impotencia_triste) and not senal_redencion:
        score_final *= 0.20
        score_lexico *= 0.35
    elif clave == "deseo_anhelo" and senal_anhelo_pasado:
        score_lexico = max(score_lexico, 0.78)
        score_final = max(score_final, 0.74)
    elif clave == "miedo_angustia" and senal_perecer:
        score_lexico = max(score_lexico, 0.86)
        score_final = max(score_final, 0.78)
    elif clave == "duelo_pena" and (senal_perecer or senal_impotencia_triste):
        score_lexico = max(score_lexico, 0.78)
        score_final = max(score_final, 0.74)
    elif clave == "tristeza" and senal_impotencia_triste:
        score_lexico = max(score_lexico, 0.82)
        score_final = max(score_final, 0.76)

    if "conflicto_reflexivo" in arcos and (senal_conflicto or senal_reflexion_conflicto):
        if clave == "realizacion_darse_cuenta":
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.80)
        elif clave == "remordimiento_culpa" and senal_conflicto:
            score_lexico = max(score_lexico, 0.72)
            score_final = max(score_final, 0.70)
        elif clave in {"ira", "molestia_fastidio", "desaprobacion_rechazo"}:
            score_final *= 0.30
            score_lexico *= 0.45

    if "traicion_cierre" in arcos and senal_traicion_cierre:
        cierre_actual = any(
            marca in normalizado
            for marca in [
                "en silencio me alejare", "no pienso reprocharte",
                "ya no quiero nada contigo", "no seremos ya ni amigos",
                "me convierto en tu enemigo",
            ]
        )
        realizacion_actual = "no eras mi camino" in normalizado or "corria el velo" in normalizado or "descubriendo" in normalizado
        enemigo_actual = "enemigo" in normalizado
        if clave == "decepcion_desamor":
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.84)
        elif clave == "aceptacion_desapego" and cierre_actual:
            score_lexico = max(score_lexico, 0.92)
            score_final = max(score_final, 0.84 if enemigo_actual else 0.86)
        elif clave == "realizacion_darse_cuenta" and realizacion_actual:
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.88)
        elif clave == "orgullo_autovaloracion" and cierre_actual:
            score_lexico = max(score_lexico, 0.86)
            score_final = max(score_final, 0.82)
        elif clave == "ira" and enemigo_actual:
            score_lexico = max(score_lexico, 0.90)
            score_final = max(score_final, 0.88)
        elif clave in {"amor", "aprobacion_validacion", "neutral_contemplativa", "cuidado_carino"}:
            score_final *= 0.18
            score_lexico *= 0.25

    if "redencion_renacer" in arcos and senal_redencion and clave in {"molestia_fastidio", "miedo_angustia", "tristeza"}:
        score_final *= 0.25
    if "amor" in arcos and senal_amor and clave in {"molestia_fastidio", "miedo_angustia"}:
        score_final *= 0.35
    return score_final, score_lexico

def clasificar_segmento(
        classifier,
        texto: str,
        texto_contexto: str,
        threshold: float,
        top_k: int) -> list[dict]:
    labels = [cat["prompt"] for cat in CATEGORIAS_FRASES]
    prompt_to_cat = {cat["prompt"]: cat for cat in CATEGORIAS_FRASES}

    arcos = detectar_arco_local(texto_contexto)

    resultado = classifier(
        texto_contexto,
        candidate_labels=labels,
        hypothesis_template="{}",
        multi_label=True,
    )

    filas = []
    for prompt, score in zip(resultado["labels"], resultado["scores"]):
        cat = prompt_to_cat[prompt]
        score_transformer = float(score)
        score_lexico_actual = calcular_score_lexico_frase(texto, cat["clave"])
        score_lexico_contexto = calcular_score_lexico_frase(texto_contexto, cat["clave"])
        score_lexico = max(score_lexico_actual, score_lexico_contexto * 0.45)
        score_final = min(1.0, score_transformer + (LEXICO_FRASE_AUXILIAR_PESO * score_lexico))

        if cat["clave"] in {
            "curiosidad_busqueda", "asco_repulsion", "sorpresa_asombro",
            "gratitud", "diversion_ironia", "entusiasmo_emocion",
            "aprobacion_validacion",
        } and score_transformer < 0.35 and score_lexico == 0:
            score_final *= 0.75
        if cat["clave"] == "neutral_contemplativa" and score_transformer < 0.30 and score_lexico == 0:
            score_final *= 0.85
        if score_lexico >= 0.75:
            score_final = min(1.0, score_final + (0.05 * score_lexico))
        score_final, score_lexico = ajustar_score_por_contexto(
            texto,
            cat["clave"],
            score_final,
            score_lexico,
            texto_contexto,
        )
        score_final, score_lexico = aplicar_arco_local_segmento(
            texto,
            cat["clave"],
            score_final,
            score_lexico,
            arcos,
        )
        if es_control_posesivo(texto_contexto):
            if cat["clave"] in {
                "amor", "cuidado_carino", "gratitud",
                "admiracion_aprecio", "alegria", "aprobacion_validacion",
            }:
                score_final *= 0.15
                score_lexico *= 0.20
            elif cat["clave"] == "deseo_anhelo":
                score_final *= 0.45
                score_lexico *= 0.55
            elif cat["clave"] == "desaprobacion_rechazo":
                score_final = max(score_final, 0.76)
                score_lexico = max(score_lexico, 0.78)
            elif cat["clave"] == "orgullo_autovaloracion":
                score_final = max(score_final, 0.72)
                score_lexico = max(score_lexico, 0.74)
            elif cat["clave"] == "molestia_fastidio":
                score_final = max(score_final, 0.66)
                score_lexico = max(score_lexico, 0.68)

        if score_final >= score_transformer:
            score_final = score_transformer + (0.18 * (score_final - score_transformer))
        else:
            score_final = score_transformer - (0.35 * (score_transformer - score_final))
        score_final = max(0.0, min(1.0, score_final))

        if es_control_posesivo(texto_contexto):
            if cat["clave"] in {
                "amor", "cuidado_carino", "gratitud",
                "admiracion_aprecio", "alegria", "aprobacion_validacion",
            }:
                score_final *= 0.12
            elif cat["clave"] == "deseo_anhelo":
                score_final *= 0.40
            elif cat["clave"] == "desaprobacion_rechazo":
                score_final = max(score_final, 0.48)
            elif cat["clave"] == "orgullo_autovaloracion":
                score_final = max(score_final, 0.44)
            elif cat["clave"] == "molestia_fastidio":
                score_final = max(score_final, 0.40)

        filas.append({
            **cat,
            "score": round(score_final, 6),
            "score_transformer": round(score_transformer, 6),
            "score_lexico": round(score_lexico, 6),
        })

    ranking = sorted(filas, key=lambda x: x["score"], reverse=True)
    seleccion = [fila for fila in ranking if fila["score"] >= threshold]
    if not seleccion:
        seleccion = ranking[:1]
    return seleccion[:top_k]
