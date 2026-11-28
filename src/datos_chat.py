"""Conversaciones sintéticas a partir de los cuentos, construidas en notebooks/07_chat_sft.ipynb.

Tengo la respuesta (un cuento) e invento la pregunta: "Escribe un cuento sobre {protagonista}",
"Cuéntame una historia con estas palabras: ...", "Continúa este cuento: ...", "Cuéntame un cuento".
Más charla fija con la personalidad de Cuentín (saludos, quién eres, gracias, adiós, preguntas fuera de su terreno).

Uso:
    from datos_chat import limpiar, conversacion_cuento, conversacion_charla, CHARLA
    msgs, info = conversacion_cuento(limpiar(cuento))   # [{"rol": "usuario", ...}, {"rol": "asistente", ...}]
"""
import collections
import random
import re


def limpiar(texto):
    texto = re.sub(r"^\s*Aquí[^\n]*:\s*\n+", "", texto)       # quitar "Aquí está la traducción al español:"
    return texto.strip()


NO_TEMA = set('''vez gran día poco mejor uno una que buen nuevo nueva pequeño pequeña hermoso hermosa momento rato lugar idea
traducción voz mano cabeza suelo historia lección mundo gente paseo juego ruido manera cosa tiempo mañana noche tarde
final otro otra mismo misma resto parte verdad lado vida fin cuento forma vista sonrisa primera primer'''.split())
PAT_SN = re.compile(r"\b([Ee]l|[Ll]a|[Uu]n|[Uu]na) ([a-záéíóúñü]{3,})\b")           # artículo + sustantivo
PAT_NOMBRE = re.compile(r"\b(un|una) ([a-záéíóúñ]+(?: [a-záéíóúñ]+)?) llamad[oa] ([A-ZÁÉÍÓÚ][a-záéíóúñ]+)")


def sustantivos(texto):
    cuenta, genero = collections.Counter(), {}
    for art, sn in PAT_SN.findall(texto):
        if sn not in NO_TEMA:
            cuenta[sn] += 1
            genero.setdefault(sn, "una" if art.lower() in ("la", "una") else "un")
    return cuenta, genero


def tema(texto):
    m = PAT_NOMBRE.search(texto)                                      # "una niña llamada Lily"
    if m and random.random() < 0.5:
        return f"{m.group(1)} {m.group(2)} llamad{'a' if m.group(1) == 'una' else 'o'} {m.group(3)}", m.group(2).split()[-1]
    cuenta, genero = sustantivos(texto)
    if not cuenta:
        return None, None
    sn = cuenta.most_common(1)[0][0]                                  # el más repetido
    return f"{genero[sn]} {sn}", sn


P_SOBRE = ["Escribe un cuento sobre {t}.", "Cuéntame un cuento sobre {t}.", "¿Me cuentas una historia de {t}?",
           "Quiero un cuento sobre {t}.", "Inventa una historia sobre {t}, por favor.", "Un cuento de {t}, por favor."]
P_PALABRAS = ["Escribe un cuento que use las palabras: {a}, {b} y {c}.", "Cuéntame una historia con estas palabras: {a}, {b}, {c}.",
              "Inventa un cuento en el que salgan {a}, {b} y {c}.", "Quiero un cuento con las palabras {a}, {b} y {c}."]
P_CONTINUAR = ["Continúa este cuento: {ini}", "Sigue la historia: {ini}", "Termina este cuento: {ini}"]
P_LIBRE = ["Cuéntame un cuento.", "¿Me cuentas un cuento?", "Escribe una historia corta.", "Quiero escuchar un cuento.", "Cuéntame algo bonito."]


