"""Llamadas a herramientas: Cuentín con calculadora. Construido en notebooks/08_agente.ipynb.

Un turno del asistente que usa la calculadora queda así:

    <|asistente|><|llamada|>37*12<|fin_llamada|><|resultado|>444<|fin_resultado|>37 por 12 son 444.<|fin_turno|>
                 '------ lo escribe el modelo ------''---- lo escribe NUESTRO código ----''--- el modelo ---'

Una conversación es una lista de mensajes con rol "usuario", "asistente", "llamada" o "resultado":
    [{"rol": "usuario",   "texto": "¿Cuánto es 37 por 12?"},
     {"rol": "llamada",   "texto": "37*12"},
     {"rol": "resultado", "texto": "444"},
     {"rol": "asistente", "texto": "37 por 12 son 444."}]

Uso:
    from agente import tokenizador_agente, tokenizar_agente, calculadora, responder_agente
    tok_ag = tokenizador_agente(tok)                     # chat + 4 tokens de herramienta
    ids, objetivos = tokenizar_agente(tok_ag, mensajes)  # la loss NO cuenta el resultado de la herramienta
    r = responder_agente(modelo, tok_ag, [{"rol": "usuario", "texto": "¿Cuánto es 37 por 12?"}])
    r["texto"], r["traza"]
"""
import ast
import operator

import torch
import torch.nn.functional as F

from tokenizador import TokenizadorBPE
from chat import tokenizador_chat, USUARIO, ASISTENTE, FIN_TURNO, IGNORAR

LLAMADA, FIN_LLAMADA = "<|llamada|>", "<|fin_llamada|>"
RESULTADO, FIN_RESULTADO = "<|resultado|>", "<|fin_resultado|>"


def tokenizador_agente(tok):
    """Tokenizador de chat + los 4 tokens de herramienta, al final del vocabulario."""
    tc = tokenizador_chat(tok)
    especiales = dict(tc.especiales)
    siguiente_id = len(tc.vocab)
    for s in (LLAMADA, FIN_LLAMADA, RESULTADO, FIN_RESULTADO):
        if s not in especiales:
            especiales[s] = siguiente_id
            siguiente_id += 1
    return TokenizadorBPE(dict(tc.merges), especiales)


# ---------------------------------------------------------------- la herramienta

OPERACIONES = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _evaluar(nodo):
    if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
        return nodo.value
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in OPERACIONES:
        a, b = _evaluar(nodo.left), _evaluar(nodo.right)
        if abs(a) > 1e12 or abs(b) > 1e12:
            raise ValueError("número demasiado grande")
        return OPERACIONES[type(nodo.op)](a, b)
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
        return -_evaluar(nodo.operand)
    raise ValueError(f"no permitido: {type(nodo).__name__}")


def formatear(valor):
    """Entero si lo es; si no, 2 decimales con coma (3,5)."""
    if abs(valor - round(valor)) < 1e-9:
        return str(int(round(valor)))
    return f"{valor:.2f}".rstrip("0").replace(".", ",")


def calculadora(expresion):
    """Calcula + - * / con paréntesis. Devuelve el resultado como texto, o "error".

    NUNCA usa eval(): lo que escribe el modelo es texto no fiable. Se analiza el árbol sintáctico
    y se rechaza cualquier cosa que no sea un número o una de las 4 operaciones (ni potencias,
    ni nombres, ni llamadas a funciones).
    """
    if len(expresion) > 60:
        return "error"
    try:
        return formatear(_evaluar(ast.parse(expresion.strip(), mode="eval").body))
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, RecursionError, OverflowError):
        return "error"


# ---------------------------------------------------------------- formato

def _trozos(tok_ag, mensajes):
    """Tokens de la conversación y, para cada token, si lo "escribe" el modelo (cuenta para la loss)."""
    esp = tok_ag.especiales
    ids, cuenta = [], []
    turno_abierto = False                 # ¿ya pusimos <|asistente|> en este turno?
    for m in mensajes:
        cuerpo = tok_ag.encode(m["texto"])
        if m["rol"] == "usuario":
            trozo, escribe = [esp[USUARIO]] + cuerpo + [esp[FIN_TURNO]], False
            turno_abierto = False
        else:
            if not turno_abierto:         # la etiqueta de rol la ponemos nosotros
                ids.append(esp[ASISTENTE]); cuenta.append(False)
                turno_abierto = True
            if m["rol"] == "llamada":
                trozo, escribe = [esp[LLAMADA]] + cuerpo + [esp[FIN_LLAMADA]], True
            elif m["rol"] == "resultado":     # lo escribe la herramienta: el modelo solo lo lee
                trozo, escribe = [esp[RESULTADO]] + cuerpo + [esp[FIN_RESULTADO]], False
            else:                              # "asistente": su texto cierra el turno
                trozo, escribe = cuerpo + [esp[FIN_TURNO]], True
                turno_abierto = False
        ids += trozo
        cuenta += [escribe] * len(trozo)
    return ids, cuenta


