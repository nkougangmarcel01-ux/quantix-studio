# -*- coding: utf-8 -*-
r"""
build_tacoma_v3.py — Video « Tacoma Narrows » version 3.

Nouveautes par rapport a la v2 :
  1. Voix resserree : les silences de edge-tts (~1 s entre chaque phrase) sont
     compresses a 0,30 s. Fichiers dans voix_v3\*_t.mp3.
  2. Pause dramatique de 0,70 s avant « Puis il casse » (bloc 4 coupe en 4a / 4b).
  3. Effets sonores synthetises par FFmpeg (aucun telechargement) :
       - nappe de vent (filtre sur du bruit rose)
       - boom d'impact (sinus qui descend + bruit)
       - whoosh de transition (bruit filtre qui balaie)
  4. Punches visuels : flash lumineux bref + secousse d'ecran a l'effondrement.
  5. Textes corriges (plus de guillemets, sous-titre ajoute sous TORSION).

Principe d'image inchange : fond flou + video 4:3 centree + texte dans les bandes.
"""

import os
import subprocess
import wave
import math
import sys
from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------
# 0. Chemins
# ----------------------------------------------------------------------------

RACINE = r"C:\Users\L15\Studio"
SRC = os.path.join(RACINE, r"01-sources\archive\tacoma\CEP176_tacoma_collapse.mpg")
VOIX = os.path.join(RACINE, r"02-projets\001_tacoma\voix_v3")
BUILD = os.path.join(RACINE, r"06-travail\tacoma_build_v3")
EXPORT = os.path.join(RACINE, r"03-exports")
POLICES = os.path.join(RACINE, r"05-templates\fonts")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")

L, H = 1080, 1920
FPS = 60
Y_AVANT = 555          # position verticale de la video (hauteur 810)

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
VO = {1: 3.34, 2: 7.74, 3: 9.79, 4: 7.09, 5: 1.18, 6: 8.78}
FICHIERS_VO = {1: "b1_hook_t.mp3", 2: "b2_contexte_t.mp3", 3: "b3_montee_t.mp3",
               4: "b4a_t.mp3", 5: "b4b_t.mp3", 6: "b5_chute_t.mp3"}

# Silence ajoute APRES chaque bloc (la pause avant « Puis il casse » est le bloc 4)
GAP = {1: 0.35, 2: 0.35, 3: 0.45, 4: 0.70, 5: 0.55, 6: 1.60}
DUREE_BLOC = {b: VO[b] + GAP[b] for b in VO}
DUREE_TOTALE = sum(DUREE_BLOC.values())

DEBUT, _t = {}, 0.0
for _b in sorted(DUREE_BLOC):
    DEBUT[_b] = _t
    _t += DUREE_BLOC[_b]

# (debut_source, duree, bloc) — timecodes verifies image par image
SHOTS = [
    (104.0, 1.85, 1), (107.6, 1.84, 1),
    (0.5, 2.02, 2), (3.0, 2.02, 2), (42.0, 2.02, 2), (46.0, 2.03, 2),
    (48.0, 1.71, 3), (50.0, 1.71, 3), (52.5, 1.71, 3),
    (56.0, 1.71, 3), (58.0, 1.70, 3), (60.0, 1.70, 3),
    (108.0, 1.95, 4), (110.5, 1.95, 4), (112.0, 1.95, 4), (114.5, 1.94, 4),
    (115.5, 1.73, 5),
    (118.0, 2.00, 6), (120.0, 2.00, 6),
]
GEL_FINAL = 6.38       # image figee a la fin du dernier plan

# Moments des effets (calcules)
T_FIN_B3 = DEBUT[4]                 # fin de la montee -> choc
T_CASSE = DEBUT[5]                  # « Puis il casse »


def log(m):
    print(m, flush=True)


# ----------------------------------------------------------------------------
# 2. Polices et texte
# ----------------------------------------------------------------------------

def police(nom, taille, graisse):
    f = ImageFont.truetype(os.path.join(POLICES, nom), taille)
    try:
        f.set_variation_by_name(graisse)
    except Exception:
        pass
    return f


