# -*- coding: utf-8 -*-
r"""
ep_002_iss.py — donnees de l'episode 002 : la fuite de l'ISS (Soyouz MS-09).

Version 6 : les temps ne sont plus ecrits a la main.

  - les durees de voix sont lues dans 06-travail\voix_v6\*.json (mesurees) ;
  - les plans se partagent la duree de leur bloc ;
  - les cartons s'allument sur un MOT PRONONCE, pas sur un timecode suppose.

Consequence : si la voix est regeneree, tout se recale tout seul. Aucun
risque de voir un carton annoncer « 2 MM » trois secondes trop tot.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from video_kit import Carton, Ligne, Monteur, Plan

RACINE = r"C:\Users\L15\Studio"
VOIX = os.path.join(RACINE, r"06-travail\voix_v6")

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
}
TEXTES = {
    1: "À quatre cents kilomètres au-dessus de la Terre, "
       "l'air de la station spatiale commence à fuir.",
    2: "Vingt-neuf août deux mille dix-huit. Six astronautes vivent "
       "dans la Station spatiale internationale. La pression chute "
       "lentement. Trop lentement pour être une erreur de capteur.",
    3: "Les équipes remontent le fil. La fuite ne vient pas de la "
       "station, elle vient d'un vaisseau Soyouz amarré. Deux "
       "millimètres de trou, dans le module orbital.",
    4: "Un astronaute bouche le trou avec son doigt. Puis du ruban adhésif. "
       "Puis de la résine époxy et de la gaze.",
    5: "Pendant ce temps, l'air continue de sortir par un trou de la taille "
       "d'une pointe de stylo.",
    6: "L'enquête conclura à un trou percé à l'usine, puis rebouché à "
       "la va-vite. Un défaut de fabrication. Dans l'espace, il n'y a "
       "pas de deuxième chance.",
}
# pauses : les silences internes sont deja resserres dans la voix
GAPS = {1: 0.20, 2: 0.20, 3: 0.25, 4: 0.45, 5: 0.20, 6: 0.30}
GEL_FINAL = 0.90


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

T_DEUX = t_ou("Deux", DEBUT[3] + 5.4, apres=DEBUT[3])          # le trou de 2 mm
B3_AVANT = T_DEUX - DEBUT[3]                    # duree des 3 plans Soyouz
T_RUBAN_REL = t_ou("ruban", 2.64) - DEBUT[4]    # local au bloc 4
T_EPOXY_REL = t_ou("résine", 4.23) - DEBUT[4]

SHOTS = [
    # bloc 1 — le hook
    Plan("img", "images/detecteur_fuite.jpg", round(BLOC_DUREE[1] * 0.485, 2),
         bloc=1, z0=1.00, z1=1.12),
    Plan("img", "images/detecteur_fuite_2.jpg", None, bloc=1, z0=1.12, z1=1.00),

    # bloc 2 — la Terre
    Plan("vid", "iss_earth_views.mp4", round(BLOC_DUREE[2] * 0.236, 2), bloc=2, deb=20.0),
    Plan("img", "images/iss_exterieur_flyaround.jpg", round(BLOC_DUREE[2] * 0.259, 2),
         bloc=2, z0=1.08, z1=1.08, pan=0.9),
    Plan("vid", "iss_earth_views.mp4", round(BLOC_DUREE[2] * 0.236, 2), bloc=2, deb=40.0),
    Plan("vid", "iss_earth_views.mp4", None, bloc=2, deb=88.0),

    # bloc 3 — le Soyouz, puis le schema du trou
    Plan("img", "images/soyuz_amarre_iss.jpg", round(B3_AVANT * 0.32, 2),
         bloc=3, z0=1.04, z1=1.08, pan=0.7),
    Plan("img", "images/soyuz_amarre_iss.jpg", round(B3_AVANT * 0.34, 2),
         bloc=3, z0=1.08, z1=1.14, pan=-0.6),
    Plan("img", "images/soyuz_amarre_iss.jpg",
         round(B3_AVANT - round(B3_AVANT * 0.32, 2) - round(B3_AVANT * 0.34, 2), 3),
         bloc=3, z0=1.14, z1=1.22),
    Plan("anim", "schemas/schema_trou.mp4", round(BLOC_DUREE[3] - B3_AVANT, 2), bloc=3),

    # bloc 4 — les trois rustines
    Plan("anim", "schemas/schema_rustines.mp4", round(BLOC_DUREE[4], 2), bloc=4),

    # bloc 5 — la pointe de stylo
    Plan("anim", "schemas/schema_pointe.mp4", round(BLOC_DUREE[5], 2), bloc=5),

    # bloc 6 — le defaut de fabrication
    Plan("img", "images/soyuz_ms09_atterrissage.jpg", round(BLOC_DUREE[6] * 0.459, 2),
         bloc=6, z0=1.14, z1=1.00),
    Plan("vid", "iss_earth_views.mp4", round(BLOC_DUREE[6] * 0.224, 2), bloc=6, deb=150.0),
    Plan("vid", "iss_earth_views.mp4", 1.80, bloc=6, deb=170.0),
]

# le dernier plan de chaque bloc prend ce qui reste, pour ne jamais deriver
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
        # sur le dernier bloc, on reserve la place du gel final : la derniere
        # image doit tenir apres la voix, pas s'ajouter a la video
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
    d.text(((x0 + x1) // 2 + m.px(12), (y0 + y1) // 2 + m.px(2)), "02/03",
           font=m.police(MONT, 46, "Bold"), anchor="mm", fill=BLANC)
    d.polygon([(x0 + m.px(36), y0 + m.px(22)),
               (x0 + m.px(66), y0 + m.px(22)),
               (x0 + m.px(51), y0 + m.px(56))], fill=BLANC)


def _c(texte, couleur):
    """
    Un carton = une ou deux lignes, TOUJOURS a la meme taille.

    Un texte trop long serait reduit automatiquement par le moteur, ce qui
    reintroduirait l'irregularite qu'on cherche a supprimer. On le coupe donc
    sur deux lignes, a taille identique.
    """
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


def _cartons():
    T = DUREE_TOTALE
    plan = [
        # (texte, couleur, debut, fin)
        ("400 KM", CYAN, 0.0, t_ou("fuir", DEBUT[1] + 4.0, apres=DEBUT[1])),
        ("FUITE", ROUGE, t_ou("fuir", DEBUT[1] + 4.0, apres=DEBUT[1]), DEBUT[2]),
        ("29 AOÛT 2018", CYAN, DEBUT[2], t_ou("Six", DEBUT[2] + 1.9, apres=DEBUT[2])),
        ("6 PERSONNES", BLANC, t_ou("Six", DEBUT[2] + 1.9, apres=DEBUT[2]), DEBUT[3]),
        ("SOYOUZ", CYAN, t_ou("Soyouz", DEBUT[3], apres=DEBUT[3]), T_DEUX),
        ("2 MM", ROUGE, T_DEUX, DEBUT[4]),
        ("DOIGT", BLANC, t_ou("doigt", DEBUT[4], apres=DEBUT[4]), DEBUT[4] + T_RUBAN_REL),
        ("RUBAN", CYAN, DEBUT[4] + T_RUBAN_REL, DEBUT[4] + T_EPOXY_REL),
        ("ÉPOXY + GAZE", ROUGE, DEBUT[4] + T_EPOXY_REL, DEBUT[5]),
        ("L'AIR CONTINUE", ROUGE, DEBUT[5], DEBUT[6]),
        ("TROU PERCÉ", CYAN, t_ou("usine", DEBUT[6], apres=DEBUT[6]), DEBUT[6] + 3.22),
        ("DÉFAUT DE FABRICATION", ROUGE, t_ou("défaut", DEBUT[6], apres=DEBUT[6]),
         t_ou("chance", DEBUT[6] + 7.0, apres=DEBUT[6])),
        ("ABONNE-TOI", BLANC, t_ou("chance", DEBUT[6] + 7.0, apres=DEBUT[6]), T),
    ]
    sortie = []
    for nom, (texte, couleur, t0, t1) in enumerate(plan):
        sortie.append(Carton("c%d" % nom, _c(texte, couleur), t0, min(t1, T)))
    sortie.append(Carton("badge", [], 0.0, T, dessin=_badge, superpose=True))
    return sortie


def creer(apercu=False):
    echelle = 0.5 if apercu else 1.0
    build = os.path.join(RACINE, "06-travail",
                         "iss_kit_apercu" if apercu else "iss_kit")
    return Monteur(
        nom="002 — la fuite de l'ISS (v6)",
        racine=RACINE,
        assets=os.path.join(RACINE, r"02-projets\002_iss\assets"),
        voix=VOIX,
        build=build,
        export=os.path.join(RACINE, "03-exports"),
        sortie=os.path.join(RACINE, "03-exports",
                            "002_iss_v6_apercu.mp4" if apercu else "002_iss_v6.mp4"),
        shots=SHOTS,
        cartons=_cartons(),
        voix_fichiers={b: FICHIERS[b] + ".wav" for b in FICHIERS},
        voix_durees=DUREES,
        gaps=GAPS,
        gel_final=GEL_FINAL,
        echelle=echelle,
        sous_titres=[(DEBUT[b], os.path.join(VOIX, FICHIERS[b] + ".json"), TEXTES[b])
                     for b in sorted(FICHIERS)],
    )
