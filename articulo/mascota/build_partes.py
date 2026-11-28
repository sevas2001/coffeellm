"""Un Coffee distinto para cada parte del artículo (44x32 píxeles, gato negro + objeto)."""
import os, sys
# pixelstudio.py viene de la skill pixel-art-studio: indica su carpeta con la variable PIXELSTUDIO
sys.path.insert(0, os.environ.get("PIXELSTUDIO", "pixel-art-studio/scripts"))
from pixelstudio import Sprite

OUT = "#0d0d14"
FUR = ["#1b1b29", "#272739", "#3a3a55", "#55557a"]
EYE, EYE2, PUP = "#f5d33a", "#c9a524", "#0d0d14"
PINK, WHITE, WHISK = "#f28bb0", "#ffffff", "#9a9ab8"
BLUE, BLUE2, ORANGE, ORANGE2 = "#3b82f6", "#1d4ed8", "#fb923c", "#c2410c"
YEL, YEL2, GREY, GREY2, GREEN = "#fbbf24", "#b45309", "#9ca3af", "#4b5563", "#34d399"
BROWN, RED = "#92400e", "#dc2626"
W, H, OX = 44, 32, 12

def gato(s, blink=False, cola=0, ox=OX, gafas_sol=False, cinta=False, pata=None, mirar=0):
    X = lambda x: x + ox
    for x, y in [(22, 27), (24, 26), (25, 24), (26, 22), (26, 20), (25 + cola, 18), (24 + cola, 17)]:
        s.rect(X(x), y, X(x) + 1, y + 1, FUR[1])
    s.ellipse(X(9), 16, X(22), 30, FUR[1])
    s.ellipse(X(10), 17, X(18), 27, FUR[2], only=FUR[1])
    if pata is None:
        s.rect(X(11), 26, X(13), 30, FUR[2])
    else:   # pata levantada saludando
        s.rect(X(6), 20, X(10), 23, FUR[2])
        s.rect(X(2), 17 - pata, X(6), 21 - pata, FUR[2]); s.rect(X(2), 17 - pata, X(6), 17 - pata, FUR[3])
        s.px(X(3), 19 - pata, PINK); s.px(X(5), 19 - pata, PINK); s.px(X(4), 20 - pata, PINK)
    s.rect(X(17), 26, X(19), 30, FUR[1])
    s.line(X(14), 26, X(14), 30, FUR[0]); s.line(X(16), 26, X(16), 30, FUR[0])
    s.ellipse(X(7), 5, X(24), 19, FUR[1])
    s.ellipse(X(8), 5, X(20), 14, FUR[2], only=FUR[1])
    s.polygon([(X(8), 9), (X(8), 1), (X(14), 6)], FUR[1]); s.polygon([(X(23), 9), (X(23), 1), (X(17), 6)], FUR[1])
    s.polygon([(X(9), 7), (X(9), 3), (X(12), 6)], PINK); s.polygon([(X(22), 7), (X(22), 3), (X(19), 6)], PINK)
    if gafas_sol:
        s.rect(X(9), 10, X(14), 13, OUT); s.rect(X(17), 10, X(22), 13, OUT); s.line(X(15), 10, X(16), 10, OUT)
        s.px(X(10), 10, WHITE); s.px(X(18), 10, WHITE)
    elif blink:
        s.line(X(10), 12, X(13), 12, OUT); s.line(X(18), 12, X(21), 12, OUT)
    else:
        s.rect(X(10), 10, X(13), 13, EYE); s.rect(X(18), 10, X(21), 13, EYE)
        s.rect(X(10), 13, X(13), 13, EYE2); s.rect(X(18), 13, X(21), 13, EYE2)
        s.line(X(12 + mirar), 10, X(12 + mirar), 13, PUP); s.line(X(19 + mirar), 10, X(19 + mirar), 13, PUP)
        s.px(X(11) if mirar >= 0 else X(13), 10, WHITE); s.px(X(20) if mirar >= 0 else X(21), 10, WHITE)
    if cinta:
        s.rect(X(8), 6, X(23), 7, RED); s.px(X(24), 7, RED); s.px(X(25), 8, RED)
    s.px(X(15), 14, PINK); s.px(X(16), 14, PINK)
    s.px(X(14), 15, FUR[0]); s.px(X(15), 16, FUR[0]); s.px(X(16), 16, FUR[0]); s.px(X(17), 15, FUR[0])

