from manim import *
import numpy as np

FONDO = "#1c1c1c"
AZUL = "#3b82f6"
ORO = "#fbbf24"
ROJO = "#ef4444"
CABEZAS = ["#3b82f6", "#fb923c", "#34d399", "#ef4444", "#a78bfa", "#a16207", "#f472b6", "#9ca3af"]
LADO = 0.2


def celda(v, lado=LADO, color=None):
    col = color if color is not None else (AZUL if v > 0 else ROJO)
    return Square(side_length=lado, stroke_width=0.4, stroke_color=FONDO,
                  fill_color=col, fill_opacity=min(1.0, 0.3 + 0.5 * abs(v)))


def fila(vals, lado=LADO, color=None):
    return VGroup(*[celda(v, lado, color) for v in vals]).arrange(RIGHT, buff=0)


class TokenAtencion(Scene):
    def construct(self):
        self.camera.background_color = FONDO
        rng = np.random.default_rng(11)

        def texto(t, y, color=WHITE, size=30):
            return Text(t, font_size=size, color=color).move_to(UP * y)

        # --- 1) el token: un vector de 256 numeros (dibujado con 32 celdas)
        titulo = texto("Un token es un vector de 256 números", 3.7)
        x = fila(rng.normal(size=32)).move_to(UP * 2.7)
        x_lab = Text("token (256)", font_size=22, color=GRAY_B).next_to(x, LEFT, buff=0.3)
        self.play(FadeIn(titulo), FadeIn(x, lag_ratio=0.03), FadeIn(x_lab), run_time=2)
        self.wait(0.5)

        # --- 2) lo multiplica cada una de las 8 cabezas
        titulo2 = texto("Cada cabeza lo multiplica por sus tiras de W_Q, W_K y W_V", 3.7)
        cajas, flechas, salidas = [], [], []
        for h in range(8):
            cx = (h - 3.5) * 1.65
            caja = VGroup(RoundedRectangle(corner_radius=0.1, width=1.45, height=0.7, color=CABEZAS[h], stroke_width=3),
                          Text(f"cabeza {h+1}", font_size=19, color=CABEZAS[h])).move_to([cx, 1.1, 0])
            fl = Arrow(x.get_bottom(), caja.get_top(), buff=0.1, color=CABEZAS[h], stroke_width=3, max_tip_length_to_length_ratio=0.12)
            cajas.append(caja); flechas.append(fl)
        self.play(FadeOut(titulo), FadeIn(titulo2),
                  *[Create(c) for c in cajas], *[GrowArrow(f) for f in flechas], run_time=2)
        for h in range(8):
            cx = (h - 3.5) * 1.65
            sal = fila(rng.normal(size=4), color=CABEZAS[h]).move_to([cx, -0.1, 0])
            salidas.append(sal)
        etq32 = [Text("32", font_size=18, color=CABEZAS[h]).next_to(salidas[h], DOWN, buff=0.08) for h in range(8)]
        self.play(*[FadeIn(s) for s in salidas], *[FadeIn(e) for e in etq32], run_time=1.5)
        nota = texto("cada una devuelve 32 números (su atención ya calculada)", -1.15, color=GRAY_B, size=24)
        self.play(FadeIn(nota))
        self.wait(1.5)

        # --- 3) se pegan las 8 salidas
        titulo3 = texto("Se pegan las 8 salidas: 8 × 32 = 256 números otra vez", 3.7)
        self.play(FadeOut(titulo2), FadeIn(titulo3), FadeOut(nota),
                  *[FadeOut(c) for c in cajas], *[FadeOut(f) for f in flechas], *[FadeOut(e) for e in etq32], run_time=1.2)
        ancho = 4 * LADO
        total = 8 * ancho
        self.play(*[salidas[h].animate.move_to([-total / 2 + ancho * (h + 0.5), 1.45, 0]) for h in range(8)], run_time=2)
        concat_lab = Text("8 × 32 = 256", font_size=22, color=GRAY_B).next_to(VGroup(*salidas), LEFT, buff=0.3)
        self.play(FadeIn(concat_lab))
        self.wait(1)

        # --- 4) la matriz de salida W_O
        titulo4 = texto("Una última matriz, W_O (256 × 256), mezcla lo que encontró cada cabeza", 3.7, color=ORO)
        wo_vals = rng.normal(size=(12, 12))
        W = VGroup(*[celda(wo_vals[r, c], 0.24) for r in range(12) for c in range(12)]).arrange_in_grid(12, 12, buff=0).move_to(DOWN * 0.6)
        marco = SurroundingRectangle(W, color=ORO, buff=0.06, stroke_width=4)
        wo_lab = Text("W_O", font_size=30, color=ORO).next_to(marco, RIGHT, buff=0.3)
        self.play(FadeOut(titulo3), FadeIn(titulo4), FadeIn(W, lag_ratio=0.004), Create(marco), FadeIn(wo_lab), run_time=2)
        grupo_concat = VGroup(*salidas)
        flecha_in = Arrow(grupo_concat.get_bottom() + DOWN * 0.05, marco.get_top(), buff=0.05, color=WHITE, stroke_width=3)
        self.play(GrowArrow(flecha_in))
        salida = fila(rng.normal(size=32)).move_to(DOWN * 2.8)
        flecha_out = Arrow(marco.get_bottom(), salida.get_top(), buff=0.05, color=WHITE, stroke_width=3)
        salida_lab = Text("mezcla de las 8 cabezas (256)", font_size=22, color=GRAY_B).next_to(salida, LEFT, buff=0.3)
        self.play(GrowArrow(flecha_out), FadeIn(salida, lag_ratio=0.03), FadeIn(salida_lab), run_time=1.8)
        self.wait(1.2)

        # --- 5) se suma al token original
        titulo5 = texto("Y ese resultado se suma al token original: token enriquecido", 3.7)
        x_copia = x.copy()
        self.play(FadeOut(titulo4), FadeIn(titulo5),
                  FadeOut(W), FadeOut(marco), FadeOut(wo_lab), FadeOut(flecha_in), FadeOut(flecha_out),
                  FadeOut(grupo_concat), FadeOut(concat_lab), FadeOut(salida_lab), run_time=1.2)
        self.play(salida.animate.scale(0.8).move_to([-3.1, -0.4, 0]), x_copia.animate.scale(0.8).move_to([3.1, -0.4, 0]), run_time=1.5)
        mas = Text("+", font_size=40).move_to([0, -0.4, 0])
        self.play(FadeIn(mas))
        final = fila(rng.normal(size=32)).move_to(DOWN * 1.9)
        eq = Text("=", font_size=40).move_to([0, -1.15, 0])
        etq = Text("el token ahora lleva información de los anteriores", font_size=26, color=ORO).next_to(final, DOWN, buff=0.35)
        self.play(FadeIn(eq), FadeIn(final, lag_ratio=0.03), run_time=1.5)
        self.play(FadeIn(etq))
        self.wait(3)
