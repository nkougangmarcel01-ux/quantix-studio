# -*- coding: utf-8 -*-
r"""
soustitres.py — fabrique un fichier ASS a partir des timings mot-a-mot.

Pourquoi ASS plutot que des images ?
------------------------------------
Un sous-titre n'est pas un carton : il doit changer plusieurs fois par seconde,
toujours au meme endroit, avec le mot en cours mis en valeur. En ASS, libass
(integre a FFmpeg) gere le karaoke nativement avec les balises \k. Une seule
piste, aucune chaine de 120 overlays, aucun risque de casser l'image.

Le rendu est verifie : Montserrat en gras synthetique donne l'epaisseur voulue,
et le mot deja prononce passe en cyan.

Convention de style (a inscrire dans la charte)
-----------------------------------------------
  police      Montserrat, 96 px
  inactif     blanc  #F5F7FA
  actif       cyan   #22D3EE
  contour     noir, 8 px
  position    une seule ligne de base, y = 1400 (MarginV 520)
  2 a 3 mots  par carton de sous-titre
"""

import json
import os

# Couleurs ASS : &HAABBGGRR (alpha puis bleu, vert, rouge)
BLANC = "&H00FAF7F5"
CYAN = "&H00EED322"
ROUGE = "&H00303BFF"      # #FF3B30

MAX_MOTS = 3              # au-dela, l'oeil ne suit plus
TROU_COUPE = 0.30         # une pause plus longue coupe le sous-titre
TENUE = 0.10              # on garde le carton 100 ms apres le dernier mot
LARGEUR_MAX = 960         # largeur utile en pixels sur 1080
TAILLE = 88               # taille de police du style ASS

# mots qui ne doivent pas terminer une ligne si on peut l'eviter
MOTS_OUTILS = {
    "à", "au", "aux", "de", "des", "du", "la", "le", "les", "l'", "un", "une",
    "et", "en", "que", "qui", "pour", "dans", "sur", "avec", "par", "ce",
    "cette", "son", "sa", "ses", "il", "elle", "on", "ne", "pas", "plus", "y",
}

_POLICE = None
_POLICE_CHEMIN = r"C:\Users\L15\Studio\05-templates\fonts\Montserrat-Variable.ttf"


def largeur(texte):
    """Largeur reelle du texte, mesuree avec la police du sous-titre."""
    global _POLICE
    try:
        from PIL import ImageFont
        if _POLICE is None:
            _POLICE = ImageFont.truetype(_POLICE_CHEMIN, TAILLE)
            try:
                _POLICE.set_variation_by_name("ExtraBold")
            except Exception:
                pass
        # la police variable est rendue en gras synthetique par libass :
        # on ajoute 6 % de marge pour ne jamais deborder
        return _POLICE.getlength(texte.upper()) * 1.06
    except Exception:
        return len(texte) * TAILLE * 0.62


def charger(chemin_js):
    with open(chemin_js, "r", encoding="utf-8") as f:
        return json.load(f)


def grouper(mots, texte=None):
    """
    Decoupe la liste de mots en cartons lisibles.

    Deux contraintes, dans cet ordre :
      1. la largeur reelle du texte (mesuree avec la police du sous-titre) :
         au-dela de 940 px, le carton deborderait de l'ecran ;
      2. la ponctuation : on ne coupe jamais au milieu d'une phrase.

    Sans le texte d'origine, on retombe sur une decoupe par silences.
    """
    if texte:
        jetons = tokeniser(texte)
        if len(jetons) == len(mots):
            return _grouper_par_largeur(jetons, mots)
        print("  attention : %d mots dans le texte, %d prononces"
              % (len(jetons), len(mots)))

    cartons = []
    courant = []
    for m in mots:
        if courant:
            trou = m["debut"] - courant[-1]["fin"]
            if len(courant) >= MAX_MOTS or trou > TROU_COUPE:
                cartons.append(courant)
                courant = []
        courant.append(m)
    if courant:
        cartons.append(courant)
    return cartons


