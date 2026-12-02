# -*- coding: utf-8 -*-
r"""
voix_004.py — voix de l'episode 004, bloc par bloc, avec direction prosodique.

Chaque bloc a son propre debit et sa propre hauteur : c'est ce qui distingue
une lecture plate d'une narration. Les durees mesurees servent ensuite a caler
la timeline Remotion (aucune estimation a l'oreille).

Sortie : 06-travail\voix_004\bN.wav / bN.json + timeline.json
"""

import json
import os
import sys

import numpy as np

RACINE = r"C:\Users\L15\Studio"
sys.path.insert(0, os.path.join(RACINE, "src"))
import voix_v6 as V  # noqa: E402

SORTIE = os.path.join(RACINE, "06-travail", "voix_004")

# (id, phrases, debit, hauteur, pause apres le bloc)
BLOCS = [
    ("b1", ["Même l'homme le plus fort du monde.",
            "Ne pourrait pas ouvrir cette porte en plein vol."], "-6%", "-1Hz", 0.30),
    ("b2", ["Neuf tonnes d'air la plaquent contre son cadre.",
            "L'équivalent de six voitures."], "-4%", "-3Hz", 0.28),
    ("b3", ["Et ce n'est pas la serrure.",
            "C'est la pression, qui monte à chaque mètre."], "-2%", "-1Hz", 0.25),
    ("b4", ["Mais le vrai piège est ailleurs :",
            "dans la forme de la porte."], "-7%", "-3Hz", 0.35),
    ("b5", ["Une porte d'avion est plus grande que son cadre.",
            "Pour l'ouvrir, il faut d'abord la tirer vers l'intérieur.",
            "Contre ces neuf tonnes."], "-3%", "-1Hz", 0.30),
    ("b6", ["Plus l'avion monte, plus la pression la verrouille toute seule.",
            "Comme un bouchon trop large pour son goulot."], "-4%", "-2Hz", 0.30),
    ("b7", ["Pourtant, au sol, un passager peut l'ouvrir."], "-4%", "-1Hz", 0.26),
    ("b7a", ["Une porte pèse environ cent kilos.",
             "Elle pivote sur ses charnières, puis glisse le long du fuselage."], "-2%", "-1Hz", 0.30),
    ("b8", ["Parce qu'il n'y a aucune pression."], "-3%", "-1Hz", 0.28),
    ("b9", ["Et en janvier deux mille vingt-quatre,",
            "un panneau de porte a été arraché en plein vol.",
            "Pas par un passager : quatre boulons manquaient."], "-6%", "-2Hz", 0.30),
    ("b9a", ["À seize mille pieds, la cabine s'est dépressurisée en quelques secondes.",
             "Personne n'est mort.",
             "Mais le panneau n'a jamais été retrouvé."], "-4%", "-2Hz", 0.30),
    ("b10", ["Alors à ton avis :",
             "combien de temps la cabine met-elle à se vider ?"], "-6%", "+1Hz", 0.45),
    ("b11", ["La réponse est dans la pression.",
             "Et à dix mille mètres, même l'homme le plus fort du monde",
             "ne pourrait pas l'ouvrir."], "-2%", "-2Hz", 0.90),
]

def construire(nom, phrases, rate, pitch, pause):
    V.SORTIE = SORTIE
    V.CACHE = os.path.join(SORTIE, "cache")
    os.makedirs(V.CACHE, exist_ok=True)
    V.RATE = rate
    V.PITCH = pitch

    morceaux, mots, curseur = [], [], 0.0
    for i, ph in enumerate(phrases):
        audio, m = V.traiter_phrase(ph)
        morceaux.append(audio)
        for x in m:
            mots.append({"texte": x["texte"],
                         "debut": round(x["debut"] + curseur, 4),
                         "fin": round(x["fin"] + curseur, 4)})
        curseur += len(audio) / V.SR
        if i < len(phrases) - 1:
            silence = np.zeros(int(0.18 * V.SR), dtype=np.int16)
            morceaux.append(silence)
            curseur += 0.18

    son = np.concatenate(morceaux)
    V.ecrire_wav(os.path.join(SORTIE, nom + ".wav"), son)
    with open(os.path.join(SORTIE, nom + ".json"), "w", encoding="utf-8") as f:
        json.dump({"duree": round(len(son) / V.SR, 4), "mots": mots}, f,
                  ensure_ascii=False, indent=1)
    return len(son) / V.SR, pause


def main():
    os.makedirs(SORTIE, exist_ok=True)
    lignes, t = [], 0.0
    for nom, phrases, rate, pitch, pause in BLOCS:
        duree, pause = construire(nom, phrases, rate, pitch, pause)
        lignes.append({"bloc": nom, "debut": round(t, 3),
                       "duree": round(duree, 3),
                       "fin": round(t + duree, 3)})
        print("  %s : %.2f s  (%.2f -> %.2f)" % (nom, duree, t, t + duree), flush=True)
        t = t + duree + pause

    with open(os.path.join(SORTIE, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"blocs": lignes, "total": round(t, 3)}, f, indent=1)
    print("  TOTAL (avec pauses) : %.2f s" % t, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())