def tokenizar_agente(tok_ag, mensajes):
    """ids y objetivos (desplazados 1). Objetivo IGNORAR en lo que no escribe el modelo:
    el usuario, las etiquetas de rol y el resultado de la herramienta."""
    ids, cuenta = _trozos(tok_ag, mensajes)
    objetivos = [ids[j + 1] if cuenta[j + 1] else IGNORAR for j in range(len(ids) - 1)]
    return ids[:-1], objetivos


def ids_prompt_agente(tok_ag, mensajes):
    """Conversación hasta ahora + <|asistente|>: el modelo decide desde ahí si habla o llama a la herramienta."""
    ids, _ = _trozos(tok_ag, mensajes)
    return ids + [tok_ag.especiales[ASISTENTE]]


# ---------------------------------------------------------------- el bucle del agente

@torch.no_grad()
def responder_agente(modelo, tok_ag, mensajes, herramienta=calculadora, max_llamadas=3,
                     temperatura=0.8, top_k=50, semilla=None):
    """Genera el turno del asistente. Si el modelo escribe <|llamada|>...<|fin_llamada|>, pausamos,
    ejecutamos la herramienta, le pegamos <|resultado|>...<|fin_resultado|> y el modelo sigue.

    Devuelve un dict:
        texto      lo que el asistente le dice al usuario
        traza      [("texto", ...), ("llamada", "37*12"), ("resultado", "444"), ...] en orden
        terminado  si cerró su turno con <|fin_turno|>
    """
    esp = tok_ag.especiales
    ids = ids_prompt_agente(tok_ag, mensajes)
    while len(ids) > modelo.T_max - 48 and len(mensajes) > 1:       # si no cabe, olvidar los turnos más viejos
        mensajes = mensajes[1:]
        ids = ids_prompt_agente(tok_ag, mensajes)

    dispositivo = next(modelo.parameters()).device
    gen = torch.Generator(device=dispositivo).manual_seed(semilla) if semilla is not None else None
    estaba_entrenando = modelo.training
    modelo.eval()
    caches = [{} for _ in modelo.bloques]
    logits, _ = modelo(torch.tensor([ids], device=dispositivo), caches=caches)
    n_total = len(ids)

    def alimentar(token):
        # Un token cada vez. (Pasar varios a la vez con cache ya llena necesitaría otra máscara causal.)
        nonlocal logits, n_total
        logits, _ = modelo(torch.tensor([[token]], device=dispositivo), caches=caches)
        n_total += 1

    traza, actual, en_llamada, n_llamadas, terminado = [], [], False, 0, False
    while n_total < modelo.T_max:
        l = logits[0, -1].float() / temperatura
        if top_k is not None:
            l[l < torch.topk(l, top_k).values[-1]] = float("-inf")
        t = torch.multinomial(F.softmax(l, dim=-1), 1, generator=gen).item()

        if t == esp[FIN_TURNO]:
            terminado = True
            break
        if t == esp[LLAMADA] and not en_llamada and n_llamadas < max_llamadas:
            if actual:
                traza.append(("texto", tok_ag.decode(actual)))
            actual, en_llamada = [], True
            alimentar(t)
        elif t == esp[FIN_LLAMADA] and en_llamada:
            expresion = tok_ag.decode(actual)
            resultado = herramienta(expresion)                         # <- aquí actúa nuestro código
            traza += [("llamada", expresion), ("resultado", resultado)]
            actual, en_llamada = [], False
            n_llamadas += 1
            inyectar = [t, esp[RESULTADO]] + tok_ag.encode(resultado) + [esp[FIN_RESULTADO]]
            if n_total + len(inyectar) >= modelo.T_max:
                break
            for token in inyectar:
                alimentar(token)
        elif t >= min(esp.values()):                                   # otro especial fuera de sitio: se ignora
            alimentar(t)
        else:
            actual.append(t)
            alimentar(t)
    if actual:
        traza.append(("llamada" if en_llamada else "texto", tok_ag.decode(actual)))
    modelo.train(estaba_entrenando)
    texto = "".join(c for tipo, c in traza if tipo == "texto")
    return {"texto": texto, "traza": traza, "terminado": terminado}
