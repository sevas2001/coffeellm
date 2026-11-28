from manim import *
import numpy as np

# Estilo 3Blue1Brown (paleta publicada en el skill de subinium): fondo gris oscuro,
# azul = positivo, rojo = negativo, dorado como acento.
FONDO = "#1c1c1c"
AZUL = "#3b82f6"
ORO = "#fbbf24"
ROJO = "#ef4444"
VERDE = "#34d399"
CABEZAS = ["#3b82f6", "#fb923c", "#34d399", "#ef4444", "#a78bfa", "#a16207", "#f472b6", "#9ca3af"]

FILAS, COLS_BLOQUE, LADO = 16, 16, 0.2   # dibujo reducido: la matriz real es 256 x 768


class Cabezas(ThreeDScene):
    def etiqueta(self, texto, y=3.1, color=WHITE, size=34):
        t = Text(texto, font_size=size, color=color).move_to(UP * y)
        self.add_fixed_in_frame_mobjects(t)
        return t

    def construct(self):
        self.camera.background_color = FONDO
        rng = np.random.default_rng(3)
        n_cols = 3 * COLS_BLOQUE
        vals = rng.normal(size=(FILAS, n_cols))

        celdas = {}
        grupo = VGroup()
        for r in range(FILAS):
            for c in range(n_cols):
                v = vals[r, c]
                col = AZUL if v > 0 else ROJO
                sq = Square(side_length=LADO, stroke_width=0.4, stroke_color="#1c1c1c",
                            fill_color=col, fill_opacity=min(1.0, 0.25 + 0.5 * abs(v)))
                sq.move_to([(c - n_cols / 2 + 0.5) * LADO, (FILAS / 2 - r - 0.5) * LADO, 0])
                celdas[(r, c)] = sq
                grupo.add(sq)

        def bloque(c0, c1):
            return VGroup(*[celdas[(r, c)] for r in range(FILAS) for c in range(c0, c1)])

        Q, K, V = bloque(0, 16), bloque(16, 32), bloque(32, 48)

        self.set_camera_orientation(phi=62 * DEGREES, theta=-55 * DEGREES, zoom=0.9)
        t1 = self.etiqueta("Una sola matriz grande: 256 × 768")
        self.play(FadeIn(t1), FadeIn(grupo, lag_ratio=0.002), run_time=2.5)
        self.begin_ambient_camera_rotation(rate=0.06)
        self.wait(1.5)

        # 1) se parte en tres
        t2 = self.etiqueta("…que se parte en tres: W_Q, W_K y W_V (256 × 256 cada una)")
        self.play(FadeOut(t1), FadeIn(t2),
                  Q.animate.shift(LEFT * 0.9), V.animate.shift(RIGHT * 0.9), run_time=2)
        nombres = []
        for blq, txt, col in [(Q, "W_Q", AZUL), (K, "W_K", ORO), (V, "W_V", VERDE)]:
            marco = SurroundingRectangle(blq, color=col, buff=0.06, stroke_width=4)
            lab = Text(txt, font_size=26, color=col).next_to(marco, DOWN, buff=0.15)
            nombres.append(VGroup(marco, lab))
        self.play(*[FadeIn(n) for n in nombres], run_time=1.2)
        self.wait(1.5)

        # 2) nos quedamos con W_Q y la cortamos en 8 tiras (cabezas)
        t3 = self.etiqueta("Cada una se corta en 8 tiras de 32 columnas: una por cabeza")
        self.stop_ambient_camera_rotation()
        self.play(FadeOut(t2), FadeIn(t3),
                  *[FadeOut(n) for n in nombres],
                  K.animate.set_opacity(0.0), V.animate.set_opacity(0.0),
                  run_time=1.2)
        self.move_camera(phi=58 * DEGREES, theta=-62 * DEGREES, zoom=2.2,
                         frame_center=Q.get_center(), run_time=2)
        tiras = [VGroup(*[celdas[(r, c)] for r in range(FILAS) for c in (2 * h, 2 * h + 1)]) for h in range(8)]
        marcos = [SurroundingRectangle(tiras[h], color=CABEZAS[h], buff=0.02, stroke_width=4) for h in range(8)]
        self.play(*[Create(m) for m in marcos], run_time=1.2)
        self.play(*[tiras[h].animate.shift(RIGHT * (h - 3.5) * 0.22) for h in range(8)],
                  *[marcos[h].animate.shift(RIGHT * (h - 3.5) * 0.22) for h in range(8)], run_time=1.8)
        self.wait(1)

        # 3) cada cabeza es independiente: se separan en profundidad
        t4 = self.etiqueta("Cada cabeza tiene su propia atención, con números distintos", color=ORO)
        self.play(FadeOut(t3), FadeIn(t4),
                  *[tiras[h].animate.shift(OUT * 0.5 * (h % 2) + UP * 0.12 * (h % 3)) for h in range(8)],
                  *[marcos[h].animate.shift(OUT * 0.5 * (h % 2) + UP * 0.12 * (h % 3)) for h in range(8)],
                  run_time=2)
        self.begin_ambient_camera_rotation(rate=0.12)
        self.wait(4)
