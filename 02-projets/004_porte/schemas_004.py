# -*- coding: utf-8 -*-
r"""
schemas_004.py — les deux schemas de l'episode 004 « la porte qui ne s'ouvre pas ».

Regles visuelles :
  - fond NOIR PUR, aucun grain : c'est la « texture schema » qui contraste
    avec les images reelles ;
  - une couleur d'accent (cyan) + le rouge pour la force ;
  - tout reste dans le cadre sur : x entre -3,6 et 3,6, rien sous y = -5,2 ;
  - aucun badge de serie.

Rendu :
    .venv-manim\Scripts\python -m manim -qh --resolution 1080,1920 ^
        --frame_rate 60 schemas_004.py Pression
"""

import os

from manimpango import register_font

RACINE = r"C:\Users\L15\Studio"
for f in os.listdir(os.path.join(RACINE, "05-templates", "fonts")):
    if f.lower().endswith((".ttf", ".otf")):
        try:
            register_font(os.path.join(RACINE, "05-templates", "fonts", f))
        except Exception:
            pass

from manim import (  # noqa: E402
    BLACK, LEFT, RIGHT, UP, DOWN, Arrow, FadeIn, FadeOut, GrowArrow, Line,
    Rectangle, Scene, Text, VGroup, config, Create, ValueTracker,
    always_redraw,
)

CYAN = "#22D3EE"
ROUGE = "#FF3B30"
BLANC = "#F5F7FA"
GRIS = "#5A6270"

config.frame_width = 8.0
config.frame_height = 14.222


def titre(txt):
    return Text(txt, font="Montserrat", weight="BOLD", font_size=44,
                color=BLANC).move_to([0, 5.9, 0])


def legende(txt, taille=28, couleur=BLANC):
    return Text(txt, font="Montserrat", weight="MEDIUM", font_size=taille,
                color=couleur)


class Pression(Scene):
    """Schema 1 : la pression qui plaque la porte."""

    def construct(self):
        self.camera.background_color = BLACK
        self.play(FadeIn(titre("LA PRESSION")), run_time=0.5)

        paroi = Rectangle(width=0.35, height=7.0, stroke_width=3, color=GRIS,
                          fill_opacity=1).move_to([1.0, 0, 0])
        cabine = legende("CABINE", 28, CYAN).move_to([-2.5, 3.9, 0])
        dehors = legende("EXTÉRIEUR", 26, GRIS).move_to([2.35, 3.9, 0])
        self.play(FadeIn(paroi), FadeIn(cabine), FadeIn(dehors), run_time=0.5)

        ys = [2.6, 1.55, 0.5, -0.55, -1.6, -2.65]
        fleches = VGroup(*[
            Arrow([-3.4, y, 0], [0.6, y, 0], buff=0, color=ROUGE,
                  stroke_width=7, max_tip_length_to_length_ratio=0.10)
            for y in ys
        ])
        self.play(*[GrowArrow(f) for f in fleches], run_time=1.6)

        cadre = Rectangle(width=5.6, height=0.42, stroke_width=3,
                          color=GRIS).move_to([0, -4.0, 0])
        self.play(FadeIn(cadre), run_time=0.3)

        jauge = ValueTracker(0.0)

        def barre():
            w = max(0.02, 5.5 * jauge.get_value())
            return Rectangle(width=w, height=0.30, stroke_width=0,
                             color=ROUGE, fill_opacity=1).move_to(
                [cadre.get_left()[0] + 0.05 + w / 2, cadre.get_y(), 0])

        self.add(jauge, always_redraw(barre))
        self.play(jauge.animate.set_value(1.0), run_time=2.2)

        force = Text("9 TONNES", font="Montserrat", weight="HEAVY",
                     font_size=62, color=ROUGE).move_to([0, -4.95, 0])
        self.play(FadeIn(force), run_time=0.5)
        self.wait(0.5)


class PorteBouchon(Scene):
    """Schema 2 : la porte plus grande que son cadre."""

    def construct(self):
        self.camera.background_color = BLACK
        self.play(FadeIn(titre("PORTE-BOUCHON")), run_time=0.5)

        # le cadre : un trou dans la paroi
        cadre = Rectangle(width=1.1, height=6.0, stroke_width=5,
                          color=GRIS).move_to([1.6, 0, 0])
        etiquette = legende("CADRE", 24, GRIS).move_to([1.6, 3.6, 0])
        self.play(Create(cadre), FadeIn(etiquette), run_time=0.7)

        # la porte, plus haute que le trou
        porte = Rectangle(width=0.55, height=7.0, stroke_width=8, color=CYAN,
                          fill_opacity=0).move_to([-1.6, 0, 0])
        self.play(Create(porte), run_time=0.7)

        h1 = Line([-1.32, 3.0, 0], [-1.32, 3.5, 0], stroke_width=6, color=ROUGE)
        h2 = Line([-1.32, -3.0, 0], [-1.32, -3.5, 0], stroke_width=6, color=ROUGE)
        note = legende("PLUS GRANDE QUE LE CADRE", 22, ROUGE).move_to([0, 4.4, 0])
        self.play(FadeIn(h1), FadeIn(h2), FadeIn(note), run_time=0.5)

        # 1) poussee vers le cadre : elle bloque
        groupe = VGroup(porte, h1, h2)
        self.play(groupe.animate.move_to([0.9, 0, 0]), run_time=1.1)
        bloque = legende("BLOQUÉE", 34, ROUGE).move_to([0, -4.3, 0])
        self.play(FadeIn(bloque), run_time=0.4)
        self.wait(0.5)
        self.play(groupe.animate.shift(RIGHT * 0.06), rate_func=lambda t: t,
                  run_time=0.06)
        self.play(groupe.animate.shift(LEFT * 0.06), rate_func=lambda t: t,
                  run_time=0.06)

        # 2) il faut la tirer vers l'interieur
        self.play(FadeOut(bloque), run_time=0.2)
        tirer = legende("TIRER VERS L'INTÉRIEUR", 26, CYAN).move_to([0, -4.3, 0])
        self.play(groupe.animate.move_to([-1.9, 0, 0]), FadeIn(tirer),
                  run_time=1.2)

        fleche = Arrow([-3.3, 0.6, 0], [-2.4, 0.6, 0], buff=0, color=CYAN,
                       stroke_width=6, max_tip_length_to_length_ratio=0.25)
        self.play(GrowArrow(fleche), run_time=0.5)
        self.wait(0.6)