def centre(d, txt, fnt, y, couleur, contour=7):
    d.text((L // 2, y + 8), txt, font=fnt, anchor="mm",
           fill=(0, 0, 0, 170), stroke_width=contour, stroke_fill=(0, 0, 0, 170))
    d.text((L // 2, y), txt, font=fnt, anchor="mm",
           fill=couleur, stroke_width=contour, stroke_fill=(0, 0, 0, 230))


def calque(nom, dessiner):
    img = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    dessiner(ImageDraw.Draw(img))
    p = os.path.join(BUILD, nom + ".png")
    img.save(p)
    return p


def t1(d):
    centre(d, "TACOMA NARROWS", police("Inter-Variable.ttf", 52, "SemiBold"), 170, CYAN, 6)
    centre(d, "4 MOIS", police("Montserrat-Variable.ttf", 210, "Black"), 1500, ROUGE, 10)
    centre(d, "TROISIEME PLUS LONG PONT DU MONDE",
           police("Inter-Variable.ttf", 38, "Medium"), 1665, BLANC, 5)


def t2(d):
    centre(d, "1940", police("Montserrat-Variable.ttf", 190, "Black"), 1470, CYAN, 10)
    centre(d, "1 800 METRES  ·  UNE SEULE TRAVEE",
           police("Inter-Variable.ttf", 42, "SemiBold"), 1660, BLANC, 6)


def t3a(d):
    # Premiere moitie du bloc 3 : le vent qui souleve la chaussee
    centre(d, "GERTIE LA GALOPANTE", police("Inter-Variable.ttf", 44, "SemiBold"), 170, BLANC, 6)
    centre(d, "LE VENT", police("Montserrat-Variable.ttf", 170, "Black"), 1500, CYAN, 10)
    centre(d, "S'ENGOUFFRE SOUS LA CHAUSSEE",
           police("Inter-Variable.ttf", 36, "Medium"), 1650, BLANC, 5)


def t3b(d):
    # Seconde moitie du bloc 3 : la torsion
    centre(d, "GERTIE LA GALOPANTE", police("Inter-Variable.ttf", 44, "SemiBold"), 170, BLANC, 6)
    centre(d, "TORSION", police("Montserrat-Variable.ttf", 170, "Black"), 1500, ROUGE, 10)
    centre(d, "LE TABLIER SE TORD SUR LUI-MEME",
           police("Inter-Variable.ttf", 36, "Medium"), 1650, BLANC, 5)


def t4(d):
    centre(d, "68 KM/H", police("Montserrat-Variable.ttf", 185, "Black"), 1460, ROUGE, 10)
    centre(d, "UNE SIMPLE BRISE", police("Inter-Variable.ttf", 48, "SemiBold"), 1650, BLANC, 6)


def t5(d):
    centre(d, "IL CASSE", police("Montserrat-Variable.ttf", 190, "Black"), 1520, ROUGE, 12)


def t6a(d):
    # Debut du bloc final : sobre, on accuse le coup
    centre(d, "UN CHIEN", police("Montserrat-Variable.ttf", 150, "Black"), 1440, BLANC, 9)
    centre(d, "EST MORT", police("Montserrat-Variable.ttf", 150, "Black"), 1560, BLANC, 9)
    centre(d, "C'EST TOUT", police("Inter-Variable.ttf", 44, "SemiBold"), 1670, GRIS, 5)


def t6b(d):
    # Carton de fin : la these de la video, puis le credit de source
    centre(d, "LA LECON", police("Montserrat-Variable.ttf", 92, "ExtraBold"), 1395, BLANC, 8)
    centre(d, "DE TACOMA", police("Montserrat-Variable.ttf", 92, "ExtraBold"), 1497, ROUGE, 8)
    centre(d, "CHAQUE PONT EST CALCULE POUR LUI-MEME",
           police("Inter-Variable.ttf", 34, "Medium"), 1592, BLANC, 5)
    centre(d, "Internet Archive — domaine public",
           police("Inter-Variable.ttf", 28, "Regular"), 1322, GRIS, 4)


def t_compteur(d):
    x0, y0, x1, y1 = 56, 64, 306, 142
    d.rounded_rectangle([x0, y0, x1, y1], radius=39, fill=(255, 59, 48, 235))
    d.text(((x0 + x1) // 2 + 12, (y0 + y1) // 2 + 2), "01/03",
           font=police("Montserrat-Variable.ttf", 46, "Bold"), anchor="mm", fill=BLANC)
    d.polygon([(x0 + 36, y0 + 22), (x0 + 66, y0 + 22), (x0 + 51, y0 + 56)], fill=BLANC)


# ----------------------------------------------------------------------------
# 3. Rendu d'un plan
# ----------------------------------------------------------------------------

def rendre_plan(i, debut, duree, gel=0.0):
    out = os.path.join(BUILD, f"plan_{i:02d}.mp4")
    if os.path.exists(out):
        return out
    filt = (
        "[0:v]split=2[a][b];"
        "[a]scale=270:480,boxblur=14:2,scale=1080:1920:flags=bilinear,"
        "eq=brightness=-0.28:saturation=0.15[bg];"
        "[b]scale=1080:810:flags=lanczos[fg];"
        "[bg][fg]overlay=0:555[o];"
        f"[o]fps={FPS},format=yuv420p"
    )
    if gel > 0:
        filt += f",tpad=stop_mode=clone:stop_duration={gel}"
    filt += "[v]"
    cmd = [FFMPEG, "-y", "-v", "error", "-ss", f"{debut:.3f}", "-t", f"{duree:.3f}",
           "-i", SRC, "-filter_complex", filt, "-map", "[v]", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR plan %d:\n%s" % (i, r.stderr[-1500:]))
        sys.exit(1)
    return out


# ----------------------------------------------------------------------------
# 4. Effets sonores synthetises
# ----------------------------------------------------------------------------

def fabriquer_sfx():
    """Genere les SFX avec les generateurs internes de FFmpeg."""
    vent = os.path.join(BUILD, "sfx_vent.wav")
    boom = os.path.join(BUILD, "sfx_boom.wav")
    whoosh = os.path.join(BUILD, "sfx_whoosh.wav")

    if not os.path.exists(vent):
        # bruit rose (grave, continu) + filtre passe-bas + tremolo lent = vent
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anoisesrc=d=12:c=pink:r=48000:a=0.35",
                        "-af", "lowpass=f=380,tremolo=f=0.25:d=0.7,"
                               "afade=t=in:d=1.5,afade=t=out:st=10:d=2", vent], check=True)

    if not os.path.exists(boom):
        # impact : sinus 90 -> 35 Hz (chute de frequence) + bruit court
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "aevalsrc='0.9*sin(2*PI*(90-45*t)*t)*exp(-3.5*t)':d=1.2:s=48000",
                        "-f", "lavfi", "-i", "anoisesrc=d=0.25:c=white:a=0.5",
                        "-filter_complex",
                        "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,"
                        "lowpass=f=900,afade=t=out:st=0.7:d=0.5", boom], check=True)

    if not os.path.exists(whoosh):
        # whoosh : bruit passe-bande dont la frequence balaie (effet de passage)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anoisesrc=d=0.6:c=white:a=0.5",
                        "-af", "bandpass=f=900:width_type=o:w=1.2,"
                               "afade=t=in:d=0.35,afade=t=out:st=0.35:d=0.25,"
                               "volume=0.9", whoosh], check=True)
    return vent, boom, whoosh


