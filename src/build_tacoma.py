# -*- coding: utf-8 -*-
"""
build_tacoma.py — Fabrique la vidéo « Tacoma Narrows » (v1).

Principe général :
  1. On découpe le film d'époque en plans courts : c'est le rythme qui rend la
     vidéo « dynamique », bien plus que le contenu des images.
  2. Chaque plan est rendu en 1080x1920 :
        - fond  = la même image, agrandie, floutée et assombrie
        - avant = la vidéo d'origine, pleine largeur (1080 px), centrée
  3. Les plans sont collés bout à bout (mêmes paramètres => copie de flux).
  4. Par-dessus, on incruste les textes (PNG générés par Pillow) avec des
     fenêtres d'apparition calées sur les blocs de voix off.
  5. On ajoute la bande son (voix off + silences) et on exporte.

Pourquoi Pillow pour le texte et pas drawtext de FFmpeg ?
  Parce que drawtext sur Windows impose un échappement de chemins pénible, et
  Pillow gère finement la graisse variable, le contour et l'ombre portée.
"""

import os
import subprocess
import wave
import sys
from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------
# 0. Chemins et constantes
# ----------------------------------------------------------------------------

RACINE = r"C:\Users\L15\Studio"
SRC = os.path.join(RACINE, r"01-sources\archive\tacoma\CEP176_tacoma_collapse.mpg")
VOIX = os.path.join(RACINE, r"02-projets\001_tacoma\voix")
BUILD = os.path.join(RACINE, r"06-travail\tacoma_build")
EXPORT = os.path.join(RACINE, r"03-exports")
POLICES = os.path.join(RACINE, r"05-templates\fonts")

FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")

L, H = 1080, 1920              # taille finale (vertical TikTok)
FPS = 60                       # images par seconde à l'export
H_AVANT = 810                  # hauteur de la vidéo source (4:3 sur 1080 px de large)
Y_AVANT = (H - H_AVANT) // 2   # = 555, centrage vertical

# Palette de la charte
NOIR = (11, 15, 20)
ROUGE = (255, 59, 48)
CYAN = (34, 211, 238)
BLANC = (245, 247, 250)
GRIS = (150, 160, 172)

