#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_video_003.py — fiche de recherche et de structure de l'episode 003.

Ce fichier ne monte rien : il documente, en un endroit lisible, POURQUOI
l'episode 003 est construit comme il l'est. Il s'appuie sur les donnees
publiees (Blossom Data, TikTok Creative Center, analyses de hooks 2026).

Lancer :  py scripts\\plan_video_003.py
"""

# --- 1. Ce que disent les donnees (formats qui percent en 2026) -------------
FORMATS_GAGNANTS = [
    ("Experience scientifique / demonstration", 20.67,
     "x20,67 les vues habituelles du compte (Blossom Data, 44 videos)"),
    ("Enseignement sur un son tendance", 26.0,
     "x26 les vues habituelles (386 videos) — le son est ajoute dans l'app"),
    ("Affirmation forte des les premieres secondes", 6.87,
     "x6,87 quand la promesse est ecrite a l'ecran des l'ouverture"),
    ("Voix off + ecran / mains (sans visage)", 8.46,
     "x8,46 pour les chaines faceless (410 videos)"),
    ("Appel a l'action explicite", 9.94,
     "x9,94 quand on demande quelque chose (contre 6,59 en restant muet)"),
]

# --- 2. Structure Hook-Body-CTA validee -------------------------------------
# Ratio recommande (analyse de 500+ videos virales) :
#   30 s  ->  hook 3 s  |  corps 24 s  |  CTA 3 s
STRUCTURE = [
    ("Hook", "0 - 3 s", "Choc visuel + phrase qui pose le danger. Rien d'autre."),
    ("Contexte", "3 - 12 s", "Le decor et les chiffres cles. Pas de remplissage."),
    ("Montee", "12 - 24 s", "Ca se degrade. La tension monte par paliers."),
    ("Chute", "24 - 30 s", "Le moment attendu + l'explication."),
    ("CTA", "1,5 - 3 s", "Une promesse propre a l'episode, pas une injonction seche."),
]

# --- 3. L'episode 003 : choix et justification -----------------------------
EPISODE = {
    "numero": "003",
    "titre": "La sortie dans le vide",
    "sujet": ("EVA-23, 16 juillet 2013 : le casque de l'astronaute italien "
              "Luca Parmitano se remplit d'eau. Il rentre aveugle, en apnee."),
    "pourquoi_ce_sujet": (
        "Danger reel + histoire vraie + enjeu humain. Le spectateur se projette "
        "(l'eau dans le casque = etouffement). Aucune image choquante, donc "
        "monetisable. Et on possede deja les images (sortie extravehiculaire ISS)."
    ),
    "format": "voix off + extraits EVA + interieurs station (faceless)",
    "duree_cible_s": 35,
    "hook": "« Quatre cents kilometres au-dessus de la Terre, un astronaute "
            "sort de la station. Entre lui et le vide : une combinaison. »",
    "cta": "« ABONNE-TOI pour voir comment ils ont corrige ca. »",
    "son_tendance": "ajoute dans l'app TikTok apres le montage (jamais dans le fichier)",
}

# --- 4. Regles anti-erreurs (tirees de learnings_montage.md) ----------------
ANTI_ERREURS = [
    "Un changement d'image toutes les 2-3 s maximum, jamais d'image fixe > 4 s.",
    "Textes dans le tiers central : chiffre a y=300, sous-titre a y=1560.",
    "Son mesure sur la piste voix seule, pas sur le mix.",
    "Rendu d'abord en --apercu (50 %), final 1080p60 une seule fois.",
    "Verifier par les 5 mesures (verifier.py), pas a l'oeil seul.",
    "CTA >= 1,5 s et jamais assombri par le fondu de sortie.",
]


def main():
    print("=" * 68)
    print("FICHE EPISODE 003 — SCIENCE DU DANGER")
    print("=" * 68)
    print(f"\nTitre : {EPISODE['titre']}")
    print(f"Sujet : {EPISODE['sujet']}")
    print(f"Pourquoi : {EPISODE['pourquoi_ce_sujet']}")
    print(f"Format  : {EPISODE['format']}")
    print(f"Duree   : ~{EPISODE['duree_cible_s']} s")
    print(f"Hook    : {EPISODE['hook']}")
    print(f"CTA     : {EPISODE['cta']}")

    print("\n-- Formats qui percent (donnees 2026) " + "-" * 28)
    for nom, mult, preuve in FORMATS_GAGNANTS:
        print(f"  x{mult:<6} {nom}\n           {preuve}")

    print("\n-- Structure Hook-Body-CTA " + "-" * 38)
    for section, temps, role in STRUCTURE:
        print(f"  {section:<10} {temps:<12} {role}")

    print("\n-- Regles anti-erreurs " + "-" * 42)
    for r in ANTI_ERREURS:
        print(f"  - {r}")

    print("\n" + "=" * 68)


if __name__ == "__main__":
    main()
