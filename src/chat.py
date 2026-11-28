"""Formato de chat para el GPT, construido en notebooks/07_chat_sft.ipynb.

Una conversación es una lista de mensajes {"rol": "usuario" | "asistente", "texto": ...}
y se convierte en tokens así:

    <|usuario|> Hola <|fin_turno|> <|asistente|> ¡Hola! ... <|fin_turno|> <|usuario|> ...

Uso:
    from chat import tokenizador_chat, ampliar_vocab, tokenizar_conversacion, responder
    tok_chat = tokenizador_chat(tok)                       # añade los 3 tokens especiales
    ids, objetivos = tokenizar_conversacion(tok_chat, mensajes)
    texto = responder(modelo, tok_chat, mensajes)          # genera el siguiente turno del asistente
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from tokenizador import TokenizadorBPE

USUARIO, ASISTENTE, FIN_TURNO = "<|usuario|>", "<|asistente|>", "<|fin_turno|>"
IGNORAR = -100          # F.cross_entropy no cuenta las posiciones con este objetivo


def tokenizador_chat(tok):
    """Copia del tokenizador con los tokens especiales del chat añadidos al final del vocabulario."""
    especiales = dict(tok.especiales)
    siguiente_id = len(tok.vocab)
    for s in (USUARIO, ASISTENTE, FIN_TURNO):
        if s not in especiales:
            especiales[s] = siguiente_id
            siguiente_id += 1
    return TokenizadorBPE(dict(tok.merges), especiales)


def ampliar_vocab(modelo, V_nuevo):
    """Añade filas nuevas a emb_token y a salida. Las filas nuevas empiezan en la media de las viejas."""
    V_viejo, C = modelo.emb_token.weight.shape
    emb = nn.Embedding(V_nuevo, C).to(modelo.emb_token.weight.device)
    sal = nn.Linear(C, V_nuevo).to(modelo.salida.weight.device)
    with torch.no_grad():
        emb.weight[:V_viejo] = modelo.emb_token.weight
        emb.weight[V_viejo:] = modelo.emb_token.weight.mean(dim=0)
        sal.weight[:V_viejo] = modelo.salida.weight
        sal.weight[V_viejo:] = modelo.salida.weight.mean(dim=0)
        sal.bias[:V_viejo] = modelo.salida.bias
        sal.bias[V_viejo:] = modelo.salida.bias.mean()
    modelo.emb_token, modelo.salida = emb, sal
    return modelo


def tokenizar_conversacion(tok_chat, mensajes):
    """ids de toda la conversación y objetivos con la loss solo en lo que escribe el asistente.

    objetivos[i] es el token que hay que predecir después de ids[i] (como siempre, desplazado 1),
    o IGNORAR si ese token es del usuario o es una etiqueta de rol que ponemos nosotros.
    """
    esp = tok_chat.especiales
    ids, cuenta = [], []          # cuenta[j] = ¿el token j lo "escribe" el asistente?
    for m in mensajes:
        rol = esp[USUARIO] if m["rol"] == "usuario" else esp[ASISTENTE]
        cuerpo = tok_chat.encode(m["texto"]) + [esp[FIN_TURNO]]
        ids += [rol] + cuerpo
        cuenta += [False] + [m["rol"] == "asistente"] * len(cuerpo)
    objetivos = [ids[j + 1] if cuenta[j + 1] else IGNORAR for j in range(len(ids) - 1)]
    return ids[:-1], objetivos


def ids_prompt(tok_chat, mensajes):
    """Conversación hasta ahora + la etiqueta <|asistente|>: el modelo continúa desde ahí."""
    esp = tok_chat.especiales
    ids = []
    for m in mensajes:
        rol = esp[USUARIO] if m["rol"] == "usuario" else esp[ASISTENTE]
        ids += [rol] + tok_chat.encode(m["texto"]) + [esp[FIN_TURNO]]
    return ids + [esp[ASISTENTE]]


@torch.no_grad()
def responder(modelo, tok_chat, mensajes, max_nuevos=None, temperatura=0.8, top_k=50, semilla=None,
              devolver_terminado=False):
    """Genera el siguiente turno del asistente (hasta <|fin_turno|>) con KV cache.

    devolver_terminado=True devuelve también si el modelo cerró su turno él solo.
    """
    fin = tok_chat.especiales[FIN_TURNO]
    ids = ids_prompt(tok_chat, mensajes)
    while len(ids) > modelo.T_max - 32 and len(mensajes) > 1:     # si no cabe, olvidar los turnos más viejos
        mensajes = mensajes[1:]
        ids = ids_prompt(tok_chat, mensajes)
    if max_nuevos is None:
        max_nuevos = modelo.T_max - len(ids)
    max_nuevos = min(max_nuevos, modelo.T_max - len(ids))

    dispositivo = next(modelo.parameters()).device
    gen = None
    if semilla is not None:
        gen = torch.Generator(device=dispositivo).manual_seed(semilla)
    estaba_entrenando = modelo.training
    modelo.eval()
    caches = [{} for _ in modelo.bloques]
    x = torch.tensor([ids], device=dispositivo)
    nuevos, terminado = [], False
    for _ in range(max_nuevos):
        logits, _ = modelo(x, caches=caches)
        logits = logits[0, -1].float() / temperatura
        if top_k is not None:                                    # solo los k más probables
            corte = torch.topk(logits, top_k).values[-1]
            logits[logits < corte] = float("-inf")
        siguiente = torch.multinomial(F.softmax(logits, dim=-1), 1, generator=gen).item()
        if siguiente == fin:
            terminado = True
            break
        nuevos.append(siguiente)
        x = torch.tensor([[siguiente]], device=dispositivo)
    modelo.train(estaba_entrenando)
    texto = tok_chat.decode(nuevos)
    return (texto, terminado) if devolver_terminado else texto