os.makedirs(BUILD, exist_ok=True)
os.makedirs(EXPORT, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. Découpage
#    (timecodes vérifiés image par image dans le film source)
# ----------------------------------------------------------------------------

PLANS = [
    # Bloc 1 — accroche : piéton sur le tablier incliné, puis torsion extrême
    (104.0, 2.60, 1),
    (107.6, 2.67, 1),
    # Bloc 2 — contexte : vue d'ensemble, voitures, panoramique de la vallée
    (0.0,   3.90, 2),
    (42.0,  3.90, 2),
    (46.0,  3.88, 2),
    # Bloc 3 — montée : la foule, puis le tablier qui se tord
    (48.0,  3.40, 3),
    (52.5,  3.40, 3),
    (56.0,  3.40, 3),
    (59.6,  3.52, 3),
    # Bloc 4 — choc : l'effondrement
    (108.0, 2.80, 4),
    (112.0, 2.90, 4),
    (115.0, 2.90, 4),
    (118.0, 2.79, 4),
    # Bloc 5 — chute : l'eau, puis image figée sous le texte final
    # Attention : le film source devient NOIR après 124,5 s. On s'arrête donc à 124 s,
    # sinon l'image figée clone du noir (erreur constatée sur la v1).
    (119.0, 5.00, 5),
]
GEL_FINAL = 7.58   # secondes d'image figée à la fin

# Durées de la voix off (mesurées) + respiration
VO_DUREES = {1: 4.92, 2: 11.33, 3: 13.37, 4: 11.04, 5: 11.78}
PAUSE = 0.35
QUEUE = 0.80

BLOC_DUREE = {b: VO_DUREES[b] + (QUEUE if b == 5 else PAUSE) for b in VO_DUREES}
DUREE_TOTALE = sum(BLOC_DUREE.values())

BLOC_DEBUT, _t = {}, 0.0
for _b in sorted(BLOC_DUREE):
    BLOC_DEBUT[_b] = _t
    _t += BLOC_DUREE[_b]


def log(msg):
    print(msg, flush=True)


# ----------------------------------------------------------------------------
# 2. Polices variables
# ----------------------------------------------------------------------------

def police(nom_fichier, taille, graisse):
    """Charge une police variable et sélectionne la graisse voulue."""
    f = ImageFont.truetype(os.path.join(POLICES, nom_fichier), taille)
    try:
        f.set_variation_by_name(graisse)
    except Exception:
        pass
    return f


def texte_centre(d, txt, police_obj, y, couleur, contour=7):
    """Texte centré, avec ombre portée et contour noir (lisibilité garantie)."""
    d.text((L // 2, y + 8), txt, font=police_obj, anchor="mm",
           fill=(0, 0, 0, 170), stroke_width=contour, stroke_fill=(0, 0, 0, 170))
    d.text((L // 2, y), txt, font=police_obj, anchor="mm",
           fill=couleur, stroke_width=contour, stroke_fill=(0, 0, 0, 230))


# ----------------------------------------------------------------------------
# 3. Calques de texte (PNG transparents 1080x1920)
# ----------------------------------------------------------------------------

def calque(nom, dessiner):
    img = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    dessiner(ImageDraw.Draw(img))
    chemin = os.path.join(BUILD, nom + ".png")
    img.save(chemin)
    return chemin


def t_bloc1(d):
    texte_centre(d, "TACOMA NARROWS", police("Inter-Variable.ttf", 52, "SemiBold"),
                 170, CYAN, contour=6)
    texte_centre(d, "4 MOIS", police("Montserrat-Variable.ttf", 210, "Black"),
                 1500, ROUGE, contour=10)
    texte_centre(d, "TROISIÈME PLUS LONG PONT DU MONDE", police("Inter-Variable.ttf", 38, "Medium"),
                 1665, BLANC, contour=5)


def t_bloc2(d):
    texte_centre(d, "1940", police("Montserrat-Variable.ttf", 190, "Black"),
                 1470, CYAN, contour=10)
    texte_centre(d, "1 800 MÈTRES  ·  UNE SEULE TRAVÉE",
                 police("Inter-Variable.ttf", 42, "SemiBold"), 1660, BLANC, contour=6)


def t_bloc3(d):
    texte_centre(d, "« GERTIE LA GALOPANTE »", police("Inter-Variable.ttf", 44, "Medium"),
                 170, BLANC, contour=6)
    texte_centre(d, "TORSION", police("Montserrat-Variable.ttf", 170, "Black"),
                 1520, ROUGE, contour=10)


def t_bloc4(d):
    texte_centre(d, "68 KM/H", police("Montserrat-Variable.ttf", 185, "Black"),
                 1460, ROUGE, contour=10)
    texte_centre(d, "UNE SIMPLE BRISE", police("Inter-Variable.ttf", 48, "SemiBold"),
                 1650, BLANC, contour=6)


def t_bloc5(d):
    texte_centre(d, "LA LEÇON", police("Montserrat-Variable.ttf", 92, "ExtraBold"),
                 1400, BLANC, contour=8)
    texte_centre(d, "DE TACOMA", police("Montserrat-Variable.ttf", 92, "ExtraBold"),
                 1502, ROUGE, contour=8)
    texte_centre(d, "Internet Archive — domaine public",
                 police("Inter-Variable.ttf", 30, "Regular"), 1330, GRIS, contour=4)


def t_compteur(d):
    """Badge « 01/03 » : élément de marque récurrent du compte."""
    x0, y0, x1, y1 = 56, 64, 306, 142
    d.rounded_rectangle([x0, y0, x1, y1], radius=39, fill=(255, 59, 48, 235))
    f = police("Montserrat-Variable.ttf", 46, "Bold")
    d.text(((x0 + x1) // 2 + 12, (y0 + y1) // 2 + 2), "01/03", font=f,
           anchor="mm", fill=BLANC)
    # petit triangle d'alerte dessiné à la main (aucun emoji : rendu identique partout)
    d.polygon([(x0 + 36, y0 + 22), (x0 + 66, y0 + 22), (x0 + 51, y0 + 56)], fill=BLANC)


# ----------------------------------------------------------------------------
# 4. Rendu d'un plan
# ----------------------------------------------------------------------------

def rendre_plan(index, debut, duree, gel=0.0):
    sortie = os.path.join(BUILD, f"plan_{index:02d}.mp4")
    # Cache : si le plan existe déjà on le réutilise (supprimer le fichier pour forcer).
    if os.path.exists(sortie):
        return sortie

    filtres = (
        "[0:v]split=2[a][b];"
        # fond : miniaturisation -> flou (rapide) -> réagrandissement -> assombri
        "[a]scale=270:480,boxblur=14:2,scale=1080:1920:flags=bilinear,"
        "eq=brightness=-0.28:saturation=0.15[bg];"
        # avant : la vidéo d'origine à pleine largeur
        "[b]scale=1080:810:flags=lanczos[fg];"
        "[bg][fg]overlay=0:555[o];"
        f"[o]fps={FPS},format=yuv420p"
    )
    if gel > 0:
        filtres += f",tpad=stop_mode=clone:stop_duration={gel}"
    filtres += "[v]"

    cmd = [FFMPEG, "-y", "-v", "error",
           "-ss", f"{debut:.3f}", "-t", f"{duree:.3f}", "-i", SRC,
           "-filter_complex", filtres, "-map", "[v]", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", sortie]

    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR ffmpeg plan %d :\n%s" % (index, r.stderr[-2000:]))
        sys.exit(1)
    return sortie


# ----------------------------------------------------------------------------
# 5. Bande son
# ----------------------------------------------------------------------------

NOMS_BLOCS = {1: "b1_hook", 2: "b2_contexte", 3: "b3_montee", 4: "b4_choc", 5: "b5_chute"}


def construire_audio():
    wavs = []
    for b in sorted(VO_DUREES):
        mp3 = os.path.join(VOIX, NOMS_BLOCS[b] + ".mp3")
        w = os.path.join(BUILD, f"voix_{b}.wav")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", mp3,
                        "-ac", "1", "-ar", "48000", w], check=True)
        wavs.append((b, w))

    sortie = os.path.join(BUILD, "audio.wav")
    with wave.open(sortie, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        for b, w in wavs:
            with wave.open(w, "rb") as src:
                out.writeframes(src.readframes(src.getnframes()))
            n = int((QUEUE if b == 5 else PAUSE) * 48000)
            out.writeframes(b"\x00\x00" * n)   # silence de respiration
    return sortie


# ----------------------------------------------------------------------------
# 6. Assemblage final
# ----------------------------------------------------------------------------

def main():
    log(f"Durée totale prévue : {DUREE_TOTALE:.2f} s")

    # 6.1 — rendu des plans
    fichiers = []
    for i, (debut, duree, _bloc) in enumerate(PLANS, start=1):
        gel = GEL_FINAL if i == len(PLANS) else 0.0
        fichiers.append(rendre_plan(i, debut, duree, gel))
        log(f"  plan {i:02d}  source {debut:6.1f}s  durée {duree:.2f}s")
    log(f"  -> {len(fichiers)} plans rendus")

    # 6.2 — concaténation
    liste = os.path.join(BUILD, "liste.txt")
    with open(liste, "w", encoding="utf-8") as f:
        for p in fichiers:
            f.write("file '%s'\n" % p.replace("\\", "/"))
    base = os.path.join(BUILD, "base.mp4")
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", liste, "-c", "copy", base],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR concat :\n" + r.stderr[-2000:])
        sys.exit(1)
    log("  base assemblée")

    # 6.3 — calques de texte
    calques = [calque("t1", t_bloc1), calque("t2", t_bloc2), calque("t3", t_bloc3),
               calque("t4", t_bloc4), calque("t5", t_bloc5)]
    compteur = calque("compteur", t_compteur)
    log("  calques générés")

    # 6.4 — audio
    audio = construire_audio()
    log("  audio assemblé")

    # 6.5 — composition finale
    # Entrées : 0 = base, 1..5 = textes, 6 = compteur, 7 = audio
    cmd = [FFMPEG, "-y", "-v", "error", "-i", base]
    for c in calques:
        cmd += ["-i", c]
    cmd += ["-i", compteur, "-i", audio]

    # Chaîne de filtres : chaque calque est incrusté sur la sortie précédente,
    # pendant une fenêtre de temps correspondant à son bloc de voix.
    f = ["[0:v]null[prev];"]
    for n in range(1, 6):
        d0 = BLOC_DEBUT[n]
        d1 = d0 + BLOC_DUREE[n]
        # PAS de fondu alpha ici : un PNG est une image unique, le fondu la rendrait
        # définitivement transparente. On incruste franchement (style TikTok).
        f.append(f"[{n}:v]format=rgba[t{n}];")
        f.append(f"[prev][t{n}]overlay=0:0:enable='between(t,{d0:.3f},{d1:.3f})'[o{n}];")
        f.append(f"[o{n}]null[prev];")

    # Compteur « 01/03 » : présent du début à la fin
    f.append("[6:v]format=rgba[tc];")
    f.append("[prev][tc]overlay=0:0:enable='gte(t,1.20)'[vcount];")

    # Normalisation du son à -14 LUFS (norme TikTok / YouTube) puis fondu au noir
    f.append("[7:a]loudnorm=I=-14:TP=-1.5:LRA=11[aout];")
    f.append(f"[vcount]fade=t=out:st={DUREE_TOTALE - 0.70:.3f}:d=0.70[vf]")

    cmd += ["-filter_complex", "".join(f),
            "-map", "[vf]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart",
            os.path.join(EXPORT, "001_tacoma_v2.mp4")]

    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR composition finale :\n" + r.stderr[-3000:])
        sys.exit(1)
    log("  EXPORT TERMINE -> " + os.path.join(EXPORT, "001_tacoma_v1.mp4"))


if __name__ == "__main__":
    main()
