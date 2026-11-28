"""GPT pequeño, construido en notebooks/04_gpt.ipynb y ampliado en las fases 5 y 6.

- Fase 4: arquitectura tipo GPT-2 (Pre-LN, LayerNorm, embeddings de posición, MLP con GELU).
- Fase 5: atención rápida (AtencionCausal: qkv fusionado + scaled_dot_product_attention).
- Fase 6: piezas de los modelos actuales (tipo Llama), activables por separado:
    norma="rms"    RMSNorm en vez de LayerNorm
    pos="rope"     RoPE (rotaciones) en vez de embeddings de posición
    mlp="swiglu"   MLP con puerta SwiGLU en vez de GELU
  y KV cache para generar: modelo.generar(ids, n, kv_cache=True)

Uso:
    from gpt import GPT
    modelo = GPT(V=4096, C=256, T_max=256, n_cabezas=8, n_capas=6)                      # GPT-2 (fase 5)
    modelo = GPT(V=4096, C=256, T_max=256, n_cabezas=8, n_capas=6, **MODERNO)           # tipo Llama (fase 6)
    modelo = GPT(V=4096, C=128, T_max=64, n_cabezas=4, n_capas=4, rapida=False)         # cabezas una a una (fase 4)
    logits, loss = modelo(ids, objetivos)
    texto_ids = modelo.generar(ids_inicio, n_nuevos=100, kv_cache=True)
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

MODERNO = dict(norma="rms", pos="rope", mlp="swiglu")


# ---------------------------------------------------------------- fase 4: cabezas sueltas
class Cabeza(nn.Module):
    """Una cabeza de self-attention causal: softmax(q·kᵀ/√d) · v."""

    def __init__(self, C, d, T_max):
        super().__init__()
        self.query = nn.Linear(C, d, bias=False)
        self.key = nn.Linear(C, d, bias=False)
        self.value = nn.Linear(C, d, bias=False)
        self.register_buffer("tril", torch.tril(torch.ones(T_max, T_max)))
        self.ultimos_pesos = None

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.query(x), self.key(x), self.value(x)
        punt = q @ k.transpose(-2, -1) / k.shape[-1] ** 0.5
        punt = punt.masked_fill(self.tril[:T, :T] == 0, float("-inf"))
        pesos = F.softmax(punt, dim=-1)
        self.ultimos_pesos = pesos.detach()
        return pesos @ v


class MultiCabeza(nn.Module):
    """Varias cabezas en paralelo, concatenadas y mezcladas con W_o (proy)."""

    def __init__(self, n_cabezas, C, T_max):
        super().__init__()
        d = C // n_cabezas
        self.cabezas = nn.ModuleList([Cabeza(C, d, T_max) for _ in range(n_cabezas)])
        self.proy = nn.Linear(C, C)

    def forward(self, x, cache=None):
        assert cache is None, "la versión lenta no tiene KV cache"
        return self.proy(torch.cat([h(x) for h in self.cabezas], dim=-1))


# ---------------------------------------------------------------- fase 6: RoPE
def tabla_rope(d, T_max, base=10000.0):
    """cos y sin de los ángulos m·θ_i, para m = 0..T_max-1 e i = 0..d/2-1.  Forma (T_max, d/2)."""
    theta = base ** (-torch.arange(0, d, 2).float() / d)        # d/2 frecuencias, de 1 a ~1/base
    angulos = torch.outer(torch.arange(T_max).float(), theta)   # (T_max, d/2)
    return angulos.cos(), angulos.sin()


def aplicar_rope(x, cos, sin):
    """Gira cada pareja (x_i, x_{i+d/2}) de x un ángulo m·θ_i.  x: (..., T, d); cos, sin: (T, d/2).

    Las parejas son (componente i, componente i + d/2): primera mitad con segunda mitad.
    Da igual qué componentes se emparejen (el modelo aprende con las que le toquen);
    así es más rápido que emparejar vecinas (0,1), (2,3)...
    """
    d2 = x.shape[-1] // 2
    x1, x2 = x[..., :d2], x[..., d2:]                           # las dos componentes de cada pareja
    return torch.cat([x1 * cos - x2 * sin,                      # matriz de rotación 2D
                      x1 * sin + x2 * cos], dim=-1).type_as(x)


# ---------------------------------------------------------------- fase 5: atención rápida
class AtencionCausal(nn.Module):
    """Las mismas cabezas que MultiCabeza, pero de golpe (fase 5).

    W_q, W_k, W_v de todas las cabezas van juntas en una sola matriz `qkv` de (C, 3C),
    y F.scaled_dot_product_attention hace softmax(q·kᵀ/√d)·v con la máscara causal
    usando un kernel optimizado (sin guardar la matriz T×T entera).

    Fase 6: rope=True gira q y k según su posición; `cache` (un dict) guarda k y v
    de los tokens ya vistos para no recalcularlos al generar.
    """

    def __init__(self, C, n_cabezas, rope=False, T_max=None):
        super().__init__()
        self.n_cabezas = n_cabezas
        self.qkv = nn.Linear(C, 3 * C, bias=False)
        self.proy = nn.Linear(C, C)
        self.rope = rope
        if rope:
            cos, sin = tabla_rope(C // n_cabezas, T_max)
            self.register_buffer("cos", cos, persistent=False)  # no se guarda en el checkpoint
            self.register_buffer("sin", sin, persistent=False)

    def forward(self, x, cache=None):
        B, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=-1)
        # (B, T, C) -> (B, n_cabezas, T, d): cada cabeza en su propio "canal"
        q, k, v = [t.view(B, T, self.n_cabezas, C // self.n_cabezas).transpose(1, 2) for t in (q, k, v)]

        pos0 = 0 if cache is None or "k" not in cache else cache["k"].shape[2]   # tokens ya vistos
        if self.rope:
            cos, sin = self.cos[pos0:pos0 + T], self.sin[pos0:pos0 + T]
            q, k = aplicar_rope(q, cos, sin), aplicar_rope(k, cos, sin)
        if cache is not None:
            if "k" in cache:                                     # pegar a lo guardado
                k = torch.cat([cache["k"], k], dim=2)
                v = torch.cat([cache["v"], v], dim=2)
            cache["k"], cache["v"] = k, v

        # Sin cache (o primer trozo): máscara causal normal. Con cache y 1 token nuevo:
        # el token nuevo puede mirar a todos los anteriores, no hace falta máscara.
        y = F.scaled_dot_product_attention(q, k, v, is_causal=(pos0 == 0 and T > 1))
        y = y.transpose(1, 2).reshape(B, T, C)      # concatenar las cabezas
        return self.proy(y)


# ---------------------------------------------------------------- MLP
class MLP(nn.Module):
    """Red de cada token: C -> 4C -> GELU -> C."""

    def __init__(self, C):
        super().__init__()
        self.sube = nn.Linear(C, 4 * C)
        self.baja = nn.Linear(4 * C, C)

    def forward(self, x):
        return self.baja(F.gelu(self.sube(x)))


def oculta_swiglu(C, multiplo=32):
    """Tamaño oculto de SwiGLU con los mismos parámetros que el MLP de 4C: 3·C·h = 2·C·4C -> h = 8C/3."""
    h = int(8 * C / 3)
    return multiplo * ((h + multiplo - 1) // multiplo)


class SwiGLU(nn.Module):
    """MLP con puerta (fase 6): baja( SiLU(puerta(x)) * sube(x) ).  Tres matrices, sin bias."""

    def __init__(self, C):
        super().__init__()
        h = oculta_swiglu(C)
        self.puerta = nn.Linear(C, h, bias=False)
        self.sube = nn.Linear(C, h, bias=False)
        self.baja = nn.Linear(h, C, bias=False)

    def forward(self, x):
        return self.baja(F.silu(self.puerta(x)) * self.sube(x))


# ---------------------------------------------------------------- fase 6: RMSNorm
class RMSNorm(nn.Module):
    """Como LayerNorm pero sin restar la media ni bias: x / rms(x) · g."""

    def __init__(self, C, eps=1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(C))

    def forward(self, x):
        # Equivale a  x / sqrt(mean(x²) + eps) * weight  (ver el notebook 06),
        # pero con un kernel fusionado de PyTorch, bastante más rápido.
        return F.rms_norm(x, (x.shape[-1],), self.weight, self.eps)


def crear_norma(tipo, C):
    return RMSNorm(C) if tipo == "rms" else nn.LayerNorm(C)


# ---------------------------------------------------------------- bloque y modelo
class Bloque(nn.Module):
    """Bloque Transformer Pre-LN: x + Atención(Norma(x)), luego x + MLP(Norma(x))."""

    def __init__(self, C, n_cabezas, T_max, rapida=True, norma="ln", pos="abs", mlp="gelu"):
        super().__init__()
        assert rapida or pos == "abs", "RoPE solo está en la atención rápida"
        self.ln1 = crear_norma(norma, C)
        self.atencion = (AtencionCausal(C, n_cabezas, rope=(pos == "rope"), T_max=T_max) if rapida
                         else MultiCabeza(n_cabezas, C, T_max))
        self.ln2 = crear_norma(norma, C)
        self.mlp = SwiGLU(C) if mlp == "swiglu" else MLP(C)

    def forward(self, x, cache=None):
        x = x + self.atencion(self.ln1(x), cache)
        x = x + self.mlp(self.ln2(x))
        return x


class GPT(nn.Module):
    def __init__(self, V, C, T_max, n_cabezas, n_capas, rapida=True, norma="ln", pos="abs", mlp="gelu"):
        super().__init__()
        self.T_max = T_max
        self.pos = pos
        self.emb_token = nn.Embedding(V, C)
        if pos == "abs":
            self.emb_pos = nn.Embedding(T_max, C)       # con RoPE la posición va dentro de la atención
        self.bloques = nn.Sequential(*[Bloque(C, n_cabezas, T_max, rapida, norma, pos, mlp) for _ in range(n_capas)])
        self.ln_final = crear_norma(norma, C)
        self.salida = nn.Linear(C, V)

    def forward(self, ids, objetivos=None, caches=None):
        B, T = ids.shape
        pos0 = 0 if caches is None or "k" not in caches[0] else caches[0]["k"].shape[2]
        x = self.emb_token(ids)
        if self.pos == "abs":
            x = x + self.emb_pos(torch.arange(pos0, pos0 + T, device=ids.device))
        for i, bloque in enumerate(self.bloques):
            x = bloque(x, None if caches is None else caches[i])
        logits = self.salida(self.ln_final(x))
        loss = None
        if objetivos is not None:
            loss = F.cross_entropy(logits.view(B * T, -1), objetivos.view(B * T))
        return logits, loss

    @torch.no_grad()
    def generar(self, ids, n_nuevos, temperatura=1.0, kv_cache=False):
        if not kv_cache:
            # Sin cache: en cada paso se vuelve a pasar TODO el texto por el modelo
            for _ in range(n_nuevos):
                logits, _ = self(ids[:, -self.T_max:])
                probs = F.softmax(logits[:, -1, :] / temperatura, dim=-1)
                ids = torch.cat([ids, torch.multinomial(probs, num_samples=1)], dim=1)
            return ids

        # Con cache: el prompt entero una vez, y después solo el token nuevo
        assert ids.shape[1] + n_nuevos <= self.T_max, "con KV cache el texto total debe caber en T_max"
        caches = [{} for _ in self.bloques]
        logits, _ = self(ids, caches=caches)
        for _ in range(n_nuevos):
            probs = F.softmax(logits[:, -1, :] / temperatura, dim=-1)
            nuevo = torch.multinomial(probs, num_samples=1)
            ids = torch.cat([ids, nuevo], dim=1)
            logits, _ = self(nuevo, caches=caches)
        return ids
