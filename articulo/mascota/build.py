import os, sys
# pixelstudio.py viene de la skill pixel-art-studio: indica su carpeta con la variable PIXELSTUDIO
sys.path.insert(0, os.environ.get("PIXELSTUDIO", "pixel-art-studio/scripts"))
from pixelstudio import Sprite

OUT = "#0d0d14"                                   # contorno casi negro
FUR = ["#1b1b29", "#272739", "#3a3a55", "#55557a"]  # pelo negro, sombra -> brillo (azulado)
EYE, EYE2, PUP = "#f5d33a", "#c9a524", "#0d0d14"
PINK, WHITE, WHISK = "#f28bb0", "#ffffff", "#9a9ab8"
MUG, MUG2, COF, STEAM = "#e8e4dc", "#b9b2a6", "#6b3f22", "#c9c9d6"
GLS, BOOK, BOOK2 = "#c7d2fe", "#2563eb", "#1e40af"
TONG = "#e0607e"

def gato(s, blink=False, cola=0):
    # cola (detras)
    for i, (x, y) in enumerate([(22, 27), (24, 26), (25, 24), (26, 22), (26, 20), (25 + cola, 18), (24 + cola, 17)]):
        s.rect(x, y, x + 1, y + 1, FUR[1])
    # cuerpo sentado
    s.ellipse(9, 16, 22, 30, FUR[1])
    s.ellipse(10, 17, 18, 27, FUR[2], only=FUR[1])
    # patas delanteras
    s.rect(11, 26, 13, 30, FUR[2]); s.rect(17, 26, 19, 30, FUR[1])
    s.line(14, 26, 14, 30, FUR[0]); s.line(16, 26, 16, 30, FUR[0])
    # cabeza
    s.ellipse(7, 5, 24, 19, FUR[1])
    s.ellipse(8, 5, 20, 14, FUR[2], only=FUR[1])
    # orejas
    s.polygon([(8, 9), (8, 1), (14, 6)], FUR[1]); s.polygon([(23, 9), (23, 1), (17, 6)], FUR[1])
    s.polygon([(9, 7), (9, 3), (12, 6)], PINK); s.polygon([(22, 7), (22, 3), (19, 6)], PINK)
    s.px(9, 2, FUR[3])
    # ojos grandes
    if blink:
        s.line(10, 12, 13, 12, OUT); s.line(18, 12, 21, 12, OUT)
    else:
        s.rect(10, 10, 13, 13, EYE); s.rect(18, 10, 21, 13, EYE)
        s.rect(10, 13, 13, 13, EYE2); s.rect(18, 13, 21, 13, EYE2)
        s.line(12, 10, 12, 13, PUP); s.line(19, 10, 19, 13, PUP)
        s.px(11, 10, WHITE); s.px(20, 10, WHITE)
    # nariz y boca
    s.px(15, 14, PINK); s.px(16, 14, PINK)
    s.px(14, 15, FUR[0]); s.px(15, 16, FUR[0]); s.px(16, 16, FUR[0]); s.px(17, 15, FUR[0])

def lengua(s):
    s.rect(15, 16, 16, 17, TONG); s.px(15, 18, TONG)

def taza(s, f):
    s.rect(3, 23, 10, 30, MUG); s.rect(3, 29, 10, 30, MUG2); s.rect(3, 23, 10, 23, MUG2)
    s.rect(4, 23, 9, 23, COF)
    s.rect(0, 25, 1, 28, MUG); s.px(2, 25, MUG); s.px(2, 28, MUG)

def gafas(s):
    s.rect(9, 9, 14, 14, GLS, fill=False); s.rect(17, 9, 22, 14, GLS, fill=False)
    s.line(15, 10, 16, 10, GLS)

def libro(s):
    s.rect(4, 25, 11, 30, BOOK); s.rect(4, 29, 11, 30, BOOK2); s.line(7, 25, 7, 30, "#93c5fd")
    s.px(5, 27, WHITE); s.px(9, 27, WHITE)

def bufanda(s):
    s.rect(9, 18, 22, 19, "#dc2626"); s.rect(19, 19, 20, 23, "#dc2626"); s.px(19, 23, "#991b1b"); s.px(20, 21, "#991b1b")

VARIANTES = {
    "clasico": lambda s, f: None,
    "tontito": lambda s, f: lengua(s),
    "cafe": lambda s, f: taza(s, f),
    "listo": lambda s, f: (gafas(s), libro(s)),
}

for nombre, extra in VARIANTES.items():
    s = Sprite(32, 32)
    seq = [False] * 6 + [True]           # parpadea de vez en cuando
    for i, b in enumerate(seq):
        if i: s.add_frame(copy=False)
        s.use(frame=i + 1)
        gato(s, blink=b, cola=(i // 2) % 2)
        extra(s, i)
        s.outline(OUT, where="outside")
        # despues del contorno: bigotes y vapor finos
        s.line(3, 13, 6, 14, WHISK); s.line(3, 16, 6, 15, WHISK)
        s.line(25, 14, 28, 13, WHISK); s.line(25, 15, 28, 16, WHISK)
        if nombre == "cafe":
            for k, y in enumerate([20, 18, 16]):
                s.px(5 + (k + i) % 2, y, STEAM); s.px(8 - (k + i) % 2, y - 1, STEAM)
    s.set_duration(220)
    s.set_duration(140, [7])
    s.save_png(f"{nombre}.png", frame=1, scale=1)
    s.save_png(f"{nombre}_x10.png", frame=1, scale=10)
    s.save_gif(f"{nombre}.gif", scale=10)
    s.stats()