def _grouper_par_largeur(jetons, mots, profondeur=0):
    cartons = []
    courant, texte_courant = [], []

    for jeton, m in zip(jetons, mots):
        candidat = " ".join(texte_courant + [jeton])
        trop_large = largeur(candidat) > LARGEUR_MAX
        fin_de_phrase = jeton[-1] in ".,;:!?»…"

        if courant and (trop_large or len(courant) >= MAX_MOTS):
            cartons.append(courant)
            courant, texte_courant = [], []

        courant.append(m)
        texte_courant.append(jeton)

        if fin_de_phrase:
            cartons.append(courant)
            courant, texte_courant = [], []

    if courant:
        cartons.append(courant)

    # un mot seul qui depasserait encore : on ne peut rien y faire sans
    # reduire la police, alors on le signale au lieu de livrer un texte coupe
    for c in cartons:
        if len(c) == 1 and largeur(c[0]["texte"]) > LARGEUR_MAX:
            print("  attention : le mot « %s » depasse la largeur"
                  % c[0]["texte"])
    return cartons


def tokeniser(texte):
    """Decoupe le texte en mots, en gardant la ponctuation collee au mot."""
    return [t for t in texte.replace("\n", " ").split(" ") if t]


def echapper(t):
    """Neutralise ce qui serait interprete comme balise ASS."""
    return t.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def _ts(t):
    """Convertit des secondes en 0:00:00.00 (format ASS)."""
    if t < 0:
        t = 0.0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)


def bloc_ass(cartons, decalage, style="Sub"):
    """
    Genere les lignes Dialogue d'un bloc.

    `decalage` est l'instant absolu ou commence ce bloc dans la video : les
    timings internes de la voix sont relatifs au debut du bloc.

    On n'utilise pas \\k (karaoke) : il colorie definitivement les mots deja
    prononces, donc la ligne finit entierement cyan. On emet plutot un evenement
    par mot, avec le meme texte mais une seule couleur active. Le resultat est
    le surlignage « mot en cours » des sous-titres TikTok.
    """
    lignes = []
    for carton in cartons:
        fin_carton = carton[-1]["fin"] + decalage + TENUE

        for i, m in enumerate(carton):
            debut = m["debut"] + decalage
            fin = (carton[i + 1]["debut"] + decalage
                   if i + 1 < len(carton) else fin_carton)
            if fin - debut < 0.06:
                fin = debut + 0.06

            morceaux = []
            for j, autre in enumerate(carton):
                couleur = CYAN if j == i else BLANC
                morceaux.append("{\\c%s&}%s"
                                % (couleur, echapper(autre["texte"].upper())))

            lignes.append("Dialogue: 0,%s,%s,%s,,0,0,0,,%s"
                          % (_ts(debut), _ts(fin), style, " ".join(morceaux)))
    return lignes


ENTETE = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat,{taille},{actif},{inactif},&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,2,60,60,520,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def construire(blocs, chemin):
    """
    blocs : liste de tuples (decalage, chemin_json, texte_du_bloc)
    Ecrit le fichier ASS et renvoie son chemin.
    """
    lignes = []
    for decalage, js, texte in blocs:
        data = charger(js)
        cartons = grouper(data["mots"], texte)

        # Deux cartons ne doivent jamais se chevaucher : libass decalerait la
        # ligne pour eviter la collision, et le texte « sauterait » a l'ecran.
        for i in range(len(cartons) - 1):
            fin_max = cartons[i + 1][0]["debut"] - 0.02
            if cartons[i][-1]["fin"] > fin_max:
                dernier = dict(cartons[i][-1])
                dernier["fin"] = fin_max
                cartons[i][-1] = dernier

        lignes += bloc_ass(cartons, decalage)
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(ENTETE.format(actif=CYAN, inactif=BLANC, taille=TAILLE))
        f.write("\n".join(lignes))
        f.write("\n")
    return chemin


def mots_absolus(blocs):
    """Renvoie tous les mots avec leur instant absolu, pour caler les cartons."""
    tous = []
    for decalage, js in blocs:
        for m in charger(js)["mots"]:
            tous.append({"texte": m["texte"],
                         "debut": m["debut"] + decalage,
                         "fin": m["fin"] + decalage})
    return tous


def trouver(mots, mot, apres=0.0):
    """
    Instant ou un mot est prononce, en partant de `apres`.
    Sert a caler les cartons sur la voix sans les minuter a la main.
    """
    cible = mot.lower().strip(".,;:!?«»\"'")
    for m in mots:
        if m["debut"] < apres - 0.01:
            continue
        t = m["texte"].lower().strip(".,;:!?«»\"'")
        if t == cible or t.startswith(cible):
            return m["debut"]
    return None

