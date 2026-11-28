from manim import *
import numpy as np
import math

FONDO = "#1c1c1c"
AZUL = "#3b82f6"
ORO = "#fbbf24"
ROJO = "#ef4444"
APAGADA = "#4b5563"
LADO = 0.1


def gelu(z):
    return z * 0.5 * (1 + math.erf(z / math.sqrt(2)))


def celda(v, lado=LADO, apagada=False):
    if apagada:
        return Rectangle(width=lado, height=0.45, stroke_width=0.3, stroke_color=FONDO,
                      fill_color=APAGADA, fill_opacity=0.10)
    col = AZUL if v > 0 else ROJO
    return Rectangle(width=lado, height=0.45, stroke_width=0.3, stroke_color=FONDO,
                  fill_color=col, fill_opacity=min(1.0, 0.3 + 0.45 * abs(v)))


def fila(vals, apagadas=None):
    ap = apagadas if apagadas is not None else [False] * len(vals)
    return VGroup(*[celda(v, apagada=a) for v, a in zip(vals, ap)]).arrange(RIGHT, buff=0)


class MLP(Scene):
    def construct(self):
        self.camera.background_color = FONDO
        rng = np.random.default_rng(5)

        def texto(t, y, color=WHITE, size=30):
            return Text(t, font_size=size, color=color).move_to(UP * y)

        # 1) el token: 256 numeros (32 celdas); las 1024 neuronas: 128 celdas (4 veces mas ancho)
        x = fila(rng.normal(size=32)).move_to(UP * 2.6)
        x_lab = Text("x (256)", font_size=24, color=GRAY_B).next_to(x, LEFT, buff=0.35)
        t1 = texto("El MLP: cada token pasa por su cuenta", 3.6)
        self.play(FadeIn(t1), FadeIn(x, lag_ratio=0.03), FadeIn(x_lab), run_time=1.8)
        self.wait(0.5)

        # 2) x W1 + b1 -> 1024 numeros
        t2 = texto("× W₁ + b₁  →  1024 números (4 veces más)", 3.6)
        z_vals = rng.normal(size=128) * 1.2
        z = fila(z_vals).move_to(UP * 0.5)
        flecha1 = Arrow(x.get_bottom(), z.get_top(), buff=0.12, color=WHITE, stroke_width=3)
        z_lab = Text("1024 neuronas (antes de GELU)", font_size=22, color=GRAY_B).next_to(z, DOWN, buff=0.25)
        self.play(FadeOut(t1), FadeIn(t2), GrowArrow(flecha1), FadeIn(z, lag_ratio=0.01), FadeIn(z_lab), run_time=2.5)
        self.wait(1)

        # 3) GELU: negativas se apagan
        t3 = texto("GELU: las neuronas con valor negativo se apagan", 3.6, color=ORO)
        h = fila([gelu(v) if v > 0 else 0 for v in z_vals], apagadas=[v <= 0 for v in z_vals]).move_to(z.get_center())
        h_lab = Text("neuronas encendidas (azul) y apagadas (gris)", font_size=22, color=GRAY_B).next_to(h, DOWN, buff=0.25)
        self.play(FadeOut(t2), FadeIn(t3), ReplacementTransform(z, h), ReplacementTransform(z_lab, h_lab), run_time=3)
        self.wait(1.5)

        # 4) x W2 + b2 -> vuelve a 256
        t4 = texto("× W₂ + b₂: cada neurona encendida aporta su vector, y se suman", 3.6)
        m = fila(rng.normal(size=32)).move_to(DOWN * 1.9)
        flecha2 = Arrow(h.get_bottom() + DOWN * 0.6, m.get_top(), buff=0.12, color=WHITE, stroke_width=3)
        m_lab = Text("m (256)", font_size=24, color=GRAY_B).next_to(m, LEFT, buff=0.35)
        self.play(FadeOut(t3), FadeIn(t4), FadeOut(h_lab), GrowArrow(flecha2), FadeIn(m, lag_ratio=0.03), FadeIn(m_lab), run_time=2.5)
        self.wait(1)

        # 5) atajo: se suma al token
        t5 = texto("Y se suma al token original: x₂ = x₁ + MLP(x₁)", 3.6)
        x_copia = x.copy()
        self.play(FadeOut(t4), FadeIn(t5), FadeOut(h), FadeOut(flecha1), FadeOut(flecha2), FadeOut(x_lab), FadeOut(m_lab), run_time=1.2)
        self.play(x_copia.animate.move_to([-3.2, -0.3, 0]), m.animate.move_to([3.2, -0.3, 0]), run_time=1.5)
        mas = Text("+", font_size=40).move_to([0, -0.3, 0])
        res = fila(rng.normal(size=32)).move_to(DOWN * 1.5)
        eq = Text("=", font_size=40).move_to([0, -0.9, 0])
        etq = Text("x₂: al siguiente bloque", font_size=26, color=ORO).next_to(res, DOWN, buff=0.35)
        self.play(FadeIn(mas), FadeIn(eq), FadeIn(res, lag_ratio=0.03), run_time=1.5)
        self.play(FadeIn(etq))
        self.wait(3)
