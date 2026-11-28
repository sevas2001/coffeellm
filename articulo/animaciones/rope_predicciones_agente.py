from manim import *
import numpy as np

FONDO = "#1c1c1c"
AZUL = "#3b82f6"
ORO = "#fbbf24"
ROJO = "#ef4444"
VERDE = "#34d399"
NARANJA = "#fb923c"


# ---------------------------------------------------------------- 1) RoPE
class RoPE(Scene):
    def construct(self):
        self.camera.background_color = FONDO
        TH = 0.45                      # radianes por token (una "aguja")
        Q0, K0 = 15 * DEGREES, 75 * DEGREES
        LQ, LK = 2.4, 2.0
        m = ValueTracker(5)            # posicion de la query
        n = ValueTracker(2)            # posicion de la key
        O = LEFT * 2.6 + DOWN * 0.3

        circ = Circle(radius=2.6, color=GRAY_D, stroke_width=1.5).move_to(O)
        ejes = VGroup(Line(O + LEFT * 2.9, O + RIGHT * 2.9, color=GRAY_D, stroke_width=1),
                      Line(O + DOWN * 2.9, O + UP * 2.9, color=GRAY_D, stroke_width=1))

        def ang_q(): return Q0 + m.get_value() * TH
        def ang_k(): return K0 + n.get_value() * TH

        q = always_redraw(lambda: Arrow(O, O + LQ * np.array([np.cos(ang_q()), np.sin(ang_q()), 0]), buff=0, color=ROJO, stroke_width=6))
        k = always_redraw(lambda: Arrow(O, O + LK * np.array([np.cos(ang_k()), np.sin(ang_k()), 0]), buff=0, color=AZUL, stroke_width=6))
        ql = always_redraw(lambda: Text("q", font_size=34, color=ROJO).move_to(O + (LQ + 0.35) * np.array([np.cos(ang_q()), np.sin(ang_q()), 0])))
        kl = always_redraw(lambda: Text("k", font_size=34, color=AZUL).move_to(O + (LK + 0.35) * np.array([np.cos(ang_k()), np.sin(ang_k()), 0])))
        arco = always_redraw(lambda: Arc(radius=0.7, start_angle=min(ang_q(), ang_k()), angle=abs(ang_q() - ang_k()), color=ORO, stroke_width=4).shift(O))

        titulo = Text("RoPE: cada vector gira según su posición", font_size=34).to_edge(UP)
        panel_x = 3.3

        def fila(etq, val_fn, color, y, dec=0):
            t = Text(etq, font_size=28, color=color)
            num = DecimalNumber(val_fn(), num_decimal_places=dec, font_size=34, color=color)
            num.add_updater(lambda d: d.set_value(val_fn()))
            g = VGroup(t, num).arrange(RIGHT, buff=0.25).move_to([panel_x, y, 0])
            num.add_updater(lambda d: d.next_to(t, RIGHT, buff=0.25))
            return g

        f1 = fila("posición de q:", lambda: m.get_value(), ROJO, 1.6)
        f2 = fila("posición de k:", lambda: n.get_value(), AZUL, 0.9)
        f3 = fila("distancia:", lambda: m.get_value() - n.get_value(), ORO, 0.0)
        f4 = fila("q · k =", lambda: LQ * LK * np.cos(ang_q() - ang_k()), WHITE, -0.9, dec=2)
        caja = always_redraw(lambda: SurroundingRectangle(f4, color=WHITE, buff=0.18))

        self.play(FadeIn(titulo), Create(circ), FadeIn(ejes), run_time=1.2)
        self.play(GrowArrow(q), GrowArrow(k), FadeIn(ql), FadeIn(kl), Create(arco),
                  FadeIn(f1), FadeIn(f2), FadeIn(f3), FadeIn(f4), Create(caja), run_time=1.8)
        self.wait(1)

        nota = Text("Movemos los dos tokens a la vez: los dos giran lo mismo", font_size=26, color=GRAY_B).to_edge(DOWN)
        self.play(FadeIn(nota))
        self.play(m.animate.set_value(12), n.animate.set_value(9), run_time=4, rate_func=linear)
        nota2 = Text("…el ángulo entre ellos no cambia, y q · k tampoco", font_size=26, color=ORO).to_edge(DOWN)
        self.play(ReplacementTransform(nota, nota2))
        self.wait(1.5)

        nota3 = Text("Ahora alejamos la k: cambia la distancia, cambia el ángulo y cambia q · k", font_size=26, color=GRAY_B).to_edge(DOWN)
        self.play(ReplacementTransform(nota2, nota3))
        self.play(n.animate.set_value(5), run_time=3, rate_func=linear)
        self.wait(1)

        final = Text("q · k solo depende de la DISTANCIA entre los tokens, no de dónde están", font_size=26, color=ORO).to_edge(DOWN)
        self.play(ReplacementTransform(nota3, final))
        self.wait(3)


