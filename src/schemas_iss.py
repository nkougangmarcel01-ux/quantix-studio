# -*- coding: utf-8 -*-
r"""
schemas_iss.py — fabrique les schemas animes de l'episode 002 (la fuite de l'ISS).

Pourquoi ce script ?
--------------------
Aucune photo libre de droits ne montre le trou de 2 mm du Soyouz MS-09 : les
seules images existantes viennent de Roscosmos et leur statut juridique est
incertain. Plutot que d'utiliser une photo approximative (un astronaute qui
photographie la Terre pendant que la voix parle d'un trou), on fabrique le
schema nous-memes.

Trois avantages :
  1. zero risque juridique — tout est dessine ici ;
  2. le schema montre EXACTEMENT ce que la voix decrit ;
  3. c'est une signature visuelle reutilisable sur les prochains episodes.

Rendu : 1080 x 810 (la « bande nette » de la charte), 60 images/s, sans son.
Les images sont dessinees avec Pillow puis envoyees a FFmpeg par un tube
(stdin) en RGB brut : pas de fichiers PNG intermediaires, donc rapide.

Usage :
    py schemas_iss.py            # fabrique les 3 clips + les planches d'apercu
"""

import os
import subprocess
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# 0. Chemins et constantes
# ----------------------------------------------------------------------------

RACINE = r"C:\Users\L15\Studio"
SORTIE = os.path.join(RACINE, r"02-projets\002_iss\assets\schemas")
POLICES = os.path.join(RACINE, r"05-templates\fonts")
APERCU = os.path.join(RACINE, r"06-travail\iss_build_v2\apercus_schemas")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")

L, H = 1080, 810          # la bande nette de la charte
FPS = 60

# Palette de la charte (00-charte\charte-visuelle.md)
FOND = (11, 15, 20)       # #0B0F14
INTERIEUR = (16, 23, 31)  # legerement plus clair : volume pressurise
ESPACE = (5, 7, 10)       # presque noir : le vide
PAROI = (42, 51, 64)
PAROI_CLAIR = (58, 70, 86)
ROUGE = (255, 59, 48)     # #FF3B30
CYAN = (34, 211, 238)     # #22D3EE
BLANC = (245, 247, 250)   # #F5F7FA
GRIS = (150, 160, 172)
PEAU = (216, 188, 160)    # teinte « doigt » : ce n'est pas une couleur d'accent

# Geometrie de la coupe
PAROI_X0, PAROI_X1 = 500, 585     # epaisseur visible de la paroi (85 px)
TROU_CX = (PAROI_X0 + PAROI_X1) // 2
TROU_CY = 405
TROU_R = 19                        # demi-hauteur du percage (38 px de diametre)

os.makedirs(SORTIE, exist_ok=True)
os.makedirs(APERCU, exist_ok=True)


# ----------------------------------------------------------------------------
# 1. Outils de dessin
# ----------------------------------------------------------------------------

def police(nom, taille, graisse):
    """Charge une police variable et applique une graisse nommee."""
    f = ImageFont.truetype(os.path.join(POLICES, nom), taille)
    try:
        f.set_variation_by_name(graisse)
    except Exception:
        pass
    return f


