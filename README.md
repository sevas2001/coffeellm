# coffeellm

**Coffee**: un mini-LLM en español, entrenado desde cero en un portátil, que acaba siendo chatbot y agente. El artículo completo que lo explica paso a paso está en [`articulo/pdf/articulo.pdf`](articulo/pdf/articulo.pdf) (y su versión editable en [`articulo/articulo.ipynb`](articulo/articulo.ipynb)).

> El modelo se llama Coffee en memoria de un gatito negro. En algunas figuras aparece como «Cuentín», su primer nombre.

Construyendo un modelo de lenguaje pequeño **en español**, desde cero: del tokenizador al modelo entrenado, y después a un agente sencillo.

Cada paso queda documentado en un notebook, con explicaciones propias, gráficos y animaciones.

## Qué hay

- Un modelo tipo GPT (moderno: RoPE, RMSNorm, SwiGLU) de 6,9 M de parámetros
- Entrenado en una RTX 3060 Laptop (6 GB VRAM)
- Datos: [TinyStories en español](https://huggingface.co/datasets/igorshilov/tinystories_spanish)
- Después: chat (SFT) y uso de una calculadora como herramienta (agente)

## Notebooks

| # | Notebook | Concepto clave |
|---|---|---|
| 00 | `00_python_tensores` | Python, tensores, gradientes |
| 01 | `01_bigrama` | Predecir el siguiente token, softmax, entropía cruzada |
| 02 | `02_tokenizador_bpe` | Byte Pair Encoding en español |
| 03 | `03_atencion` | Self-attention, Q/K/V, máscara causal |
| 04 | `04_gpt` | Bloque Transformer completo |
| 05 | `05_entrenamiento` | AdamW, learning rate, curvas de loss |
| 06 | `06_modernizar` | RoPE, RMSNorm, SwiGLU, KV cache |
| 07 | `07_chat_sft` | Fine-tuning para conversar |
| 08 | `08_agente` | Llamadas a herramientas |
| 09 | `09_escalar` | Leyes de escalado, cómputo 6·N·D, Chinchilla |

## Estructura

```
notebooks/   un notebook por fase, explicado
src/         código limpio extraído de los notebooks
artefactos/  tokenizador entrenado
figuras/     gráficos y GIFs
articulo/    el artículo (notebook, PDF, figuras, animaciones y mascota)
```

Los datos (`data/`) y los pesos entrenados (`checkpoints/`) no están en el repositorio por tamaño: los notebooks los descargan y los generan.

## Referencias

- Sebastian Raschka, *Build a Large Language Model (From Scratch)* — [rasbt/LLMs-from-scratch](https://github.com/rasbt/LLMs-from-scratch)
- Andrej Karpathy — *Let's build GPT*, *Let's build the GPT Tokenizer*, *Let's reproduce GPT-2*, [nanochat](https://github.com/karpathy/nanochat)
- [MiniMind](https://github.com/jingyaogong/minimind) — referencia para SFT y agente
- Eldan & Li (2023), [TinyStories](https://arxiv.org/abs/2305.07759)
