# -*- coding: utf-8 -*-
r"""
voix_003.py — voix off de l'episode 003 : « la sortie dans le vide ».

On reutilise TOUT le moteur de voix_v6 (synthese phrase par phrase, cache,
resserrement des silences, timings mot-a-mot). Ce fichier ne fait que changer
deux choses : le dossier de sortie et les textes.

Pourquoi un fichier separe et pas modifier voix_v6.py ?
  Parce que voix_v6.py est la reference validee de l'episode 002. On ne touche
  pas a une reference : on l'importe et on surcharge ses reglages.

Sujet (veridique) : la sortie extravehiculaire EVA-23 du 16 juillet 2013,
l'astronaute italien Luca Parmitano, dont le casque s'est rempli d'eau.
Source : rapport officiel NASA/ESA. Aucune liberte sur les faits.
"""

import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

import voix_v6 as v  # noqa: E402  (import apres ajustement du path)

RACINE = r"C:\Users\L15\Studio"

# --- on surcharge les reglages globaux du moteur de voix --------------------
v.SORTIE = os.path.join(RACINE, r"06-travail\voix_003")
v.CACHE = os.path.join(v.SORTIE, "cache")

# --- textes : 7 blocs, du hook au CTA ---------------------------------------
# Le bloc 7 porte le CTA parle (promesse propre a l'episode, jamais recopiee).
v.TEXTES = {
    "b1_hook": "Quatre cents kilomètres au-dessus de la Terre, un astronaute "
               "sort de la station spatiale. Entre lui et le vide, une combinaison.",
    "b2_contexte": "Une sortie dure sept heures. Le scaphandre pèse cent trente "
                   "kilos sur Terre. À l'intérieur, il n'y a pas de deuxième chance.",
    "b3_montee": "Juillet deux mille treize. Pendant une sortie de routine, l'eau "
                 "s'accumule dans le casque de l'astronaute italien. Il ne voit plus rien.",
    "b4a": "L'eau glisse vers son nez, puis vers sa bouche. Et il est impossible "
           "de retirer son casque.",
    "b4b": "Le niveau continue de monter. Goutte après goutte.",
    "b5_chute": "Il rentre dans la station aveugle, en apnée. L'enquête parlera "
                "d'un défaut d'évacuation. Dans l'espace, un petit défaut devient une noyade.",
    "b6_cta": "Abonne-toi pour voir comment ils ont corrigé ça.",
}


if __name__ == "__main__":
    sys.exit(v.main())