# ---------------------------------------------------------------- 2) Predicciones en paralelo
class Predicciones(Scene):
    def construct(self):
        self.camera.background_color = FONDO
        toks = ["Érase", "una", "vez", "un", "perro", "que", "vivía", "en", "una"]
        N = len(toks)
        cajas = VGroup()
        for t in toks:
            r = RoundedRectangle(corner_radius=0.08, width=1.3, height=0.6, color=GRAY_B, stroke_width=2)
            cajas.add(VGroup(r, Text(t, font_size=22)))
        cajas.arrange(RIGHT, buff=0.12).move_to(UP * 1.2)

        titulo = Text("Un texto entra entero en el modelo…", font_size=32).to_edge(UP)
        self.play(FadeIn(titulo), FadeIn(cajas, lag_ratio=0.1), run_time=1.8)
        self.wait(0.5)

        titulo2 = Text("…y cada posición predice la siguiente, mirando solo hacia atrás", font_size=30).to_edge(UP)
        self.play(ReplacementTransform(titulo, titulo2))

        flechas = VGroup()
        for i in range(N - 1):
            # contexto en azul, objetivo en dorado
            anims = [cajas[j][0].animate.set_fill(AZUL, opacity=0.35).set_stroke(AZUL) for j in range(i + 1)]
            anims += [cajas[j][0].animate.set_fill(FONDO, opacity=0).set_stroke(GRAY_B) for j in range(i + 1, N)]
            anims += [cajas[i + 1][0].animate.set_fill(ORO, opacity=0.45).set_stroke(ORO)]
            fl = CurvedArrow(cajas[i].get_bottom() + DOWN * 0.05, cajas[i + 1].get_bottom() + DOWN * 0.05, angle=TAU / 5, color=ORO, stroke_width=3)
            flechas.add(fl)
            self.play(*anims, Create(fl), run_time=0.7)
        self.wait(0.5)

        titulo3 = Text("Las 8 predicciones salen a la vez, en una sola pasada", font_size=30, color=ORO).to_edge(UP)
        self.play(ReplacementTransform(titulo2, titulo3),
                  *[cajas[j][0].animate.set_fill(GRAY_D, opacity=0.3).set_stroke(GRAY_B) for j in range(N)], run_time=1)
        self.play(Indicate(flechas, color=ORO, scale_factor=1.05), run_time=1.5)

        # lote
        lote = VGroup(*[Rectangle(width=4.6, height=0.055, stroke_width=0, fill_color=AZUL, fill_opacity=0.3 + 0.02 * i) for i in range(32)]).arrange(DOWN, buff=0.025).move_to(DOWN * 1.2)
        lab = Text("un lote: 32 textos × 256 posiciones = 8192 predicciones por paso", font_size=26).move_to(DOWN * 3.2)
        self.play(FadeIn(lote, lag_ratio=0.05), FadeIn(lab), run_time=2)
        self.wait(3)


# ---------------------------------------------------------------- 3) Bucle del agente
class Agente(Scene):
    def construct(self):
        self.camera.background_color = FONDO

        def caja(txt, color, pos, w=3.6):
            r = RoundedRectangle(corner_radius=0.12, width=w, height=1.0, color=color, stroke_width=3)
            return VGroup(r, Text(txt, font_size=24, color=color)).move_to(pos)

        usuario = caja("Usuario", AZUL, LEFT * 5.2 + UP * 2.2, 2.4)
        modelo = caja("Modelo (Coffee)", VERDE, LEFT * 1.4 + UP * 2.2, 3.4)
        codigo = caja("Código: calculadora", NARANJA, RIGHT * 4.2 + UP * 2.2, 3.6)
        titulo = Text("El modelo propone, el código ejecuta", font_size=32).to_edge(UP, buff=0.25)
        self.play(FadeIn(titulo), FadeIn(usuario), FadeIn(modelo), FadeIn(codigo), run_time=1.2)

        linea = VGroup()

        def poner(txt, color, extra_anims=()):
            t = Text(txt, font_size=24, color=color)
            if len(linea) == 0:
                t.move_to(LEFT * 6.2 + DOWN * 0.6, aligned_edge=LEFT)
            else:
                t.next_to(linea[-1], RIGHT, buff=0.08)
                if t.get_right()[0] > 6.6:
                    t.move_to([-6.2, linea[-1].get_y() - 0.75, 0], aligned_edge=LEFT)
            linea.add(t)
            self.play(FadeIn(t, shift=UP * 0.1), *extra_anims, run_time=0.7)

        def activa(c):
            return Indicate(c, color=c[0].get_color(), scale_factor=1.08)

        poner("¿Cuánto es 37 por 12?", AZUL, [activa(usuario)])
        self.wait(0.3)
        poner("<|asistente|>", GRAY_B, [activa(modelo)])
        poner("<|llamada|>", VERDE)
        poner("37*12", VERDE)
        poner("<|fin_llamada|>", VERDE)

        pausa = Text("el modelo se detiene…", font_size=26, color=ORO).move_to(DOWN * 2.6)
        flecha = Arrow(modelo.get_right(), codigo.get_left(), buff=0.1, color=NARANJA, stroke_width=4)
        self.play(FadeIn(pausa), GrowArrow(flecha), activa(codigo), run_time=1.2)
        calc = Text("calculadora('37*12') = 444", font_size=26, color=NARANJA).next_to(codigo, DOWN, buff=0.3)
        self.play(FadeIn(calc), run_time=0.8)
        self.wait(0.6)

        flecha2 = Arrow(codigo.get_left() + DOWN * 0.25, modelo.get_right() + DOWN * 0.25, buff=0.1, color=NARANJA, stroke_width=4)
        self.play(FadeOut(pausa), GrowArrow(flecha2), run_time=0.8)
        poner("<|resultado|>", NARANJA)
        poner("444", NARANJA)
        poner("<|fin_resultado|>", NARANJA)

        sigue = Text("…y el modelo sigue escribiendo, leyendo el resultado", font_size=26, color=ORO).move_to(DOWN * 2.6)
        self.play(FadeIn(sigue), activa(modelo))
        poner("37 por 12 son 444.", VERDE)
        poner("<|fin_turno|>", GRAY_B)
        self.wait(1)
        fin = Text("verde: lo escribe el modelo · naranja: lo pone nuestro código", font_size=24, color=GRAY_B).move_to(DOWN * 3.4)
        self.play(FadeIn(fin))
        self.wait(3)