# ----------------------------------------------------------------------------
# 5. Bande son
# ----------------------------------------------------------------------------

def construire_audio(sfx):
    vent, boom, whoosh = sfx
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
# 6. Assemblage
# ----------------------------------------------------------------------------

def main():
    log(f"Duree totale : {DUREE_TOTALE:.2f} s")

    plans = []
    for i, (d, dur, _b) in enumerate(SHOTS, start=1):
        gel = GEL_FINAL if i == len(SHOTS) else 0.0
        plans.append(rendre_plan(i, d, dur, gel))
        log(f"  plan {i:02d}  {d:6.1f}s  {dur:.2f}s")
    log(f"  -> {len(plans)} plans")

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

    # --- liste des calques de texte : (nom, fonction, debut, fin)
    # Les blocs 3 et 6 sont coupes en deux pour que le texte evolue avec la voix.
    plan_calques = [
        ("t1", t1, DEBUT[1], DEBUT[1] + DUREE_BLOC[1]),
        ("t2", t2, DEBUT[2], DEBUT[2] + DUREE_BLOC[2]),
        ("t3a", t3a, DEBUT[3], DEBUT[3] + 5.40),
        ("t3b", t3b, DEBUT[3] + 5.40, DEBUT[3] + DUREE_BLOC[3]),
        ("t4", t4, DEBUT[4], DEBUT[4] + DUREE_BLOC[4]),
        ("t5", t5, DEBUT[5], DEBUT[5] + DUREE_BLOC[5]),
        ("t6a", t6a, DEBUT[6], DEBUT[6] + 6.60),
        ("t6b", t6b, DEBUT[6] + 6.60, DEBUT[6] + DUREE_BLOC[6]),
    ]
    calques = [calque(nom, fn) for nom, fn, _a, _b in plan_calques]
    compteur = calque("compteur", t_compteur)
    sfx = fabriquer_sfx()
    audio = construire_audio(sfx)
    log("  calques + audio + sfx prets")

    n_textes = len(calques)
    i_compteur = n_textes + 1
    i_audio = n_textes + 2
    i_vent, i_boom, i_whoosh = n_textes + 3, n_textes + 4, n_textes + 5

    cmd = [FFMPEG, "-y", "-v", "error", "-i", base]
    for c in calques:
        cmd += ["-i", c]
    cmd += ["-i", compteur, "-i", audio, "-i", sfx[0], "-i", sfx[1], "-i", sfx[2]]

    f = ["[0:v]null[p0];"]

    # --- textes : un calque par segment, active sur sa plage de temps
    courant = "p0"
    for k, (_nom, _fn, d0, d1) in enumerate(plan_calques, start=1):
        f.append(f"[{k}:v]format=rgba[t{k}];")
        f.append(f"[{courant}][t{k}]overlay=0:0:"
                 f"enable='between(t,{d0:.3f},{d1:.3f})'[p{k}];")
        courant = f"p{k}"

    # --- compteur permanent (des la premiere image, pour un habillage constant)
    f.append(f"[{i_compteur}:v]format=rgba[tc];")
    f.append(f"[{courant}][tc]overlay=0:0[pc];")

    # --- secousse d'ecran : cadrage legerement agrandi + decalage oscillant
    secousse = (
        "crop=iw-40:ih-40:20+18*sin(2*PI*9*t)*between(t\\,{a}\\,{b}):"
        "20+18*cos(2*PI*8*t)*between(t\\,{a}\\,{b}),scale=1080:1920"
    ).format(a=f"{T_CASSE:.2f}", b=f"{T_CASSE + 1.6:.2f}")
    f.append(f"[pc]{secousse}[ps];")

    # --- flash lumineux brefs : hook, choc, et « il casse »
    # NB : les virgules des expressions doivent etre echappees (\,),
    # sinon le parseur de filtres les prend pour des separateurs.
    flash = (
        "eq=brightness=0.28*between(t\\,0\\,0.07)"
        "+0.30*between(t\\,{a}\\,{a2})"
        "+0.34*between(t\\,{b}\\,{b2}):eval=frame"
    ).format(a=f"{T_FIN_B3:.2f}", a2=f"{T_FIN_B3 + 0.08:.2f}",
             b=f"{T_CASSE:.2f}", b2=f"{T_CASSE + 0.08:.2f}")
    f.append(f"[ps]{flash}[pf];")

    f.append(f"[pf]fade=t=out:st={DUREE_TOTALE - 0.80:.3f}:d=0.80[vf];")

    # --- mixage son : voix normalisee -14 LUFS, SFX en dessous
    f.append(f"[{i_audio}:a]loudnorm=I=-14:TP=-1.5:LRA=11[vo];")
    f.append(f"[{i_vent}:a]atrim=0:8,volume=0.16,"
             f"adelay={int(DEBUT[2] * 1000)}[w];")
    f.append(f"[{i_boom}:a]volume=0.55,adelay={int(T_CASSE * 1000)}[bo];")
    f.append(f"[{i_whoosh}:a]volume=0.35,adelay={int(T_FIN_B3 * 1000)}[wh];")
    f.append("[vo][w][bo][wh]amix=inputs=4:duration=first:normalize=0[am];")
    # Limiteur final : evite la saturation (crete visee ~ -1 dBFS).
    # level=false est indispensable : sinon alimiter renormalise a 0 dBFS.
    f.append("[am]alimiter=limit=0.89:level=false[aout]")

    cmd += ["-filter_complex", "".join(f), "-map", "[vf]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart",
            os.path.join(EXPORT, "001_tacoma_v4.mp4")]

    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        log("ERREUR finale:\n" + r.stderr[-3000:])
        sys.exit(1)
    log("  EXPORT TERMINE -> 03-exports\\001_tacoma_v4.mp4")


if __name__ == "__main__":
    main()
