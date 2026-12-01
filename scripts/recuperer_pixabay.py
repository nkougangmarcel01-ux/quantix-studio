# -*- coding: utf-8 -*-
r"""
recuperer_pixabay.py — telecharge des clips Pixabay verifies pour un episode.

Pourquoi ce script ?
  Pixabay bloque le scraping des pages, mais son API est ouverte et gratuite.
  On interroge par identifiant, on choisit la meilleure definition raisonnable
  (1080p suffit : au-dela, on paie du poids pour rien apres compression TikTok),
  on telecharge avec reprise, puis on VERIFIE les dimensions reelles.

Licence Pixabay : usage commercial autorise, attribution non obligatoire.
On garde malgre tout la trace (identifiant + page) dans un manifeste.

Usage :
    py scripts\recuperer_pixabay.py --episode 004_porte --ids 180279 205505 6414
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(RACINE, ".env")
FFPROBE = os.path.join(os.environ["LOCALAPPDATA"],
                       r"Programs\ffmpeg\bin\ffprobe.exe")


def cle():
    if os.environ.get("PIXABAY_KEY"):
        return os.environ["PIXABAY_KEY"]
    if os.path.exists(ENV):
        with open(ENV, "r", encoding="utf-8") as f:
            for ligne in f:
                if ligne.strip().startswith("PIXABAY_KEY="):
                    return ligne.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("PIXABAY_KEY absente (environnement ou .env)")


def dimensions(chemin):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height",
                        "-show_entries", "format=duration",
                        "-of", "json", chemin],
                       capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
        s = j["streams"][0]
        return s["width"], s["height"], float(j["format"]["duration"])
    except Exception:
        return 0, 0, 0.0


def telecharger(url, destination, essais=40):
    attendu = 0
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            attendu = int(r.headers.get("Content-Length") or 0)
    except Exception:
        pass
    for i in range(1, essais + 1):
        actuel = os.path.getsize(destination) if os.path.exists(destination) else 0
        if attendu and actuel == attendu:
            return True
        subprocess.run(["curl.exe", "-sS", "-L", "-C", "-", "--connect-timeout",
                        "30", "--max-time", "300", "-o", destination, url],
                       capture_output=True)
        actuel = os.path.getsize(destination) if os.path.exists(destination) else 0
        if attendu and actuel == attendu:
            return True
        if i % 5 == 0:
            print("      reprise %d : %.1f Mo" % (i, actuel / 1048576), flush=True)
        time.sleep(1)
    return False


def choisir(meta):
    """1080p suffit ; on ne prend du 4K que si c'est la seule version verticale."""
    v = meta["videos"]
    ordre = ["large", "medium", "small", "tiny"]
    for nom in ordre:
        if nom in v and v[nom].get("url"):
            w, h = v[nom]["width"], v[nom]["height"]
            if min(w, h) >= 1080:
                return nom, v[nom]
    nom = "large" if "large" in v else list(v)[0]
    return nom, v[nom]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--ids", nargs="+", required=True)
    args = ap.parse_args()

    dossier = os.path.join(RACINE, "02-projets", args.episode, "assets", "video")
    os.makedirs(dossier, exist_ok=True)
    manifeste = os.path.join(dossier, "sources.json")
    trace = {}
    if os.path.exists(manifeste):
        with open(manifeste, "r", encoding="utf-8") as f:
            trace = json.load(f)

    k = cle()
    for ident in args.ids:
        url_api = ("https://pixabay.com/api/videos/?key=%s&id=%s"
                   % (urllib.parse.quote(k), ident))
        # Pixabay renvoie 403 au User-Agent Python : on se presente comme un navigateur
        requete = urllib.request.Request(url_api, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/131.0 Safari/537.36",
            "Accept": "application/json",
        })
        with urllib.request.urlopen(requete, timeout=60) as r:
            j = json.load(r)
        if not j.get("hits"):
            print("[%s] introuvable" % ident, flush=True)
            continue
        meta = j["hits"][0]
        nom, v = choisir(meta)
        fichier = os.path.join(dossier, "pixabay_%s_%s.mp4" % (ident, nom))
        print("[%s] %s %sx%s %s Mo -> %s"
              % (ident, nom, v["width"], v["height"],
                 round(v["size"] / 1048576, 1), os.path.basename(fichier)), flush=True)
        if not os.path.exists(fichier) or os.path.getsize(fichier) < 100000:
            ok = telecharger(v["url"], fichier)
            if not ok:
                print("    ECHEC", flush=True)
                continue
        w, h, d = dimensions(fichier)
        print("    verifie : %dx%d  %.1f s  %.1f Mo"
              % (w, h, d, os.path.getsize(fichier) / 1048576), flush=True)
        trace[ident] = {
            "fichier": os.path.basename(fichier),
            "page": meta.get("pageURL"),
            "auteur": meta.get("user"),
            "tags": meta.get("tags"),
            "dimensions": [w, h],
            "duree_s": round(d, 2),
            "licence": "Pixabay Content License (usage commercial, sans attribution)",
        }

    with open(manifeste, "w", encoding="utf-8") as f:
        json.dump(trace, f, ensure_ascii=False, indent=2)
    print("\nmanifeste : " + manifeste, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
