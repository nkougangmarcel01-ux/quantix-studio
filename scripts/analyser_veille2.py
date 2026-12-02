# -*- coding: utf-8 -*-
r"""
analyser_veille2.py — mesure fine des vidéos concurrentes.

Pour chaque fichier de 06-travail\veille2 :
  - résolution, durée, cadence, loudness ;
  - nombre de coupes (détection de scène FFmpeg) + durée moyenne d'un plan ;
  - UNE SEULE planche par vidéo : 8 images clés (0, 0.5, 1, 2, 3 s puis 25/50/75 %).

Pourquoi une seule planche : lire une image coûte plusieurs milliers de tokens.
Huit vignettes en une image = 8 fois moins cher que 8 lectures séparées.

Sortie : analyse2.json + planche_<nom>.jpg
"""

import json
import os
import re
import subprocess
import sys

RACINE = r"C:\Users\L15\Studio"
# Le dossier est passé en argument : veille (youbuiltit) ou veille2 (stella, zee_famm).
VEILLE = (sys.argv[1] if len(sys.argv) > 1
          else os.path.join(RACINE, "06-travail", "veille2"))
BIN = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin")
FFMPEG = os.path.join(BIN, "ffmpeg.exe")
FFPROBE = os.path.join(BIN, "ffprobe.exe")


def probe(chemin):
    """Lit les caractéristiques du fichier sans le décoder entièrement."""
    r = subprocess.run(
        [FFPROBE, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate",
         "-show_entries", "format=duration,size",
         "-of", "json", chemin],
        capture_output=True, text=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {
        "largeur": s["width"],
        "hauteur": s["height"],
        "fps": round(float(num) / float(den), 2),
        "duree": round(float(j["format"]["duration"]), 2),
        "Mo": round(int(j["format"]["size"]) / 1048576, 1),
    }


def coupes(chemin, seuil=0.3):
    """Compte les changements de plan. Le filtre scene compare deux images
    successives et note la différence de 0 à 1 : au-delà du seuil = nouvelle image."""
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", chemin,
         "-vf", "select='gt(scene,%s)',showinfo" % seuil,
         "-an", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace")
    return len(re.findall(r"pts_time:", r.stderr))


def loudness(chemin):
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", chemin,
         "-af", "loudnorm=I=-14:TP=-1:print_format=json",
         "-f", "null", "-"],
        capture_output=True, text=True, errors="replace")
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', r.stderr)
    return float(m.group(1)) if m else None


def planche(chemin, nom, duree, fps):
    """8 vignettes : 5 dans les 3 premières secondes (le hook), 3 dans le corps.

    L'indice de l'image se calcule avec la cadence réelle du fichier : une vidéo
    en 60 ips a deux fois plus d'images qu'une vidéo en 30 ips pour le même
    instant. Supposer 30 ips décalait tous les repères.
    """
    temps = [0.0, 0.5, 1.0, 2.0, 3.0,
             duree * 0.25, duree * 0.5, duree * 0.75]
    # eq(n, i) : garde l'image dont l'indice vaut i ;
    # tile=8x1 : assemble les 8 vignettes en une seule bande horizontale.
    exprs = "+".join("eq(n\\,%d)" % round(t * fps) for t in temps)
    sortie = os.path.join(VEILLE, "planche_%s.jpg" % nom)
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", chemin,
         "-vf", "select='%s',scale=200:-1,tile=8x1" % exprs,
         "-frames:v", "1", sortie],
        capture_output=True, text=True)
    return sortie if os.path.exists(sortie) else None


def main():
    fichiers = sorted(f for f in os.listdir(VEILLE)
                      if f.endswith(".mp4") and not f.startswith("planche"))
    resultat = []
    for f in fichiers:
        chemin = os.path.join(VEILLE, f)
        p = probe(chemin)
        p["coupes"] = coupes(chemin)
        p["plan_moyen"] = round(p["duree"] / (p["coupes"] + 1), 2)
        p["lufs"] = loudness(chemin)
        p["planche"] = planche(chemin, os.path.splitext(f)[0], p["duree"], p["fps"])
        p["fichier"] = f
        resultat.append(p)
        print("%-46s %4dx%-4d %5.1fs fps=%-4s coupes=%3d plan=%4.2fs %6s LUFS"
              % (f, p["largeur"], p["hauteur"], p["duree"], p["fps"],
                 p["coupes"], p["plan_moyen"],
                 p["lufs"] if p["lufs"] is not None else "?"), flush=True)

    with open(os.path.join(VEILLE, "analyse2.json"), "w", encoding="utf-8") as fh:
        json.dump(resultat, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
