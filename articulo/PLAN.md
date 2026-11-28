# Artículo: plan (borrador para decidir juntos)

## Idea central (una frase)

Un físico construye un LLM en español desde cero, en un portátil: del primer "bigrama" que balbucea a un agente que usa una calculadora, y mide hasta dónde llega su GPU.

## Público

Gente técnica pero no especialista en IA (ingenieros, físicos, curiosos), en LinkedIn. Se debe entender sin código; el código va en el repositorio.

## Estructura propuesta (10 secciones, una por fase, ~1 figura o GIF por sección)

| # | Sección | Mensaje en una línea | Figura candidata |
|---|---|---|---|
| 0 | Gancho | "Le pregunté cuánto es 25 más 17 y me contó un cuento" | `08_agente.gif` |
| 1 | Predecir la siguiente palabra | todo un LLM es esto, repetido | `01_texto_aprendiendo.gif` |
| 2 | Partir el texto: tokens | BPE fusiona las parejas más frecuentes | `02_bpe_fusionando.gif` |
| 3 | Atención | cada palabra pregunta y las demás responden | `03_atencion_aprendiendo.gif` |
| 4 | El Transformer | bloques apilados con atajos (residuales) | `04_carrera_ablaciones.gif` |
| 5 | Entrenar | la bola rodando cuesta abajo, con un buen programa de lr | `05_cuento_aprendiendo.gif` |
| 6 | Modernizar | RoPE como un reloj; piezas de Llama | `06_rope_reloj.gif` |
| 7 | Conversar | el SFT enseña a responder, no a hablar como el usuario | `07_conversacion.gif` |
| 8 | Herramientas | el modelo propone, el código ejecuta | `08_cabeza_vs_calculadora.png` |
| 9 | Escalar | 6ND, ley de potencias, los tres muros | `09_frontera.gif`, `09_hasta_donde.png` |
| — | Cierre | qué aprendí como físico + enlace al repositorio | — |

## Decisiones pendientes

1. Formato: artículo largo de LinkedIn, post + carrusel PDF, o ambos.
2. Tono: diario personal en primera persona o divulgativo.
3. Título.
4. ¿Repositorio público en GitHub para enlazarlo?
