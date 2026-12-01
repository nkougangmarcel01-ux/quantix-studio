# -*- coding: utf-8 -*-
r"""
teaser_004.py — extrait de demonstration de 12 s pour l'episode 004.

But : juger le RYTHME (reel -> 3D -> schema) avant de produire les 42 s.

Contenu :
  0,0 - 0,6   photo reelle de la porte, push-in rapide
  0,6 - 5,6   plan 3D (ouverture_3d.mp4)
  5,6 - 11,8  schema « pression » (Manim)
  + voix du hook, boom a 0, whoosh aux deux coupes, sous-titres karaoke.

Sortie : 06-travail\rendu_004\teaser_004.mp4
"""

import json
import os
import subprocess
import sys

RACINE = r"C:\Users\L15\Studio"
sys.path.insert(0, os.path.join(RACINE, "src"))

import voix_v6 as V          # noqa: E402
import soustitres as S       # noqa: E402

FFMPEG = os.path.join(os.environ["LOCALAPPDATA"],
                      r"Programs\ffmpeg\bin\ffmpeg.exe")
BUILD = os.path.join(RACINE, "06-travail", "rendu_004", "teaser")
VOIX = os.path.join(BUILD, "voix")
PHOTO = os.path.join(RACINE, "02-projets", "004_porte", "assets", "images", "porte_qantas.jpg")
PLAN3D = os.path.join(RACINE, "06-travail", "rendu_004", "ouverture_3d.mp4")
SCHEMA = os.path.join(RACINE, "02-projets", "004_porte", "media", "videos",
                      "schemas_004", "1920p60", "Pression.mp4")
SFX = os.path.join(RACINE, "06-travail", "eva_kit")

TEXTE = ("Même l'homme le plus fort du monde ne pourrait pas ouvrir "
         "cette porte en plein vol.")

D_PHOTO = 0.6
D_3D = 5.0
D_SCHEMA = 6.2
TOTAL = D_PHOTO + D_3D + D_SCHEMA


def lancer(cmd, quoi, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode != 0:
        raise SystemExit(quoi + " a echoue :\n" + r.stderr[-2500:])
    return r


def voix():
    """Deux phrases separees par une vraie pause dramatique.

    Pourquoi : la phrase complete est prononcee en 3,4 s (282 mots/min), ce qui
    sonne comme un presentateur presse. En la coupant en deux + pause de 0,35 s
    et en ralentissant de 6 %, on obtient une menace posee — et c'est la pause
    qui fait l'humain, pas le debit.
    """
    os.makedirs(VOIX, exist_ok=True)
    V.SORTIE = VOIX
    V.CACHE = os.path.join(VOIX, "cache")
    os.makedirs(V.CACHE, exist_ok=True)
    V.RATE = "-6%"

    import numpy as np

    a1, m1 = V.traiter_phrase("Même l'homme le plus fort du monde.")
    a2, m2 = V.traiter_phrase("Ne pourrait pas ouvrir cette porte en plein vol.")

    pause = 0.35
    silence = np.zeros(int(pause * V.SR), dtype=np.int16)
    audio = np.concatenate([a1, silence, a2])

    decalage = len(a1) / V.SR + pause
    mots = list(m1) + [{"texte": m["texte"],
                        "debut": round(m["debut"] + decalage, 4),
                        "fin": round(m["fin"] + decalage, 4)} for m in m2]
    duree = len(audio) / V.SR

    wav = os.path.join(VOIX, "hook.wav")
    js = os.path.join(VOIX, "hook.json")
    V.ecrire_wav(wav, audio)
    with open(js, "w", encoding="utf-8") as f:
        json.dump({"duree": round(duree, 4), "mots": mots}, f,
                  ensure_ascii=False, indent=1)
    print("  voix : %.2f s (%d mots)" % (duree, len(mots)), flush=True)
    return wav, js, duree


def clip_photo():
    sortie = os.path.join(BUILD, "photo.mp4")
    vf = ("crop=608:1080:480:0,scale=1080:1920:flags=lanczos,"
          "zoompan=z='1+0.14*on/36':x='iw/2-(iw/zoom/2)':"
          "y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=60,"
          "setsar=1,format=yuv420p")
    lancer([FFMPEG, "-y", "-v", "error", "-loop", "1", "-t", str(D_PHOTO),
            "-i", PHOTO, "-vf", vf, "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-r", "60", sortie], "clip photo")
    return sortie


def concat(photo):
    liste = os.path.join(BUILD, "liste.txt")
    with open(liste, "w", encoding="utf-8") as f:
        for p in (photo, PLAN3D, SCHEMA):
            f.write("file '%s'\n" % p.replace("\\", "/"))
    sortie = os.path.join(BUILD, "image.mp4")
    lancer([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
            "-i", liste, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-r", "60", "-pix_fmt", "yuv420p", "-t", "%.3f" % TOTAL, sortie],
           "concat image")
    return sortie


def son(wav):
    boom = os.path.join(SFX, "sfx_boom.wav")
    whoosh = os.path.join(SFX, "sfx_whoosh.wav")
    sortie = os.path.join(BUILD, "son.wav")
    filtre = (
        "[0:a]volume=1.0,adelay=50|50[vo];"
        "[1:a]volume=0.35[bm];"
        "[2:a]volume=0.22,adelay=550|550[w1];"
        "[2:a]volume=0.22,adelay=5550|5550[w2];"
        "[vo][bm][w1][w2]amix=inputs=4:duration=longest:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89:level=false,"
        "apad=whole_dur=%.3f[a]" % TOTAL
    )
    lancer([FFMPEG, "-y", "-v", "error", "-i", wav, "-i", boom, "-i", whoosh,
            "-filter_complex", filtre, "-map", "[a]", "-c:a", "pcm_s16le",
            "-ar", "48000", "-ac", "2", sortie], "mixage son")
    return sortie


def final(image, son, js):
    ass = os.path.join(BUILD, "sous_titres.ass")
    S.construire([(0.05, js, TEXTE)], ass)
    polices = os.path.relpath(os.path.join(RACINE, "05-templates", "fonts"), BUILD)
    polices = polices.replace("\\", "/")
    sortie = os.path.join(RACINE, "06-travail", "rendu_004", "teaser_004.mp4")
    lancer([FFMPEG, "-y", "-v", "error", "-i", image, "-i", son,
            "-vf", "subtitles=sous_titres.ass:fontsdir='%s'" % polices,
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", "60",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", "%.3f" % TOTAL, "-movflags", "+faststart", sortie],
           "rendu final", cwd=BUILD)
    return sortie


def main():
    os.makedirs(BUILD, exist_ok=True)
    print("1. voix", flush=True)
    wav, js, duree = voix()
    print("2. photo", flush=True)
    photo = clip_photo()
    print("3. assemblage image", flush=True)
    image = concat(photo)
    print("4. son", flush=True)
    mix = son(wav)
    print("5. sous-titres + export", flush=True)
    sortie = final(image, mix, js)
    print("TERMINE : " + sortie, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

