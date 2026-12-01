# -*- coding: utf-8 -*-
r"""
verifier.py — les 5 controles obligatoires d'un rendu, en une commande.

Un audit par IA ne suffit pas (elle a deja hallucine un trou audio inexistant).
Ce script mesure, il ne devine pas :

  1. duree audio REELLEMENT decodee (pas la duree annoncee par le conteneur)
  2. nombre et derniere position des paquets audio
  3. presence des cartons, comptes PAR COULEUR (le cyan a une luminance de 161,
     sous le seuil « clair » : un seuil de luminosite donne de faux negatifs)
  4. loudness integree et crete
  5. resolution et cadence

Usage :
    py src\verifier.py --episode ep_002_iss
    py src\verifier.py --fichier 03-exports\002_iss_v4.mp4
"""

import argparse
import importlib
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")
FFPROBE = FFMPEG.replace("ffmpeg.exe", "ffprobe.exe")


def _sortie(cmd):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def mesurer(chemin, cartons=None, dossier=None):
    dossier = dossier or os.path.join(os.path.dirname(chemin), "_verif")
    os.makedirs(dossier, exist_ok=True)
    pbs = []

    # 1 — duree reelle de l'audio
    pcm = os.path.join(dossier, "audio.pcm")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", chemin, "-ac", "1",
                    "-ar", "8000", "-f", "s16le", pcm], check=True)
    d_audio = os.path.getsize(pcm) / 16000.0

    # 5 — specifications
    info = _sortie([FFPROBE, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,r_frame_rate",
                    "-of", "csv=p=0", chemin]).strip().split(",")
    largeur, hauteur = int(info[0]), int(info[1])
    fps = info[2]

    d_video = float(_sortie([FFPROBE, "-v", "error", "-show_entries",
                             "format=duration", "-of", "csv=p=0", chemin]).strip().replace(",", "."))
    if abs(d_audio - d_video) > 0.10:
        pbs.append(f"audio {d_audio:.2f} s != video {d_video:.2f} s")

    # 2 — paquets audio
    pk = _sortie([FFPROBE, "-v", "error", "-select_streams", "a:0",
                  "-show_entries", "packet=pts_time", "-of", "csv=p=0", chemin]).split()
    pk = [float(x) for x in pk if x.strip()]
    if not pk:
        pbs.append("aucun paquet audio")
    elif pk[-1] < d_video - 0.10:
        pbs.append(f"audio s'arrete a {pk[-1]:.2f} s (video {d_video:.2f} s)")

    # 3 — cartons, comptes par couleur
    visibles = 0
    detail = []
    if cartons:
        for c in cartons:
            # on evite la fin : le fondu assombrit tout, y compris le texte
            t = min((c.t0 + c.t1) / 2, d_video - 0.62)
            img = os.path.join(dossier, f"c_{c.nom}.png")
            subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{t:.3f}",
                            "-i", chemin, "-frames:v", "1", img], check=True)
            a = np.array(Image.open(img).convert("RGB"), dtype=np.int16)
            h = a.shape[0]
            # depuis la v6, les cartons sont dans la bande HAUTE (le bas est
            # occupe par les sous-titres, qui resteraient toujours « presents »)
            bande = a[int(h * 0.10):int(h * 0.23), :, :]
            R, G, B = bande[:, :, 0], bande[:, :, 1], bande[:, :, 2]
            masque = (((R > 150) & (G < 110) & (B < 110))
                      | ((G > 150) & (B > 150) & (R < 130))
                      | ((R > 205) & (G > 205) & (B > 205)))
            part = masque.mean()
            if part < 0.008:
                pbs.append(f"carton {c.nom} absent (t={t:.2f}s, {part*100:.2f} %)")
            else:
                visibles += 1
            detail.append(f"{c.nom} {part*100:5.2f} %")
        if visibles < len(cartons):
            pbs.append(f"cartons visibles : {visibles}/{len(cartons)}")

    # 3 bis — sous-titres : ils doivent etre la la plupart du temps
    presents = 0
    essais = 12
    for i in range(essais):
        t = d_video * (i + 0.5) / essais
        img = os.path.join(dossier, "s_%02d.png" % i)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{t:.3f}",
                        "-i", chemin, "-frames:v", "1", img], check=True)
        a = np.array(Image.open(img).convert("RGB"), dtype=np.int16)
        h = a.shape[0]
        bande = a[int(h * 0.74):int(h * 0.83), :, :]
        R, G, B = bande[:, :, 0], bande[:, :, 1], bande[:, :, 2]
        clair = (((R > 200) & (G > 200) & (B > 200))
                 | ((G > 150) & (B > 150) & (R < 130))).mean()
        if clair > 0.004:
            presents += 1
    detail.append("sous-titres presents a %d/%d instants" % (presents, essais))
    if presents < 8:
        pbs.append("sous-titres trop rares : %d/%d" % (presents, essais))

    # 4 — loudness
    sortie = subprocess.run([FFMPEG, "-hide_banner", "-i", chemin, "-af",
                             "ebur128=peak=true", "-f", "null", "-"],
                            capture_output=True, text=True,
                            encoding="utf-8", errors="replace").stderr
    lufs = crete = None
    for ligne in sortie.splitlines():
        if ligne.strip().startswith("I:"):
            lufs = float(ligne.split()[1])
        if ligne.strip().startswith("Peak:"):
            crete = float(ligne.split()[1])
    if lufs is not None and abs(lufs + 14) > 1.5:
        pbs.append(f"loudness {lufs} LUFS (cible -14)")
    if crete is not None and crete > -1.0:
        pbs.append(f"crete {crete} dBFS (max -1)")

    return {
        "fichier": chemin,
        "duree_video": d_video,
        "duree_audio": d_audio,
        "paquets": len(pk),
        "dernier_paquet": pk[-1] if pk else None,
        "resolution": f"{largeur}x{hauteur}",
        "fps": fps,
        "lufs": lufs,
        "crete": crete,
        "cartons": detail,
        "problemes": pbs,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fichier")
    ap.add_argument("--episode")
    args = ap.parse_args()

    cartons = None
    if args.episode:
        module = importlib.import_module(f"episodes.{args.episode}")
        m = module.creer()
        cartons = m.cartons
        chemin = args.fichier or m.sortie
    elif args.fichier:
        chemin = args.fichier
    else:
        print("Indique --fichier ou --episode")
        sys.exit(1)

    r = mesurer(chemin, cartons)
    print(f"\n=== {os.path.basename(chemin)} ===")
    print(f"  duree video    : {r['duree_video']:.3f} s")
    print(f"  duree audio    : {r['duree_audio']:.3f} s (decodee)")
    print(f"  paquets audio  : {r['paquets']}  dernier a {r['dernier_paquet']}")
    print(f"  resolution     : {r['resolution']}  {r['fps']} fps")
    print(f"  loudness       : {r['lufs']} LUFS  crete {r['crete']} dBFS")
    if r["cartons"]:
        print(f"  cartons        : {len(r['cartons'])} testes")
    if r["problemes"]:
        print("\n  PROBLEMES :")
        for p in r["problemes"]:
            print("   -", p)
        sys.exit(1)
    print("\n  Tout est conforme.")


if __name__ == "__main__":
    main()