def bigotes(s, ox=OX):
    X = lambda x: x + ox
    s.line(X(3), 13, X(6), 14, WHISK); s.line(X(3), 16, X(6), 15, WHISK)
    s.line(X(25), 14, X(28), 13, WHISK); s.line(X(25), 15, X(28), 16, WHISK)

LET = {"A": [".X.", "X.X", "XXX", "X.X", "X.X"], "B": ["XX.", "X.X", "XX.", "X.X", "XX."],
       "Z": ["XXX", "..X", ".X.", "X..", "XXX"], "+": ["...", ".X.", "XXX", ".X.", "..."]}
def letra(s, ch, x, y, c):
    for j, fila in enumerate(LET[ch]):
        for i, v in enumerate(fila):
            if v == "X": s.px(x + i, y + j, c)

def bloque(s, x, y, c, c2, ch):
    s.rect(x, y, x + 6, y + 6, c); s.rect(x, y + 6, x + 6, y + 6, c2); s.rect(x + 6, y, x + 6, y + 6, c2)
    letra(s, ch, x + 2, y + 1, WHITE)

# ---- objetos de cada parte (f = fotograma)
def p1(s, f):   # tokens: bloques con letras
    bloque(s, 1, 24, BLUE, BLUE2, "A"); bloque(s, 4 - (f % 2 == 1), 17, YEL, YEL2, "B")
def p2(s, f):   # BPE: dos bloques que se fusionan
    gap = [4, 3, 2, 1, 0, 0][f % 6]
    bloque(s, 0, 24, BLUE, BLUE2, "A")
    bloque(s, 7 + gap, 24, ORANGE if gap else BLUE, ORANGE2 if gap else BLUE2, "B")
    if gap: letra(s, "+", 0 + 3, 17, YEL)
def p3(s, f):   # aprender: bola cuesta abajo
    s.polygon([(0, 14), (0, 30), (15, 30)], GREEN); s.line(0, 14, 15, 30, "#059669")
    t = f % 6; bx = 2 + 2 * t; by = 14 + int(bx * 16 / 15) - 3
    s.circle(bx, by, 2, RED, fill=True); s.px(bx - 1, by - 1, "#fca5a5")
def p4(s, f):   # atencion: lupa
    dy = f % 2
    s.circle(7, 13 + dy, 4, GREY, fill=True); s.circle(7, 13 + dy, 3, "#bfdbfe", fill=True)
    s.px(6, 11 + dy, WHITE); s.line(10, 17 + dy, 14, 21 + dy, BROWN); s.line(11, 17 + dy, 14, 20 + dy, BROWN)
def p5(s, f):   # transformer: torre de bloques
    for k, (c, c2) in enumerate([(BLUE, BLUE2), (ORANGE, ORANGE2), (BLUE, BLUE2), (ORANGE, ORANGE2)]):
        y = 26 - 5 * k
        if k < 3 + (f % 2): s.rect(1, y, 12, y + 4, c); s.rect(1, y + 4, 12, y + 4, c2)
def p6(s, f):   # entrenar: pesa
    up = (f % 2) * 2
    s.line(1, 27 - up, 14, 27 - up, GREY)
    s.rect(0, 24 - up, 2, 30 - up, GREY2); s.rect(12, 24 - up, 14, 30 - up, GREY2)
def p7(s, f):   # modernizar: gafas de sol + brillo
    c = YEL if f % 2 == 0 else WHITE
    s.px(5, 8, c); s.line(5, 6, 5, 10, c); s.line(3, 8, 7, 8, c)
    s.px(9, 20, YEL); s.px(2, 16, WHITE)
def p8(s, f):   # conversar: bocadillo escribiendo
    s.rect(0, 1, 14, 9, WHITE); s.px(0, 1, None); s.px(14, 1, None); s.px(0, 9, None); s.px(14, 9, None)
    s.polygon([(9, 9), (12, 12), (12, 9)], WHITE)
    for k in range(min(3, f % 4 + 1)):
        s.rect(2 + 4 * k, 4, 3 + 4 * k, 5, GREY2)
