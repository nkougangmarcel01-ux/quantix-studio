# -*- coding: utf-8 -*-
r"""
analyser_veille.py — mesure les videos de concurrents.

Pour chaque fichier :
  - resolution, duree, cadence ;
  - nombre de coupes (detection de scene FFmpeg) et duree moyenne d'un plan ;
  - loudness ;
  - planche des 3 premieres secondes (le hook).

Sortie : 06-travail\veille\analyse.json + planches JPG
"""

import json
import os
import re
import subprocess
import sys

RACINE = r"C:\Users\L15\Studio"
VEILLE = os.path.join(RACINE, "06-travail", "veille")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"],
                      r"Programs\ffmpeg\bin\ffmpeg.exe")
FFPROBE = FFMPEG.replace("ffmpeg.exe", "ffprobe.exe")


def probe(chemin):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate",
                        "-show_entries", "format=duration,size",
                        "-of", "json", chemin],
                       capture_output=True, text=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {
        "largeur": s["width"], "hauteur": s["height"],
        "fps": round(float(num) / float(den), 2),
        "duree": round(float(j["format"]["duration"]), 2),
        "Mo": round(int(j["format"]["size"]) / 1048576, 1),
    }


def coupes(chemin, seuil=0.3):
    """Compte les changements de plan via le filtre scene de FFmpeg."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", chemin, "-vf",
                        "select='gt(scene,%s)',showinfo" % seuil,
                        "-an", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    return len(re.findall(r"pts_time:", r.stderr))


def loudness(chemin):
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", chemin,
                        "-af", "loudnorm=I=-14:TP=-1:print_format=json",
                        "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', r.stderr)
    return float(m.group(1)) if m else None


def planche(chemin, nom):
    sortie = os.path.join(VEILLE, "hook_%s.jpg" % nom)
    sous = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                           "-i", chemin,
                           "-vf", "select='lt(n,180)*not(mod(n,30))',"
                                  "scale=240:-1,tile=6x1",
                           "-frames:v", "1", sortie],
                          capture_output=True, text=True)
    return sortie if os.path.exists(sortie) else None


def main():
    fichiers = sorted(f for f in os.listdir(VEILLE) if f.endswith(".mp4"))
    sortie = []
    for f in fichiers:
        chemin = os.path.join(VEILLE, f)
        p = probe(chemin)
        c = coupes(chemin)
        p["coupes"] = c
        p["plan_moyen"] = round(p["duree"] / (c + 1), 2) if p["duree"] else None
        p["lufs"] = loudness(chemin)
        p["planche"] = planche(chemin, os.path.splitext(f)[0])
        p["fichier"] = f
        sortie.append(p)
        print("%-42s %4dx%-4d %5.1fs  fps=%-5s coupes=%3d  plan=%4.2fs  %s LUFS"
              % (f, p["largeur"], p["hauteur"], p["duree"], p["fps"],
                 c, p["plan_moyen"] or 0, p["lufs"]), flush=True)

    with open(os.path.join(VEILLE, "analyse.json"), "w", encoding="utf-8") as fh:
        json.dump(sortie, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
