# -*- coding: utf-8 -*-
r"""
ep_003_eva.py — episode 003 : « la sortie dans le vide » (EVA-23, 16/07/2013).

Sujet veridique : lors d'une sortie extravehiculaire de routine, le casque de
l'astronaute italien Luca Parmitano s'est rempli d'eau. Il est rentre aveugle,
en apnee. Rapport NASA/ESA. Aucune liberte sur les faits.

Methode : identique a ep_002_iss. On ne reinvente rien.
  - les durees de voix sont lues dans 06-travail\voix_003\*.json (mesurees) ;
  - les plans se partagent la duree de leur bloc ;
  - les cartons s'allument sur un MOT PRONONCE, pas sur un timecode suppose.

Difference de structure (voulue) : 7 blocs au lieu de 6, pour sortir le CTA
dans son propre bloc parle — il est ainsi visible assez longtemps (>= 1,5 s)
et porte une promesse propre a l'episode (regle du 29/11/2026).
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from video_kit import Carton, Ligne, Monteur, Plan

RACINE = r"C:\Users\L15\Studio"
VOIX = os.path.join(RACINE, r"06-travail\voix_003")
ASSETS = os.path.join(RACINE, r"02-projets\002_iss\assets")

ROUGE = (255, 59, 48)
CYAN = (34, 211, 238)
BLANC = (245, 247, 250)
GRIS = (150, 160, 172)

MONT = "Montserrat-Variable.ttf"
INTER = "Inter-Variable.ttf"

# --- blocs de voix ---------------------------------------------------------
FICHIERS = {
    1: "b1_hook",
    2: "b2_contexte",
    3: "b3_montee",
    4: "b4a",
    5: "b4b",
    6: "b5_chute",
    7: "b6_cta",
}
TEXTES = {
    1: "Quatre cents kilomètres au-dessus de la Terre, un astronaute "
       "sort de la station spatiale. Entre lui et le vide, une combinaison.",
    2: "Une sortie dure sept heures. Le scaphandre pèse cent trente "
       "kilos sur Terre. À l'intérieur, il n'y a pas de deuxième chance.",
    3: "Juillet deux mille treize. Pendant une sortie de routine, l'eau "
       "s'accumule dans le casque de l'astronaute italien. Il ne voit plus rien.",
    4: "L'eau glisse vers son nez, puis vers sa bouche. Et il est impossible "
       "de retirer son casque.",
    5: "Le niveau continue de monter. Goutte après goutte.",
    6: "Il rentre dans la station aveugle, en apnée. L'enquête parlera "
       "d'un défaut d'évacuation. Dans l'espace, un petit défaut devient une noyade.",
    7: "Abonne-toi pour voir comment ils ont corrigé ça.",
}
# pauses : les silences internes sont deja resserres dans la voix
GAPS = {1: 0.20, 2: 0.20, 3: 0.22, 4: 0.30, 5: 0.20, 6: 0.28, 7: 0.20}
GEL_FINAL = 0.60


def _lire(nom):
    with open(os.path.join(VOIX, nom + ".json"), "r", encoding="utf-8") as f:
        return json.load(f)


def _index():
    """Durees des blocs, instants de depart, et tous les mots en temps absolu."""
    durees = {}
    for b, nom in FICHIERS.items():
        durees[b] = _lire(nom)["duree"]

    bloc_duree = {b: durees[b] + GAPS[b] for b in durees}
    debut = {}
    t = 0.0
    for b in sorted(bloc_duree):
        debut[b] = t
        t += bloc_duree[b]

    mots = []
    for b in sorted(FICHIERS):
        for m in _lire(FICHIERS[b])["mots"]:
            mots.append({"texte": m["texte"],
                         "debut": m["debut"] + debut[b],
                         "fin": m["fin"] + debut[b]})
    return durees, bloc_duree, debut, mots


DUREES, BLOC_DUREE, DEBUT, MOTS = _index()
DUREE_TOTALE = sum(BLOC_DUREE.values())


def t_mot(mot, apres=0.0):
    """Instant ou `mot` est prononce (a partir de `apres`), ou None."""
    cible = mot.lower().strip(".,;:!?«»\"'")
    for m in MOTS:
        if m["debut"] < apres - 0.01:
            continue
        t = m["texte"].lower().strip(".,;:!?«»\"'")
        if t == cible or t.startswith(cible):
            return m["debut"]
    return None


def t_ou(mot, defaut, apres=0.0):
    v = t_mot(mot, apres)
    return defaut if v is None else v


# --- plans -----------------------------------------------------------------
# Les extraits vidéo viennent de iss_spacewalk.mp4 (352 s, 640x360). On choisit
# des instants espacés pour éviter de revoir deux fois la même image.

B = BLOC_DUREE

SHOTS = [
    # bloc 1 — le hook : l'astronaute en sortie, la Terre en fond (150 s)
    Plan("vid", "iss_spacewalk.mp4", round(B[1] * 0.55, 2), bloc=1, deb=150.0),
    Plan("vid", "iss_spacewalk.mp4", None, bloc=1, deb=120.0),

    # bloc 2 — le contexte : l'astronaute le long des panneaux (75 s)
    Plan("vid", "iss_spacewalk.mp4", round(B[2] * 0.50, 2), bloc=2, deb=75.0),
    Plan("img", "images/iss_exterieur_flyaround.jpg", None, bloc=2,
         z0=1.06, z1=1.10, pan=0.6),

    # bloc 3 — la montée : silhouette sombre (135 s), puis travail (165 s)
    Plan("img", "images/cupola_interieur.jpg", round(B[3] * 0.30, 2), bloc=3,
         z0=1.10, z1=1.04),
    Plan("vid", "iss_spacewalk.mp4", round(B[3] * 0.34, 2), bloc=3, deb=135.0),
    Plan("vid", "iss_spacewalk.mp4", None, bloc=3, deb=165.0),

    # bloc 4 — l'eau vers le nez (secousse + flash ici) : module ELC1 (300 s)
    Plan("vid", "iss_spacewalk.mp4", round(B[4] * 0.50, 2), bloc=4, deb=300.0),
    Plan("img", "images/cupola_interieur.jpg", None, bloc=4, z0=1.00, z1=1.14),

    # bloc 5 — ça monte : jambes / Terre (180 s)
    Plan("vid", "iss_spacewalk.mp4", round(B[5] * 0.55, 2), bloc=5, deb=180.0),
    Plan("img", "images/iss_exterieur_flyaround.jpg", None, bloc=5,
         z0=1.08, z1=1.00),

    # bloc 6 — la chute : l'astronaute le long des panneaux (90 s)
    Plan("vid", "iss_spacewalk.mp4", round(B[6] * 0.55, 2), bloc=6, deb=90.0),
    Plan("img", "images/cupola_interieur.jpg", None, bloc=6, z0=1.00, z1=1.10),

    # bloc 7 — le CTA sur l'image de la station
    Plan("img", "images/iss_exterieur_flyaround.jpg", None, bloc=7,
         z0=1.00, z1=1.08),
]


def _ajuster():
    """Le plan sans duree explicite prend ce qui reste dans son bloc."""
    blocs = {}
    for i, p in enumerate(SHOTS):
        blocs.setdefault(p.bloc, []).append(i)
    dernier_bloc = max(blocs)
    for bloc, indices in blocs.items():
        nones = [i for i in indices if SHOTS[i].dur is None]
        if not nones:
            continue
        cible = BLOC_DUREE[bloc] - (GEL_FINAL if bloc == dernier_bloc else 0.0)
        total = sum(SHOTS[i].dur for i in indices if SHOTS[i].dur is not None)
        reste = round(cible - total, 3)
        for i in nones:
            SHOTS[i].dur = round(reste / len(nones), 3)


_ajuster()


# --- cartons : un seul emplacement, une seule taille ------------------------
Y_CARTON = 300          # bande haute : jamais sur la video, jamais sur les sous-titres


def _badge(d, m):
    x0, y0, x1, y1 = m.px(56), m.px(64), m.px(306), m.px(142)
    d.rounded_rectangle([x0, y0, x1, y1], radius=m.px(39), fill=ROUGE + (235,))
    d.text(((x0 + x1) // 2 + m.px(12), (y0 + y1) // 2 + m.px(2)), "03/03",
           font=m.police(MONT, 46, "Bold"), anchor="mm", fill=BLANC)
    d.polygon([(x0 + m.px(36), y0 + m.px(22)),
               (x0 + m.px(66), y0 + m.px(22)),
               (x0 + m.px(51), y0 + m.px(56))], fill=BLANC)


def _c(texte, couleur):
    """Un carton = une ou deux lignes, TOUJOURS a la meme taille."""
    if len(texte) <= 15:
        return [Ligne(texte, MONT, 150, "Black", Y_CARTON, couleur, 12)]
    mots = texte.split()
    milieu = len(texte) // 2
    coupe, n = 0, 0
    for i, m in enumerate(mots[:-1]):
        n += len(m) + 1
        if n >= milieu:
            coupe = i + 1
            break
    haut = " ".join(mots[:coupe]) or mots[0]
    bas = " ".join(mots[coupe:]) or ""
    return [Ligne(haut, MONT, 150, "Black", Y_CARTON - 72, couleur, 12),
            Ligne(bas, MONT, 150, "Black", Y_CARTON + 72, couleur, 12)]


def _cta():
    """CTA sur deux lignes : l'injonction + la promesse propre a l'episode."""
    return [
        Ligne("ABONNE-TOI", MONT, 132, "Black", Y_CARTON - 60, BLANC, 12),
        Ligne("pour voir comment ils ont corrigé ça", MONT, 58, "Bold",
              Y_CARTON + 70, CYAN, 8),
    ]


def _cartons():
    T = DUREE_TOTALE
    t_eau = t_ou("l'eau", DEBUT[3] + 2.2, apres=DEBUT[3])
    t_noyade = t_ou("noyade", DEBUT[6] + 4.0, apres=DEBUT[6])
    plan = [
        # (texte, couleur, debut, fin)
        ("400 KM", CYAN, 0.0, DEBUT[2]),
        ("7 HEURES", CYAN, DEBUT[2], DEBUT[3]),
        ("2013", CYAN, DEBUT[3], t_eau),
        ("EAU", ROUGE, t_eau, DEBUT[4]),
        ("PIÉGÉ", BLANC, DEBUT[4], DEBUT[5]),
        ("ÇA MONTE", ROUGE, DEBUT[5], DEBUT[6]),
        ("DÉFAUT", CYAN, DEBUT[6], t_noyade),
        ("UNE NOYADE", ROUGE, t_noyade, DEBUT[7]),
    ]
    sortie = []
    for nom, (texte, couleur, t0, t1) in enumerate(plan):
        sortie.append(Carton("c%d" % nom, _c(texte, couleur), t0, min(t1, T)))
    sortie.append(Carton("cta", _cta(), DEBUT[7], T))
    sortie.append(Carton("badge", [], 0.0, T, dessin=_badge, superpose=True))
    return sortie


def creer(apercu=False):
    echelle = 0.5 if apercu else 1.0
    build = os.path.join(RACINE, "06-travail",
                         "eva_kit_apercu" if apercu else "eva_kit")
    return Monteur(
        nom="003 — la sortie dans le vide (v1)",
        racine=RACINE,
        assets=ASSETS,
        voix=VOIX,
        build=build,
        export=os.path.join(RACINE, "03-exports"),
        sortie=os.path.join(RACINE, "03-exports",
                            "003_eva_v1_apercu.mp4" if apercu else "003_eva_v1.mp4"),
        shots=SHOTS,
        cartons=_cartons(),
        voix_fichiers={b: FICHIERS[b] + ".wav" for b in FICHIERS},
        voix_durees=DUREES,
        gaps=GAPS,
        gel_final=GEL_FINAL,
        echelle=echelle,
        sous_titres=[(DEBUT[b], os.path.join(VOIX, FICHIERS[b] + ".json"), TEXTES[b])
                     for b in sorted(FICHIERS) if b != 7],
    )
