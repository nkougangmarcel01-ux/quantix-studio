# -*- coding: utf-8 -*-
r"""
build_iss.py — Episode 002 : la fuite de l'ISS (Soyouz MS-09, aout 2018).

Ce script reprend le moteur de Tacoma (fond flou + bande video 1080x810 +
textes dans les bandes) et y ajoute deux nouveautes :

  1. des plans PHOTO avec effet Ken Burns (zoom et panoramique lents), parce
     qu'aucune video NASA ne montre le trou de 2 mm ;
  2. un moteur de plans unifie : chaque plan declare son type (« img » ou
     « vid »), sa source, sa duree et son mouvement.

Chaine de fabrication :
  plan -> 1080x1920 (fond flou + bande nette) -> concat -> textes + SFX + voix

Duree totale : 42,74 s (voix 38,72 s + pauses).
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
ASSETS = os.path.join(RACINE, r"02-projets\002_iss\assets")
IMAGES = os.path.join(ASSETS, "images")
VOIX = os.path.join(RACINE, r"02-projets\002_iss\voix_v3")
BUILD = os.path.join(RACINE, r"06-travail\iss_build_v3")
EXPORT = os.path.join(RACINE, r"03-exports")
POLICES = os.path.join(RACINE, r"05-templates\fonts")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")

L, H = 1080, 1920
FPS = 60
Y_BANDE = 555          # haut de la bande nette (hauteur 810)

ROUGE = (255, 59, 48)
CYAN = (34, 211, 238)
BLANC = (245, 247, 250)
GRIS = (150, 160, 172)

os.makedirs(BUILD, exist_ok=True)
os.makedirs(EXPORT, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. Donnees de montage
# ----------------------------------------------------------------------------

# Durees de voix mesurees apres compression des silences (secondes)
VO = {1: 4.54, 2: 8.33, 3: 7.90, 4: 5.64, 5: 4.17, 6: 8.16}
FICHIERS_VO = {1: "b1_hook_t.mp3", 2: "b2_contexte_t.mp3", 3: "b3_montee_t.mp3",
               4: "b4a_t.mp3", 5: "b4b_t.mp3", 6: "b5_chute_t.mp3"}

# Silence ajoute APRES chaque bloc : le bloc 4 porte la pause dramatique
GAP = {1: 0.35, 2: 0.35, 3: 0.45, 4: 0.70, 5: 0.55, 6: 0.60}
DUREE_BLOC = {b: VO[b] + GAP[b] for b in VO}
DUREE_TOTALE = sum(DUREE_BLOC.values())

DEBUT, _t = {}, 0.0
for _b in sorted(DUREE_BLOC):
    DEBUT[_b] = _t
    _t += DUREE_BLOC[_b]

# Plan de montage.
#   type    : "img" (photo + Ken Burns) ou "vid" (extrait video)
#   src     : nom du fichier dans assets\
#   deb     : timecode de depart dans la source (video seulement)
#   dur     : duree du plan
#   bloc    : bloc de voix associe
#   z0/z1   : zoom de depart / d'arrivee (img)
#   pan     : 0 = fixe, sinon amplitude horizontale (img)
SHOTS = [
    # --- bloc 1 : le hook (2 phrases -> 2 images)
    dict(type="img", src="images/detecteur_fuite.jpg", deb=0, dur=2.26, bloc=1,
         z0=1.00, z1=1.12, pan=0.0),
    dict(type="img", src="images/detecteur_fuite_2.jpg", deb=0, dur=2.63, bloc=1,
         z0=1.12, z1=1.00, pan=0.0),
    # --- bloc 2 : la Terre (plan 1 = « 29 aout », etc.)
    dict(type="vid", src="iss_earth_views.mp4", deb=20.0, dur=1.79, bloc=2),
    dict(type="img", src="images/iss_exterieur_flyaround.jpg", deb=0, dur=2.94, bloc=2,
         z0=1.08, z1=1.08, pan=0.9),
    dict(type="vid", src="iss_earth_views.mp4", deb=40.0, dur=1.42, bloc=2),
    dict(type="vid", src="iss_earth_views.mp4", deb=88.0, dur=2.53, bloc=2),
    # --- bloc 3 : le Soyouz (3 phrases, panoramique continu puis resserre)
    dict(type="img", src="images/soyuz_amarre_iss.jpg", deb=0, dur=1.68, bloc=3,
         z0=1.04, z1=1.08, pan=0.7),
    dict(type="img", src="images/soyuz_amarre_iss.jpg", deb=0, dur=1.80, bloc=3,
         z0=1.08, z1=1.14, pan=-0.6),
    dict(type="img", src="images/soyuz_amarre_iss.jpg", deb=0, dur=1.70, bloc=3,
         z0=1.14, z1=1.22, pan=0.0),
    # --- bloc 3, fin : le trou de 2 mm — schema anime (remplace la photo)
    dict(type="anim", src="schemas/schema_trou.mp4", deb=0, dur=3.17, bloc=3),
    # --- bloc 4 : les trois rustines, en UN seul plan continu
    dict(type="anim", src="schemas/schema_rustines.mp4", deb=0, dur=6.34, bloc=4),
    # --- bloc 5 : le trou compare a une pointe de stylo
    dict(type="anim", src="schemas/schema_pointe.mp4", deb=0, dur=4.72, bloc=5),
    # --- bloc 6 : retour au sol, puis la Terre (fin sur image figee)
    dict(type="img", src="images/soyuz_ms09_atterrissage.jpg", deb=0, dur=3.92, bloc=6,
         z0=1.14, z1=1.00, pan=0.0),
    dict(type="vid", src="iss_earth_views.mp4", deb=150.0, dur=1.55, bloc=6),
    dict(type="vid", src="iss_earth_views.mp4", deb=170.0, dur=2.39, bloc=6),
]
GEL_FINAL = 0.90       # image figee a la fin du dernier plan

T_FIN_B3 = DEBUT[4]    # bascule vers les rustines
T_FIN_B4 = DEBUT[5]    # « l'air continue de sortir »


def log(m):
    print(m, flush=True)


# ----------------------------------------------------------------------------
# 2. Polices et calques de texte
# ----------------------------------------------------------------------------

def police(nom, taille, graisse):
    f = ImageFont.truetype(os.path.join(POLICES, nom), taille)
    try:
        f.set_variation_by_name(graisse)
    except Exception:
        pass
    return f


def centre(d, txt, fnt, y, couleur, contour=8):
    """Texte centre horizontalement, avec une ombre portee pour la lisibilite."""
    d.text((L // 2, y + 8), txt, font=fnt, anchor="mm",
           fill=(0, 0, 0, 180), stroke_width=contour, stroke_fill=(0, 0, 0, 180))
    d.text((L // 2, y), txt, font=fnt, anchor="mm",
           fill=couleur, stroke_width=contour, stroke_fill=(0, 0, 0, 235))


def calque(nom, dessiner):
    img = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    dessiner(ImageDraw.Draw(img))
    p = os.path.join(BUILD, nom + ".png")
    img.save(p)
    return p


def t1a(d):
    # Premier carton : l'altitude, en cyan
    centre(d, "400 KM", police("Montserrat-Variable.ttf", 200, "Black"), 1450, CYAN, 10)
    centre(d, "AU-DESSUS DE LA TERRE",
           police("Inter-Variable.ttf", 40, "SemiBold"), 1600, BLANC, 6)


def t1b(d):
    # Second carton : le mot qui declenche la peur
    centre(d, "FUITE", police("Montserrat-Variable.ttf", 210, "Black"), 1450, ROUGE, 12)
    centre(d, "L'AIR COMMENCE A PARTIR",
           police("Inter-Variable.ttf", 38, "Medium"), 1600, BLANC, 6)


def t2a(d):
    centre(d, "29 AOUT 2018", police("Montserrat-Variable.ttf", 110, "Black"), 1450, CYAN, 9)


def t2b(d):
    centre(d, "6 PERSONNES", police("Montserrat-Variable.ttf", 130, "Black"), 1430, BLANC, 9)
    centre(d, "A BORD", police("Montserrat-Variable.ttf", 130, "Black"), 1550, CYAN, 9)


def t3a(d):
    centre(d, "SOYOUZ", police("Montserrat-Variable.ttf", 175, "Black"), 1450, CYAN, 10)
    centre(d, "UN VAISSEAU AMARRE, PAS LA STATION",
           police("Inter-Variable.ttf", 36, "Medium"), 1600, BLANC, 5)


def t3b(d):
    centre(d, "2 MM", police("Montserrat-Variable.ttf", 230, "Black"), 1430, ROUGE, 12)
    centre(d, "DANS LE MODULE ORBITAL",
           police("Inter-Variable.ttf", 42, "SemiBold"), 1610, BLANC, 6)


def t4a(d):
    centre(d, "DOIGT", police("Montserrat-Variable.ttf", 190, "Black"), 1500, BLANC, 11)


def t4b(d):
    centre(d, "RUBAN", police("Montserrat-Variable.ttf", 190, "Black"), 1500, CYAN, 11)


def t4c(d):
    centre(d, "EPOXY", police("Montserrat-Variable.ttf", 190, "Black"), 1500, ROUGE, 11)


def t5(d):
    centre(d, "L'AIR CONTINUE", police("Montserrat-Variable.ttf", 96, "Black"), 1400, BLANC, 9)
    centre(d, "DE SORTIR", police("Montserrat-Variable.ttf", 96, "Black"), 1510, ROUGE, 9)
    centre(d, "TROU DE 2 MM", police("Inter-Variable.ttf", 40, "SemiBold"), 1620, GRIS, 5)


def t5b(d):
    # Pendant l'enquete : le trou vient de l'usine
    centre(d, "UN TROU PERCE", police("Montserrat-Variable.ttf", 92, "Black"), 1430, BLANC, 9)
    centre(d, "A L'USINE", police("Montserrat-Variable.ttf", 92, "Black"), 1540, CYAN, 9)


def t6a(d):
    centre(d, "DEFAUT DE", police("Montserrat-Variable.ttf", 118, "Black"), 1450, BLANC, 9)
    centre(d, "FABRICATION", police("Montserrat-Variable.ttf", 118, "Black"), 1565, ROUGE, 9)


def t6b(d):
    centre(d, "DANS L'ESPACE", police("Montserrat-Variable.ttf", 92, "ExtraBold"), 1400, BLANC, 8)
    centre(d, "PAS DE DEUXIEME CHANCE",
           police("Montserrat-Variable.ttf", 68, "ExtraBold"), 1505, ROUGE, 7)
    centre(d, "Photos et videos : NASA — domaine public",
           police("Inter-Variable.ttf", 27, "Regular"), 1600, GRIS, 4)


def t_compteur(d):
    x0, y0, x1, y1 = 56, 64, 306, 142
    d.rounded_rectangle([x0, y0, x1, y1], radius=39, fill=(255, 59, 48, 235))
    d.text(((x0 + x1) // 2 + 12, (y0 + y1) // 2 + 2), "02/03",
           font=police("Montserrat-Variable.ttf", 46, "Bold"), anchor="mm", fill=BLANC)
    d.polygon([(x0 + 36, y0 + 22), (x0 + 66, y0 + 22), (x0 + 51, y0 + 56)], fill=BLANC)


# ----------------------------------------------------------------------------
# 3. Rendu d'un plan
# ----------------------------------------------------------------------------

def _fond_flou(entree):
    """Chaine commune : fond agrandi, flou et assombri, sur 1080x1920."""
    return (
        f"[{entree}]scale=270:480:force_original_aspect_ratio=increase,"
        "crop=270:480,boxblur=14:2,scale=1080:1920:flags=bilinear,"
        "eq=brightness=-0.30:saturation=0.12[bg];"
    )


def rendre_image(i, chemin, duree, z0, z1, pan):
    """Plan photo avec Ken Burns (zoom lent + panoramique optionnel)."""
    out = os.path.join(BUILD, f"plan_{i:02d}.mp4")
    if os.path.exists(out):
        return out
    n = max(2, int(round(duree * FPS)))
    dz = z1 - z0
    # zoompan : « on » = numero de l'image de sortie, donc la progression est
    # lineaire et sans min()/max() (leurs virgules casseraient le parseur).
    x = f"({0.5 - pan / 2:.4f}+{pan:.4f}*on/{n})*(iw-iw/zoom)" if pan else "(iw-iw/zoom)/2"
    filt = (
        "[0:v]split=2[bgv][fgv];"
        + _fond_flou("bgv")
        + "[fgv]scale=1620:1215:force_original_aspect_ratio=increase,"
          "crop=1620:1215,"
          f"zoompan=z='{z0}+{dz}*on/{n}':x='{x}':y='(ih-ih/zoom)/2':"
          f"d=1:s={L}x810:fps={FPS},setsar=1,format=yuv420p[fg];"
        + f"[bg][fg]overlay=0:{Y_BANDE}[o]"
    )
    cmd = [FFMPEG, "-y", "-v", "error",
           "-loop", "1", "-framerate", str(FPS), "-t", f"{duree:.3f}", "-i", chemin,
           "-filter_complex", filt, "-map", "[o]", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS), out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR image %d:\n%s" % (i, r.stderr[-1500:]))
        sys.exit(1)
    return out


def rendre_video(i, chemin, debut, duree):
    """Plan video : recadre large, legerement reaccentue (sources 640x360)."""
    out = os.path.join(BUILD, f"plan_{i:02d}.mp4")
    if os.path.exists(out):
        return out
    filt = (
        "[0:v]split=2[bgv][fgv];"
        + _fond_flou("bgv")
        + "[fgv]scale=1080:810:force_original_aspect_ratio=increase,"
          "crop=1080:810,unsharp=5:5:0.7:5:5:0.0,"
          f"fps={FPS},setsar=1,format=yuv420p[fg];"
        + f"[bg][fg]overlay=0:{Y_BANDE}[o]"
    )
    cmd = [FFMPEG, "-y", "-v", "error", "-ss", f"{debut:.3f}", "-t", f"{duree:.3f}",
           "-i", chemin, "-filter_complex", filt, "-map", "[o]", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS), out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR video %d:\n%s" % (i, r.stderr[-1500:]))
        sys.exit(1)
    return out


def rendre_anim(i, chemin, duree):
    """
    Plan « schema anime » : le clip est deja dessine en 1080x810.

    Le fond flou ne peut pas venir du schema lui-meme : il est presque noir,
    et le flou ne produirait qu'un grand vide. On prend donc une photo de
    l'ISS floutee et assombrie, ce qui garde l'unite visuelle avec les autres
    plans et evite la bande noire en haut de l'image.
    """
    out = os.path.join(BUILD, f"plan_{i:02d}.mp4")
    if os.path.exists(out):
        return out
    fond = os.path.join(IMAGES, "soyuz_amarre_iss.jpg")
    filt = (
        "[1:v]scale=270:480:force_original_aspect_ratio=increase,"
        "crop=270:480,boxblur=14:2,scale=1080:1920:flags=bilinear,"
        "eq=brightness=-0.42:saturation=0.10[bg];"
        f"[0:v]fps={FPS},setsar=1,format=yuv420p[fg];"
        f"[bg][fg]overlay=0:{Y_BANDE}[o]"
    )
    cmd = [FFMPEG, "-y", "-v", "error",
           "-t", f"{duree:.3f}", "-i", chemin,
           "-loop", "1", "-framerate", str(FPS), "-t", f"{duree:.3f}", "-i", fond,
           "-filter_complex", filt, "-map", "[o]", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS), out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR schema %d:\n%s" % (i, r.stderr[-1500:]))
        sys.exit(1)
    return out


def rendre_plan(i, shot):
    if shot["type"] == "img":
        chemin = os.path.join(ASSETS, shot["src"].replace("/", os.sep))
        return rendre_image(i, chemin, shot["dur"], shot["z0"], shot["z1"], shot["pan"])
    chemin = os.path.join(ASSETS, shot["src"].replace("/", os.sep))
    if shot["type"] == "anim":
        return rendre_anim(i, chemin, shot["dur"])
    return rendre_video(i, chemin, shot["deb"], shot["dur"])


# ----------------------------------------------------------------------------
# 4. Effets sonores
# ----------------------------------------------------------------------------

def fabriquer_sfx():
    boom = os.path.join(BUILD, "sfx_boom.wav")
    whoosh = os.path.join(BUILD, "sfx_whoosh.wav")
    hiss = os.path.join(BUILD, "sfx_hiss.wav")
    musique = os.path.join(BUILD, "sfx_musique.wav")

    if not os.path.exists(musique):
        # Nappe spatiale : accord de quinte (55 + 82,41 + 110 Hz) tenu, avec
        # un tres leger battement (deux sinus proches) et un echo long qui
        # simule la reverberation d'un volume immense. Aucun echantillon
        # externe : tout est calcule, donc libre de droits.
        nappe = ("0.10*sin(2*PI*55*t)+0.07*sin(2*PI*82.41*t)"
                 "+0.055*sin(2*PI*110.3*t)+0.03*sin(2*PI*164.81*t)"
                 "+0.02*sin(2*PI*55.4*t)")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        f"aevalsrc='{nappe}':d=45:s=48000",
                        "-af", "tremolo=f=0.12:d=0.35,"
                               "aecho=0.8:0.9:280:0.45,"
                               "lowpass=f=1200,"
                               "afade=t=in:d=3.5,afade=t=out:st=40:d=5",
                        musique], check=True)

    if not os.path.exists(boom):
        # impact : sinus qui descend de 90 a 35 Hz + une pointe de bruit
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "aevalsrc='0.9*sin(2*PI*(90-45*t)*t)*exp(-3.5*t)':d=1.2:s=48000",
                        "-f", "lavfi", "-i", "anoisesrc=d=0.25:c=white:a=0.5",
                        "-filter_complex",
                        "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,"
                        "lowpass=f=900,afade=t=out:st=0.7:d=0.5", boom], check=True)

    if not os.path.exists(whoosh):
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anoisesrc=d=0.6:c=white:a=0.5",
                        "-af", "bandpass=f=900:width_type=o:w=1.2,"
                               "afade=t=in:d=0.35,afade=t=out:st=0.35:d=0.25,"
                               "volume=0.9", whoosh], check=True)

    if not os.path.exists(hiss):
        # « sifflement » de l'air qui s'echappe : bruit blanc passe-haut,
        # module par un tremolo tres lent pour eviter l'effet « statique ».
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anoisesrc=d=12:c=pink:r=48000:a=0.35",
                        "-af", "highpass=f=1200,lowpass=f=6500,"
                               "tremolo=f=0.18:d=0.5,"
                               "afade=t=in:d=1.2,afade=t=out:st=10:d=2",
                        hiss], check=True)
    return boom, whoosh, hiss, musique


# ----------------------------------------------------------------------------
# 5. Bande son : on empile les blocs de voix avec leurs pauses
# ----------------------------------------------------------------------------

def construire_audio():
    sortie = os.path.join(BUILD, "audio.wav")
    with wave.open(sortie, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        for b in sorted(VO):
            w = os.path.join(BUILD, f"voix_{b}.wav")
            subprocess.run([FFMPEG, "-y", "-v", "error", "-i",
                            os.path.join(VOIX, FICHIERS_VO[b]),
                            "-ac", "1", "-ar", "48000", w], check=True)
            with wave.open(w, "rb") as s:
                out.writeframes(s.readframes(s.getnframes()))
            out.writeframes(b"\x00\x00" * int(GAP[b] * 48000))
    return sortie


# ----------------------------------------------------------------------------
# 6. Assemblage final
# ----------------------------------------------------------------------------

def main():
    log(f"Duree totale : {DUREE_TOTALE:.2f} s")

    plans = []
    for i, shot in enumerate(SHOTS, start=1):
        plans.append(rendre_plan(i, shot))
        log(f"  plan {i:02d}  {shot['type']}  {os.path.basename(shot['src']):<32}"
            f"{shot['dur']:.2f}s  bloc {shot['bloc']}")
    log(f"  -> {len(plans)} plans")

    # Le dernier plan est prolonge par une image figee pour couvrir la voix
    dernier = plans[-1]
    prolonge = os.path.join(BUILD, "plan_final.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", dernier,
                    "-vf", f"tpad=stop_mode=clone:stop_duration={GEL_FINAL}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", prolonge], check=True)
    plans[-1] = prolonge

    liste = os.path.join(BUILD, "liste.txt")
    with open(liste, "w", encoding="utf-8") as f:
        for p in plans:
            f.write("file '%s'\n" % p.replace("\\", "/"))
    base = os.path.join(BUILD, "base.mp4")
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", liste, "-c", "copy", base],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR concat:\n" + r.stderr[-1500:])
        sys.exit(1)

    # Le concat "copy" produit des horodatages irreguliers : le filtre overlay
    # cesse alors d'appliquer les cartons apres la premiere frontiere de plan
    # (verifie : plus aucun texte apres 4,89 s). On recale la base en debit
    # constant avant de peindre les textes.
    base_cfr = os.path.join(BUILD, "base_cfr.mp4")
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-i", base, "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        "-r", str(FPS), "-fps_mode", "cfr", base_cfr],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR recalage CFR:\n" + r.stderr[-1500:])
        sys.exit(1)
    base = base_cfr

    # --- calques de texte : (nom, fonction, debut, fin)
    # Les bornes suivent les frontieres de phrases mesurees dans les fichiers
    # de voix : chaque carton s'allume quand la phrase commence.
    calques_texte = [
        ("t1a", t1a, 0.000, 2.260),
        ("t1b", t1b, 2.260, 4.890),
        ("t2a", t2a, 4.890, 6.680),
        ("t2b", t2b, 6.680, 9.620),
        ("t3a", t3a, 13.570, 17.050),
        ("t3b", t3b, 17.050, 21.920),
        ("t4a", t4a, 21.920, 24.100),
        ("t4b", t4b, 24.100, 25.500),
        ("t4c", t4c, 25.500, 28.260),
        ("t5", t5, 28.260, 32.980),
        ("t5b", t5b, 32.980, 36.900),
        ("t6a", t6a, 36.900, 38.450),
        ("t6b", t6b, 38.450, DUREE_TOTALE),
    ]
    calques = [calque(nom, fn) for nom, fn, _a, _b in calques_texte]
    compteur = calque("compteur", t_compteur)
    boom, whoosh, hiss, musique = fabriquer_sfx()
    audio = construire_audio()
    log("  calques + audio + sfx prets")

    n = len(calques)
    i_compteur = n + 1

    # ========================================================================
    # ETAPE A — le son, calcule seul et verifie
    # ========================================================================
    # On separe volontairement le son de l'image. Un graphe unique melant
    # 18 pistes video et 7 pistes audio faisait perdre des paquets audio au
    # muxage (sauts de 3 s, un paquet sur deux). En deux passes, chaque moitie
    # est verifiable avant d'etre assemblee.
    mix = [
        f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[vo];",
        f"[4:a]atrim=0:{DUREE_TOTALE:.2f},volume=0.22[mu];",
        f"[3:a]atrim=0:4.5,volume=0.26[hi];",
        f"[2:a]volume=0.45,adelay={int(T_FIN_B3 * 1000)}[wh];",
        f"[1:a]volume=0.68,adelay={int(T_FIN_B3 * 1000)}[b1];",
        f"[1:a]volume=0.75,adelay={int(T_FIN_B4 * 1000)}[b2];",
        f"[1:a]volume=0.55,adelay={int(DEBUT[6] * 1000)}[b3];",
        "[vo][mu][hi][wh][b1][b2][b3]amix=inputs=7:duration=longest:normalize=0[am];",
        # apad impose la duree exacte : inutile d'ajouter atrim/asetpts,
        # qui decoupaient a partir du premier horodatage (decale de 79 ms).
        "[am]alimiter=limit=0.89:level=false,"
        f"apad=whole_dur={DUREE_TOTALE:.3f}[aout]",
    ]
    son = os.path.join(BUILD, "mix_final.wav")
    cmd_son = [FFMPEG, "-y", "-v", "error",
               "-i", audio, "-i", boom, "-i", whoosh, "-i", hiss, "-i", musique,
               "-filter_complex", "".join(mix), "-map", "[aout]",
               "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", son]
    r = subprocess.run(cmd_son, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR mixage son:\n" + r.stderr[-3000:])
        sys.exit(1)

    # controle : la piste son doit faire exactement la duree attendue
    d_son = float(subprocess.run(
        [FFMPEG.replace("ffmpeg.exe", "ffprobe.exe"), "-v", "error",
         "-show_entries", "format=duration", "-of", "csv=p=0", son],
        capture_output=True, text=True).stdout.strip().replace(",", "."))
    log(f"  son mixe : {d_son:.3f} s (attendu {DUREE_TOTALE:.3f} s)")
    if abs(d_son - DUREE_TOTALE) > 0.05:
        log("ERREUR : la piste son n'a pas la bonne duree")
        sys.exit(1)

    # ========================================================================
    # ETAPE B — l'image, sans audio
    # ========================================================================
    cmd = [FFMPEG, "-y", "-v", "error", "-i", base]
    for c in calques:
        cmd += ["-i", c]
    cmd += ["-i", compteur]

    f = ["[0:v]null[p0];"]

    courant = "p0"
    for k, (_nom, _fn, d0, d1) in enumerate(calques_texte, start=1):
        f.append(f"[{k}:v]format=rgba[t{k}];")
        f.append(f"[{courant}][t{k}]overlay=0:0:"
                 f"enable='between(t,{d0:.3f},{d1:.3f})'[p{k}];")
        courant = f"p{k}"

    f.append(f"[{i_compteur}:v]format=rgba[tc];")
    f.append(f"[{courant}][tc]overlay=0:0[pc];")

    # --- secousse breve au moment ou l'air s'echappe
    secousse = (
        "crop=iw-40:ih-40:20+16*sin(2*PI*9*t)*between(t\\,{a}\\,{b}):"
        "20+16*cos(2*PI*8*t)*between(t\\,{a}\\,{b}),scale=1080:1920"
    ).format(a=f"{T_FIN_B4:.2f}", b=f"{T_FIN_B4 + 1.4:.2f}")
    f.append(f"[pc]{secousse}[ps];")

    # --- flashs : l'annonce du trou, puis la rupture des rustines
    flash = (
        "eq=brightness=0.26*between(t\\,0\\,0.07)"
        "+0.30*between(t\\,{a}\\,{a2})"
        "+0.32*between(t\\,{b}\\,{b2}):eval=frame"
    ).format(a=f"{T_FIN_B3:.2f}", a2=f"{T_FIN_B3 + 0.08:.2f}",
             b=f"{T_FIN_B4:.2f}", b2=f"{T_FIN_B4 + 0.08:.2f}")
    f.append(f"[ps]{flash}[pf];")

    # --- fondu d'entree court + fondu de sortie
    f.append(f"[pf]fade=t=in:st=0:d=0.35,"
             f"fade=t=out:st={DUREE_TOTALE - 0.80:.3f}:d=0.80[vf]")

    image = os.path.join(BUILD, "image_finale.mp4")
    # trace de la chaine reelle, pour pouvoir l'inspecter en cas de doute
    with open(os.path.join(BUILD, "filtre_image.txt"), "w", encoding="utf-8") as fh:
        fh.write("".join(f))
    cmd += ["-filter_complex", "".join(f), "-map", "[vf]", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(FPS), image]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR image:\n" + r.stderr[-3000:])
        sys.exit(1)

    # ========================================================================
    # ETAPE C — assemblage final (recopie video, encodage audio seul)
    # ========================================================================
    sortie = os.path.join(EXPORT, "002_iss_v4.mp4")
    cmd_final = [FFMPEG, "-y", "-v", "error", "-i", image, "-i", son,
                 "-map", "0:v:0", "-map", "1:a:0",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-ar", "48000", "-t", f"{DUREE_TOTALE:.3f}",
                 "-movflags", "+faststart", sortie]
    r = subprocess.run(cmd_final, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR assemblage:\n" + r.stderr[-3000:])
        sys.exit(1)
    log("  EXPORT TERMINE -> 03-exports\\002_iss_v4.mp4")


if __name__ == "__main__":
    main()
