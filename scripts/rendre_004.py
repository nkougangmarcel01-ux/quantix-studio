# -*- coding: utf-8 -*-
r"""
rendre_004.py — finalise l'episode 004 : son, sous-titres, export.

Le visuel est rendu par Remotion (out/ep004_muet.mp4). Ce script ajoute :
  - le mixage des 8 blocs de voix + bruitages, normalise a -14 LUFS ;
  - les sous-titres ASS karaoke (timings edge-tts, pas de Whisper) ;
  - l'export final 1080x1920@60 dans 03-exports.

Usage : py scripts\rendre_004.py
"""

import json
import os
import subprocess
import sys

RACINE = r"C:\Users\L15\Studio"
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, os.path.join(RACINE, "scripts"))

import soustitres as S       # noqa: E402
import voix_004              # noqa: E402

FFMPEG = os.path.join(os.environ["LOCALAPPDATA"],
                      r"Programs\ffmpeg\bin\ffmpeg.exe")
VOIX = os.path.join(RACINE, "06-travail", "voix_004")
MULT = os.path.join(RACINE, "06-travail", "rendu_004", "final")
IMAGE = os.path.join(RACINE, "05-outils", "remotion-004", "out", "ep004_muet.mp4")
SFX = os.path.join(RACINE, "06-travail", "eva_kit")
SORTIE = os.path.join(RACINE, "03-exports", "004_porte_v2.mp4")


def lancer(cmd, quoi, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode != 0:
        raise SystemExit(quoi + " a echoue :\n" + r.stderr[-2500:])
    return r


def son(timeline):
    """Mixage : N voix + boom + whoosh sur les coupes de texture.

    Les indices des entrees sont calcules : le nombre de blocs change d'un
    episode a l'autre, et une indexation figee casserait le filtre.
    """
    entrees = [os.path.join(VOIX, b["bloc"] + ".wav") for b in timeline["blocs"]]
    n = len(entrees)
    args = [FFMPEG, "-y", "-v", "error"]
    for e in entrees:
        args += ["-i", e]
    boom_i = n
    whoosh_i = n + 1
    args += ["-i", os.path.join(SFX, "sfx_boom.wav"),
             "-i", os.path.join(SFX, "sfx_whoosh.wav")]

    filtres = []
    for i, b in enumerate(timeline["blocs"]):
        ms = int(b["debut"] * 1000)
        filtres.append("[%d:a]volume=1.0,adelay=%d|%d[v%d];" % (i, ms, ms, i))
    filtres.append("[%d:a]volume=0.32[bm];" % boom_i)
    for j, t in enumerate((4.6, 16.3)):
        ms = int(t * 1000)
        filtres.append("[%d:a]volume=0.16,adelay=%d|%d[w%d];"
                       % (whoosh_i, ms, ms, j))

    entrees_mix = "".join("[v%d]" % i for i in range(n)) + "[bm][w0][w1]"
    total = timeline["total"] + 0.9
    filtres.append(
        "%samix=inputs=%d:duration=longest:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89:level=false,"
        "apad=whole_dur=%.3f[a]" % (entrees_mix, n + 3, total))

    sortie = os.path.join(MULT, "son.wav")
    os.makedirs(MULT, exist_ok=True)
    lancer(args + ["-filter_complex", "".join(filtres), "-map", "[a]",
                   "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", sortie],
           "mixage")
    return sortie

def sous_titres(timeline):
    blocs = {b["bloc"]: b for b in timeline["blocs"]}
    entrees = []
    for nom, phrases, *_ in voix_004.BLOCS:
        with open(os.path.join(VOIX, nom + ".json"), "r", encoding="utf-8") as f:
            mots = json.load(f)["mots"]
        # le texte doit correspondre EXACTEMENT aux mots prononces, sinon le
        # groupement des sous-titres peut sauter un mot.
        texte = " ".join(m["texte"] for m in mots)
        entrees.append((blocs[nom]["debut"],
                        os.path.join(VOIX, nom + ".json"),
                        texte))
    ass = os.path.join(MULT, "sous_titres.ass")
    S.construire(entrees, ass)
    return ass


def main():
    os.makedirs(MULT, exist_ok=True)
    with open(os.path.join(VOIX, "timeline.json"), "r", encoding="utf-8") as f:
        timeline = json.load(f)

    print("1. mixage", flush=True)
    mix = son(timeline)
    print("2. sous-titres", flush=True)
    ass = sous_titres(timeline)
    print("3. export", flush=True)

    polices = os.path.relpath(os.path.join(RACINE, "05-templates", "fonts"), MULT)
    polices = polices.replace("\\", "/")
    total = timeline["total"] + 0.9
    lancer([FFMPEG, "-y", "-v", "error", "-i", IMAGE, "-i", mix,
            "-vf", "subtitles=sous_titres.ass:fontsdir='%s'" % polices,
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", "60",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", "%.3f" % total, "-movflags", "+faststart", SORTIE],
           "export", cwd=MULT)
    print("TERMINE : " + SORTIE, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())



