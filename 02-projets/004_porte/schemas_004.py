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
    """Schema 2 : la porte plus grande que son cadre (plein cadre)."""

    def construct(self):
        self.camera.background_color = BLACK

        titre = Text("PORTE-BOUCHON", font="Montserrat", weight="BOLD",
                     font_size=54, color=BLANC).move_to([0, 6.3, 0])
        sous = Text("PLUS GRANDE QUE LE CADRE", font="Montserrat", weight="MEDIUM",
                    font_size=30, color=CYAN).move_to([0, 5.55, 0])
        self.play(FadeIn(titre), FadeIn(sous), run_time=0.6)

        cadre = Rectangle(width=2.1, height=8.0, stroke_width=10,
                          color=GRIS).move_to([1.35, -0.55, 0])
        porte = Rectangle(width=2.9, height=9.4, stroke_width=12,
                          color=CYAN, fill_opacity=0.06,
                          fill_color=CYAN).move_to([-1.35, -0.55, 0])
        self.play(Create(cadre), run_time=0.5)
        self.play(Create(porte), run_time=0.6)

        # on l'amene dans le cadre
        self.play(porte.animate.move_to([1.35, -0.55, 0]), run_time=1.0)

        # depassements, mesures sur le cadre
        d1 = Line([1.35, 3.45, 0], [1.35, 4.15, 0], stroke_width=12, color=ROUGE)
        d2 = Line([1.35, -4.55, 0], [1.35, -5.25, 0], stroke_width=12, color=ROUGE)
        h1 = Line([0.75, 3.45, 0], [1.95, 3.45, 0], stroke_width=4, color=ROUGE)
        h2 = Line([0.75, -4.55, 0], [1.95, -4.55, 0], stroke_width=4, color=ROUGE)
        marques = VGroup(d1, d2, h1, h2)
        self.play(FadeIn(marques), run_time=0.5)

        bloque = Text("ELLE DÉBORDE", font="Montserrat", weight="HEAVY",
                      font_size=46, color=ROUGE).move_to([0, -6.2, 0])
        self.play(FadeIn(bloque), run_time=0.4)
        self.wait(0.6)

        # il faut la tirer vers l'interieur
        self.play(FadeOut(bloque), FadeOut(marques), run_time=0.25)
        tirer = Text("TIRER VERS L'INTÉRIEUR", font="Montserrat", weight="BOLD",
                     font_size=38, color=CYAN).move_to([0, -6.2, 0])
        fleche = Arrow([-0.1, -0.55, 0], [-2.1, -0.55, 0], buff=0,
                       color=CYAN, stroke_width=10,
                       max_tip_length_to_length_ratio=0.18)
        self.play(porte.animate.move_to([-1.35, -0.55, 0]),
                  FadeIn(tirer), GrowArrow(fleche), run_time=1.1)
        self.wait(0.8)