def p9(s, f):   # herramientas: calculadora
    s.rect(1, 15, 12, 30, GREY2); s.rect(3, 17, 10, 20, GREEN if f % 2 else "#a7f3d0")
    for j in range(3):
        for i in range(3):
            s.rect(3 + 3 * i, 22 + 3 * j, 4 + 3 * i, 23 + 3 * j, ORANGE if (i == 2) else GREY)
def p10(s, f):  # portatil
    s.rect(0, 29, 16, 30, GREY); s.rect(2, 18, 14, 28, GREY2); s.rect(3, 19, 13, 27, "#111827")
    h = [2, 4, 3, 6, 5, 7]
    for k in range(5):
        hh = h[(k + f) % 6]; s.line(4 + 2 * k, 27 - hh, 4 + 2 * k, 26, GREEN)

PARTES = {"parte01": (p1, {}), "parte02": (p2, {}), "parte03": (p3, {}), "parte04": (p4, {"mirar": -1}),
          "parte05": (p5, {}), "parte06": (p6, {"cinta": True}), "parte07": (p7, {"gafas_sol": True}),
          "parte08": (p8, {}), "parte09": (p9, {"mirar": -1}), "parte10": (p10, {})}

def guardar(s, nombre):
    s.set_duration(220)
    s.save_png(f"{nombre}.png", frame=1, scale=1)
    s.save_gif(f"{nombre}.gif", scale=6)

for nombre, (prop, kw) in PARTES.items():
    s = Sprite(W, H)
    for i in range(7):
        if i: s.add_frame(copy=False)
        s.use(frame=i + 1)
        kw2 = dict(kw)
        if nombre == 'parte08': kw2['pata'] = (i % 2)
        gato(s, blink=(i == 6), cola=(i // 2) % 2, **kw2)
        prop(s, i)
        s.outline(OUT, where="outside")
        bigotes(s)
    s.set_duration(220); s.set_duration(140, [7])
    guardar(s, nombre)

# ---- Lo que aprendi: Coffee durmiendo
def dormido(s, f):
    b = f % 2
    s.ellipse(10, 18 - b, 38, 30, FUR[1]); s.ellipse(14, 19 - b, 34, 25, FUR[2], only=FUR[1])
    s.rect(14, 29, 36, 30, FUR[1]); s.line(16, 28, 34, 28, FUR[2])
    s.ellipse(4, 14, 19, 28, FUR[1]); s.ellipse(5, 15, 15, 22, FUR[2], only=FUR[1])
    s.polygon([(5, 18), (5, 9), (11, 15)], FUR[1]); s.polygon([(17, 17), (19, 9), (13, 14)], FUR[1])
    s.polygon([(6, 16), (6, 12), (9, 15)], PINK); s.polygon([(17, 15), (18, 12), (15, 14)], PINK)
    s.line(7, 21, 9, 22, "#9a9ab8"); s.line(12, 22, 14, 21, "#9a9ab8")
    s.px(10, 24, PINK); s.px(11, 24, PINK)
s = Sprite(W, H)
for i in range(6):
    if i: s.add_frame(copy=False)
    s.use(frame=i + 1)
    dormido(s, i)
    s.outline(OUT, where="outside")
    for k in range(min(3, i % 4 + 1)):
        letra(s, "Z", 26 + 5 * k, 11 - 5 * k, ["#818cf8", "#6366f1", "#4f46e5"][k])
s.set_duration(380)
guardar(s, "aprendi")

# hoja de contacto para revisar
from PIL import Image
nombres = list(PARTES) + ["aprendi"]
ims = [Image.open(f"{n}.png").convert("RGBA").resize((W * 6, H * 6), Image.NEAREST) for n in nombres]
cols = 4; rows = (len(ims) + cols - 1) // cols
hoja = Image.new("RGBA", (cols * (W * 6 + 20), rows * (H * 6 + 20)), "#f4efe6")
for k, im in enumerate(ims):
    hoja.alpha_composite(im, ((k % cols) * (W * 6 + 20) + 10, (k // cols) * (H * 6 + 20) + 10))
hoja.save("hoja_partes.png")