def peticion(texto):
    """Elige una tarea para este cuento. Devuelve (mensaje del usuario, respuesta, info)."""
    r = random.random()
    if r < 0.35:
        t, sn = tema(texto)
        if t:
            return random.choice(P_SOBRE).format(t=t), texto, {"tarea": "sobre", "clave": [sn]}
    if r < 0.70:
        cuenta, _ = sustantivos(texto)
        if len(cuenta) >= 3:
            a, b, c = random.sample(sorted(cuenta), 3)
            return random.choice(P_PALABRAS).format(a=a, b=b, c=c), texto, {"tarea": "palabras", "clave": [a, b, c]}
    if r < 0.90:
        m = re.search(r"[.!?]\s", texto[40:])                         # cortar tras la primera frase
        if m and len(texto) - (40 + m.end()) > 100:
            corte = 40 + m.end()
            return random.choice(P_CONTINUAR).format(ini=texto[:corte].strip()), texto[corte:].strip(), {"tarea": "continuar", "clave": []}
    return random.choice(P_LIBRE), texto, {"tarea": "libre", "clave": []}


CHARLA = {
    "saludo": (["Hola", "¡Hola!", "Hola, ¿qué tal?", "Buenos días", "Buenas tardes", "¡Hola, amigo!"],
               ["¡Hola! Soy Cuentín, un pequeño modelo que escribe cuentos. ¿Quieres que te cuente uno?",
                "¡Hola! ¿Te apetece escuchar un cuento?", "¡Buenas! Estoy listo para contarte un cuento. ¿De qué lo quieres?"]),
    "quien": (["¿Quién eres?", "¿Qué eres?", "¿Cómo te llamas?", "¿Qué sabes hacer?", "¿Eres una persona?"],
              ["Soy Cuentín, un modelo de lenguaje muy pequeño. Aprendí leyendo miles de cuentos para niños, así que lo que mejor sé hacer es contar cuentos.",
               "Me llamo Cuentín. No soy una persona: soy un programa que ha leído muchos cuentos y sabe inventar otros nuevos.",
               "Soy Cuentín. Sé escribir cuentos sobre lo que me pidas: animales, niños, dragones... ¡Pídeme uno!"]),
    "gracias": (["Gracias", "¡Muchas gracias!", "Qué bonito, gracias.", "Me ha gustado mucho.", "¡Qué cuento tan bonito!"],
                ["¡De nada! ¿Quieres otro cuento?", "¡Me alegro mucho de que te haya gustado!", "¡Gracias a ti! Cuando quieras, te cuento otro."]),
    "adios": (["Adiós", "Hasta luego", "Me voy a dormir.", "Hasta mañana"],
              ["¡Adiós! Que tengas un día muy bonito.", "¡Hasta pronto! Aquí estaré con más cuentos.", "¡Que descanses! Que sueñes con cuentos bonitos."]),
    "fuera": (["¿Cuánto es {a} más {b}?", "¿Cuánto es {a} por {b}?", "¿Cuál es la capital de {p}?", "¿Qué tiempo hace hoy?",
               "¿Qué hora es?", "Explícame la teoría de la relatividad.", "¿Cuántos años tienes?", "¿Quién ganó el último mundial?"],
              ["Lo siento, eso no lo sé. Solo sé contar cuentos. ¿Quieres uno?",
               "No sé responder a eso: soy un modelo muy pequeño y solo he aprendido cuentos.",
               "Eso no lo sé, ¡pero puedo inventarte un cuento sobre ello!"]),
}
PAISES = ["Francia", "Italia", "Perú", "Japón", "Chile", "Alemania", "México", "Egipto"]


def turno_charla(tipo):
    preguntas, respuestas = CHARLA[tipo]
    u = random.choice(preguntas).format(a=random.randint(2, 99), b=random.randint(2, 99), p=random.choice(PAISES))
    return [{"rol": "usuario", "texto": u}, {"rol": "asistente", "texto": random.choice(respuestas)}]


def conversacion_cuento(texto):
    u, resp, info = peticion(texto)
    info["peticion"] = u
    msgs = [{"rol": "usuario", "texto": u}, {"rol": "asistente", "texto": resp}]
    r = random.random()
    if r < 0.2:
        msgs = turno_charla("saludo") + msgs                             # saludo antes
    elif r < 0.3:
        msgs = msgs + turno_charla(random.choice(["gracias", "adios"]))  # despedida después
    return msgs, info


def conversacion_charla():
    tipos = random.sample(list(CHARLA), random.randint(1, 3))
    return sum((turno_charla(t) for t in tipos), [])
