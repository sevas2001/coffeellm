"""Tokenizador BPE a nivel de byte, construido en notebooks/02_tokenizador_bpe.ipynb.

Uso:
    from tokenizador import TokenizadorBPE
    tok = TokenizadorBPE.cargar("../artefactos/tokenizador_es_4096.json")
    ids = tok.encode("Érase una vez")
    texto = tok.decode(ids)
"""
import collections
import json
import re

# Parte el texto en trozos (palabras con su espacio delante, números, puntuación, espacios)
# para que los merges nunca crucen de una palabra a otra.
PATRON = r" ?[^\W\d_]+| ?\d+| ?[^\s\w]+|\s+(?!\S)|\s+"


def contar_pares(palabras):
    """palabras: {tupla_de_ids: frecuencia} -> Counter {(a, b): frecuencia}"""
    pares = collections.Counter()
    for ids, n in palabras.items():
        for par in zip(ids, ids[1:]):
            pares[par] += n
    return pares


def fusionar(ids, par, nuevo_id):
    """Sustituye cada aparición consecutiva de `par` en `ids` por `nuevo_id`."""
    salida = []
    i = 0
    while i < len(ids):
        if i < len(ids) - 1 and (ids[i], ids[i + 1]) == par:
            salida.append(nuevo_id)
            i += 2
        else:
            salida.append(ids[i])
            i += 1
    return salida


class TokenizadorBPE:
    def __init__(self, merges=None, especiales=None):
        self.merges = merges or {}          # (a, b) -> nuevo_id, en orden de aprendizaje
        self.especiales = especiales or {}  # "<|fin|>" -> id
        self.patron = re.compile(PATRON)
        self._construir_vocab()
        self._cache = {}

    def _construir_vocab(self):
        self.vocab = {i: bytes([i]) for i in range(256)}
        for (a, b), idx in self.merges.items():
            self.vocab[idx] = self.vocab[a] + self.vocab[b]
        for s, idx in self.especiales.items():
            self.vocab[idx] = s.encode("utf-8")

    @property
    def tamano_vocab(self):
        return len(self.vocab)

    def entrenar(self, textos, tamano_vocab, progreso=None):
        frecuencias = collections.Counter()
        for t in textos:
            frecuencias.update(self.patron.findall(t))
        palabras = {tuple(p.encode("utf-8")): n for p, n in frecuencias.items()}

        self.merges = {}
        pasos = range(tamano_vocab - 256)
        for k in (progreso(pasos) if progreso else pasos):
            pares = contar_pares(palabras)
            if not pares:
                break
            par = max(pares, key=pares.get)
            nuevo_id = 256 + k
            self.merges[par] = nuevo_id
            palabras = {(tuple(fusionar(ids, par, nuevo_id)) if len(ids) > 1 else ids): n
                        for ids, n in palabras.items()}
        self._construir_vocab()
        self._cache = {}

    def _encode_trozo(self, trozo):
        if trozo in self._cache:
            return self._cache[trozo]
        ids = list(trozo.encode("utf-8"))
        while len(ids) >= 2:
            # el par aprendido antes (id más bajo) se fusiona primero, igual que en el entrenamiento
            par = min(zip(ids, ids[1:]), key=lambda p: self.merges.get(p, float("inf")))
            if par not in self.merges:
                break
            ids = fusionar(ids, par, self.merges[par])
        self._cache[trozo] = ids
        return ids

    def encode(self, texto):
        ids = []
        for trozo in self.patron.findall(texto):
            ids.extend(self._encode_trozo(trozo))
        return ids

    def decode(self, ids):
        return b"".join(self.vocab[i] for i in ids).decode("utf-8", errors="replace")

    def guardar(self, ruta):
        datos = {
            "patron": PATRON,
            "merges": [[a, b, idx] for (a, b), idx in self.merges.items()],
            "especiales": self.especiales,
        }
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f)

    @classmethod
    def cargar(cls, ruta):
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        merges = {(a, b): idx for a, b, idx in datos["merges"]}
        return cls(merges, datos.get("especiales", {}))