def lissage(x):
    """Adoucit une valeur entre 0 et 1 (courbe en S) pour les transitions."""
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def entre(t, a, b):
    """Progression de 0 a 1 entre les instants a et b."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return lissage((t - a) / (b - a))


_BASE = None


def base():
    """Decor fixe : les deux volumes et la paroi percee. Calcule une seule fois."""
    global _BASE
    if _BASE is not None:
        return _BASE

    im = Image.new("RGBA", (L, H), FOND + (255,))
    d = ImageDraw.Draw(im)

    # Volume interieur (a gauche) et vide (a droite)
    d.rectangle([0, 0, PAROI_X0, H], fill=INTERIEUR + (255,))
    d.rectangle([PAROI_X1, 0, L, H], fill=ESPACE + (255,))

    # La paroi, avec deux liseres clairs qui donnent l'epaisseur
    d.rectangle([PAROI_X0, 0, PAROI_X1, H], fill=PAROI + (255,))
    d.rectangle([PAROI_X0, 0, PAROI_X0 + 3, H], fill=PAROI_CLAIR + (255,))
    d.rectangle([PAROI_X1 - 3, 0, PAROI_X1, H], fill=PAROI_CLAIR + (255,))

    # Le percage : un tunnel sombre qui traverse toute l'epaisseur
    d.rectangle([PAROI_X0 - 2, TROU_CY - TROU_R, PAROI_X1 + 2, TROU_CY + TROU_R],
                fill=ESPACE + (255,))
    # Chants du percage : deux traits clairs pour lire la profondeur
    d.line([PAROI_X0 - 2, TROU_CY - TROU_R, PAROI_X1 + 2, TROU_CY - TROU_R],
           fill=(96, 112, 132, 255), width=2)
    d.line([PAROI_X0 - 2, TROU_CY + TROU_R, PAROI_X1 + 2, TROU_CY + TROU_R],
           fill=(96, 112, 132, 255), width=2)

    # liseres haut et bas : detachent le panneau du fond flou
    d.line([0, 1, L, 1], fill=(46, 56, 70, 255), width=2)
    d.line([0, H - 2, L, H - 2], fill=(46, 56, 70, 255), width=2)

    _BASE = im
    return im


def zoom(im, z):
    """Zoom centre : on recadre puis on re-agrandit. z = 1.0 => aucun zoom."""
    if abs(z - 1.0) < 1e-4:
        return im
    w, h = im.size
    cw, ch = int(w / z), int(h / z)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.LANCZOS)


def etiquettes(im, titre_gauche=None, titre_droite=None, note=None):
    """Petites etiquettes fixes, dessinees APRES le zoom (elles ne grossissent pas)."""
    d = ImageDraw.Draw(im)
    f_petit = police("Inter-Variable.ttf", 26, "SemiBold")
    f_note = police("Inter-Variable.ttf", 19, "Regular")

    if titre_gauche:
        d.text((44, 42), titre_gauche, font=f_petit, fill=CYAN + (235,))
    if titre_droite:
        larg = d.textlength(titre_droite, font=f_petit)
        d.text((L - 44 - larg, 42), titre_droite, font=f_petit, fill=GRIS + (235,))
    if note:
        d.text((44, H - 46), note, font=f_note, fill=(120, 130, 145, 210))
    return im


def plaque(im, boite, rayon, remplissage, hachures=(), contour=None, alpha=255):
    """
    Dessine une forme (ruban, gaze) en la decoupant proprement a son contour.

    Sans ce decoupage, les hachures depassent du patch et le rendu ressemble
    a des pics. On dessine donc sur un calque separe, puis on applique un
    masque arrondi a son canal alpha avant de le poser sur l'image.
    """
    masque = Image.new("L", (L, H), 0)
    ImageDraw.Draw(masque).rounded_rectangle(boite, radius=rayon, fill=255)

    calque = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    d.rounded_rectangle(boite, radius=rayon,
                        fill=remplissage + (alpha,))

    for (x1, y1, x2, y2, couleur, epaisseur) in hachures:
        d.line([x1, y1, x2, y2], fill=couleur + (alpha,), width=epaisseur)

    if contour:
        d.rounded_rectangle(boite, radius=rayon, outline=contour + (alpha,), width=2)

    # On ecrete le canal alpha du calque par le masque arrondi
    calque.putalpha(ImageChops.multiply(calque.getchannel("A"), masque))
    return Image.alpha_composite(im, calque)


# ----------------------------------------------------------------------------
# 2. Le flux d'air (particules)
# ----------------------------------------------------------------------------

def flux_air(d, t, intensite, depart_x, vitesse=330.0, portee=420.0,
             nb=30, graine=7):
    """
    Trace un jet de particules qui s'echappe vers la droite.

    Chaque particule a une « phase » fixe : sa position ne depend que de t.
    Aucun etat a memoriser, donc un rendu reproductible image par image.
    `intensite` (0 a 1) regle l'opacite et la longueur du jet : c'est ainsi
    qu'on coupe la fuite quand le trou est bouche.
    """
    if intensite <= 0.01:
        return
    rnd = random.Random(graine)
    for i in range(nb):
        decalage = rnd.random()
        ecart = rnd.uniform(-1.0, 1.0)
        taille = rnd.uniform(2.0, 4.4)

        u = (t / 1.35 + decalage + i / nb) % 1.0
        limite = 0.92 * intensite + 0.08
        if u > limite:
            continue

        x = depart_x + u * portee
        # Le jet s'elargit en s'eloignant : c'est ce qui le rend lisible.
        y = TROU_CY + ecart * (10 + u * 52)

        alpha = int(240 * intensite * (1.0 - u) ** 1.3)
        if alpha <= 6:
            continue
        d.ellipse([x - taille, y - taille, x + taille, y + taille],
                  fill=CYAN + (alpha,))
        # petite trainee derriere la particule
        d.ellipse([x - taille * 2.6, y - taille * 0.5,
                   x - taille * 0.9, y + taille * 0.5],
                  fill=CYAN + (int(alpha * 0.35),))


def halo(im, intensite, cx, cy, rayon=78):
    """
    Lueur douce cote interieur. Un cercle plein donnerait l'impression d'une
    bille collee sur la paroi : on floute donc largement un disque de faible
    opacite, ce qui ne laisse qu'une lueur.
    """
    if intensite <= 0.01:
        return im
    calque = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    d.ellipse([cx - rayon, cy - rayon, cx + rayon, cy + rayon],
              fill=CYAN + (int(78 * intensite),))
    calque = calque.filter(ImageFilter.GaussianBlur(rayon * 0.55))
    return Image.alpha_composite(im, calque)


# ----------------------------------------------------------------------------
# 3. Clip 1 — « 2 mm dans le module orbital »  (3,17 s)
# ----------------------------------------------------------------------------

DUREE_TROU = 3.17


def image_trou(t, duree):
    im = base().copy()
    d = ImageDraw.Draw(im)

    # La fuite est deja la, et elle s'intensifie doucement
    intensite = 0.55 + 0.45 * entre(t, 0.0, 1.4)
    im = halo(im, intensite, PAROI_X0 - 24, TROU_CY, rayon=96)
    d = ImageDraw.Draw(im)
    flux_air(d, t, intensite, PAROI_X1 + 6)

    # Zoom lent : la camera « avance » vers le trou
    im = zoom(im, 1.00 + 0.06 * (t / duree))

    # Etiquettes et cote rouge
    im = etiquettes(im, "INTÉRIEUR", "VIDE",
                    "SCHÉMA — ÉCHELLE AGRANDIE, PAS À L'ÉCHELLE RÉELLE")
    d = ImageDraw.Draw(im)

    # Pas d'etiquette « 2 MM » ici : le carton t3b la porte deja, et la
    # doubler alourdit l'image. On garde seulement le repere rouge.
    a = int(230 * entre(t, 0.25, 0.9))
    if a > 0:
        d.rounded_rectangle([PAROI_X0 - 16, TROU_CY - TROU_R - 16,
                             PAROI_X1 + 16, TROU_CY + TROU_R + 16],
                            radius=(TROU_R + 16), outline=ROUGE + (a,), width=3)
    return im


# ----------------------------------------------------------------------------
# 4. Clip 2 — les trois rustines  (6,34 s = 2,18 + 1,40 + 2,76)
# ----------------------------------------------------------------------------

DUREE_RUSTINES = 6.34
T_RUBAN = 2.18      # le doigt s'ecarte, le ruban arrive
T_EPOXY = 3.58      # l'epoxy et la gaze recouvrent tout


def image_rustines(t, duree):
    im = base().copy()

    # La fuite faiblit a mesure qu'on bouche, puis s'arrete a l'epoxy
    if t < T_RUBAN:
        # doigt en place : il ne bouche pas tout, la fuite tombe de 0,85 a 0,35
        intensite = 0.85 - 0.50 * entre(t, 0.35, T_RUBAN)
    elif t < T_EPOXY:
        intensite = 0.35 - 0.23 * entre(t, T_RUBAN, T_EPOXY)
    else:
        intensite = 0.12 * (1.0 - entre(t, T_EPOXY, T_EPOXY + 0.55))

    im = halo(im, max(0.0, intensite), PAROI_X0 - 24, TROU_CY, rayon=96)
    d = ImageDraw.Draw(im)
    flux_air(d, t, max(0.0, intensite), PAROI_X1 + 6)

    # --- Phase 1 : le doigt vient boucher le trou -------------------------
    if t < T_RUBAN:
        p = entre(t, 0.10, 0.75)                 # entree du doigt
        # la pulpe s'enfonce legerement dans le percage : c'est ce qui rend
        # le bouchage lisible (sinon le trou reste noir et parait ouvert)
        pointe = -40 + (PAROI_X1 + 2 + 40) * p
        if pointe > -30:
            d.rounded_rectangle([-260, TROU_CY - 44, pointe, TROU_CY + 44],
                                radius=44, fill=PEAU + (255,))
            # l'ongle, pour que la forme se lise comme un doigt
            d.ellipse([pointe - 36, TROU_CY - 26, pointe - 4, TROU_CY + 18],
                      fill=(238, 214, 190, 255), outline=(150, 120, 96, 255), width=2)

    # --- Phase 2 : le ruban adhesif ---------------------------------------
    if t >= T_RUBAN:
        p = entre(t, T_RUBAN, T_RUBAN + 0.45)
        a = int(255 * p)
        y0, y1 = TROU_CY - 34, TROU_CY + 34
        boite = [PAROI_X0 - 84, y0, PAROI_X1 + 84, y1]
        hachures = []
        for k in range(PAROI_X0 - 84, PAROI_X1 + 84, 20):
            hachures.append((k, y1, k + 34, y0, (118, 126, 138), 3))
        im = plaque(im, boite, 8, (176, 184, 196), hachures,
                    contour=(226, 232, 240), alpha=a)
        d = ImageDraw.Draw(im)

        # Le doigt se retire vers la gauche
        recul = entre(t, T_RUBAN, T_RUBAN + 0.7)
        if recul < 1.0:
            pointe = (PAROI_X1 + 2) - 460 * recul
            d.rounded_rectangle([-260, TROU_CY - 44, pointe, TROU_CY + 44],
                                radius=44, fill=PEAU + (255,))

    # --- Phase 3 : epoxy + gaze -------------------------------------------
    if t >= T_EPOXY:
        p = entre(t, T_EPOXY, T_EPOXY + 0.5)
        a = int(255 * p)
        marge = 96 * p
        boite = [PAROI_X0 - marge, TROU_CY - 74, PAROI_X1 + marge, TROU_CY + 74]
        hachures = []
        for k in range(-120, 340, 15):
            # deux jeux de hachures croisees : la trame de la gaze
            hachures.append((PAROI_X0 - marge + k, TROU_CY - 74,
                             PAROI_X0 - marge + k + 74, TROU_CY + 74, (168, 178, 190), 2))
            hachures.append((PAROI_X0 - marge + k, TROU_CY + 74,
                             PAROI_X0 - marge + k + 74, TROU_CY - 74, (168, 178, 190), 2))
        im = plaque(im, boite, 24, (226, 232, 238), hachures,
                    contour=(255, 255, 255), alpha=a)
        d = ImageDraw.Draw(im)

    im = zoom(im, 1.02 + 0.03 * (t / duree))
    return etiquettes(im, "INTÉRIEUR", "VIDE")


# ----------------------------------------------------------------------------
# 5. Clip 3 — « un trou de la taille d'une pointe de stylo »  (2,24 s)
# ----------------------------------------------------------------------------

DUREE_POINTE = 4.72   # couvre tout le bloc 5 (voix 4,17 s + pause)


def image_pointe(t, duree):
    im = base().copy()
    im = halo(im, 0.75, PAROI_X0 - 24, TROU_CY, rayon=96)
    d = ImageDraw.Draw(im)
    # Jet volontairement court : la pointe de stylo doit rester lisible a
    # droite, sans que les particules ne la traversent.
    flux_air(d, t, 0.75, PAROI_X1 + 6, portee=115.0, nb=20)

    # La pointe de stylo approche du trou : c'est la comparaison d'echelle.
    # Elle s'arrete NETTEMENT a droite du jet, sans jamais toucher la paroi,
    # sinon le plan se lit comme « le stylo bouche le trou ».
    p = entre(t, 0.15, 3.10)
    pointe_x = PAROI_X1 + 250 - 120 * p        # de 835 a 715 px

    demi = 17                                   # demi-diametre de la pointe
    cone = 78
    # cone de la pointe, en metal clair pour se detacher du vide
    d.polygon([(pointe_x, TROU_CY),
               (pointe_x + cone, TROU_CY - demi),
               (pointe_x + cone, TROU_CY + demi)],
              fill=(214, 220, 228, 255))
    # collerette metallique puis corps du stylo
    d.rectangle([pointe_x + cone, TROU_CY - demi - 6,
                 pointe_x + cone + 26, TROU_CY + demi + 6],
                fill=(132, 142, 156, 255))
    d.rectangle([pointe_x + cone + 26, TROU_CY - demi - 2,
                 L + 40, TROU_CY + demi + 2],
                fill=(48, 56, 68, 255))
    # reflet sur le corps : sans lui, le stylo se confond avec le fond
    d.rectangle([pointe_x + cone + 26, TROU_CY - demi + 2,
                 L + 40, TROU_CY - demi + 6],
                fill=(96, 108, 124, 255))

    im = zoom(im, 1.00 + 0.05 * (t / duree))
    im = etiquettes(im, "INTÉRIEUR", "VIDE")
    d = ImageDraw.Draw(im)
    f = police("Inter-Variable.ttf", 24, "Medium")
    a = int(235 * entre(t, 2.60, 3.40))
    if a > 0:
        d.text((pointe_x + 40, TROU_CY + 46), "pointe de stylo",
               font=f, fill=GRIS + (a,))
    return im


# ----------------------------------------------------------------------------
# 6. Encodage
# ----------------------------------------------------------------------------

def rendre(nom, duree, fonction):
    """Dessine chaque image et l'envoie directement a FFmpeg par stdin."""
    out = os.path.join(SORTIE, nom + ".mp4")
    cmd = [FFMPEG, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(FPS),
           "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(duree * FPS))
    for k in range(n):
        proc.stdin.write(fonction(k / FPS, duree).convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg a echoue pour " + nom)
    return out


def apercus():
    """Planche de 4 images par clip, pour verification visuelle rapide."""
    for nom, duree in (("schema_trou", DUREE_TROU),
                       ("schema_rustines", DUREE_RUSTINES),
                       ("schema_pointe", DUREE_POINTE)):
        clip = os.path.join(SORTIE, nom + ".mp4")
        if not os.path.exists(clip):
            continue
        images = []
        for frac in (0.10, 0.38, 0.66, 0.92):
            tmp = os.path.join(APERCU, f"_{nom}_{int(frac*100)}.png")
            subprocess.run([FFMPEG, "-y", "-v", "error", "-ss",
                            f"{duree*frac:.3f}", "-i", clip, "-frames:v", "1", tmp],
                           check=True)
            images.append(Image.open(tmp).convert("RGB"))

        petit = [(im.resize((432, 324), Image.LANCZOS)) for im in images]
        planche = Image.new("RGB", (432 * 2 + 24, 324 * 2 + 24), (24, 28, 34))
        for i, im in enumerate(petit):
            planche.paste(im, ((i % 2) * (432 + 24) + 8, (i // 2) * (324 + 24) + 8))
        chemin = os.path.join(APERCU, nom + "_apercu.png")
        planche.save(chemin)
        for im in images:
            im.close()
        print("  apercu :", chemin)


def main():
    print("Generation des schemas animes")
    rendre("schema_trou", DUREE_TROU, image_trou)
    print("  schema_trou      %.2f s" % DUREE_TROU)
    rendre("schema_rustines", DUREE_RUSTINES, image_rustines)
    print("  schema_rustines  %.2f s" % DUREE_RUSTINES)
    rendre("schema_pointe", DUREE_POINTE, image_pointe)
    print("  schema_pointe    %.2f s" % DUREE_POINTE)
    apercus()
    print("Termine ->", SORTIE)


if __name__ == "__main__":
    main()
