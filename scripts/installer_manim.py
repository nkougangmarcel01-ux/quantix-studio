# -*- coding: utf-8 -*-
r"""
installer_manim.py — installation de Manim sur une connexion tres instable.

Constat mesure : ~7 Ko/s vers files.pythonhosted.org, coupures toutes les
~60 s. Les 80 Mo de roues demandent donc plusieurs heures.

Strategie :
  - le venv est cree avec --system-site-packages : numpy (deja installe en
    global) est reutilise, ce qui evite 16 Mo et une requete PyPI qui echoue ;
  - chaque roue est telechargee separement avec curl -C - (reprise a l'octet) ;
  - chaque tentative est courte (120 s) mais on en fait beaucoup : la vitesse
    lente n'est plus un echec, juste de la patience ;
  - a la fin, pip installe depuis le dossier local, sans reseau.

Relançable autant de fois que necessaire : les fichiers deja complets sont
ignores.

Usage :
    py scripts\installer_manim.py
"""

import json
import os
import subprocess
import sys
import time
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROUES = os.path.join(RACINE, "06-travail", "roues_manim")
VENV = os.path.join(RACINE, ".venv-manim")
RAPPORT = os.path.join(os.environ.get("TEMP", "."), "manim_report.json")
CURL = "curl.exe"


def taille_distante(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return -1


def liste_roues():
    if not os.path.exists(RAPPORT):
        raise SystemExit("rapport pip introuvable : " + RAPPORT)
    with open(RAPPORT, "r", encoding="utf-8") as f:
        j = json.load(f)
    roues = []
    for it in j["install"]:
        nom = it["metadata"]["name"]
        if nom.lower() == "numpy":
            continue                      # fourni par le Python global
        roues.append((nom, it["download_info"]["url"]))
    return roues


def telecharger(nom, url, essais=400):
    """Telecharge avec reprise. Chaque tentative dure au plus 120 s."""
    fichier = os.path.join(ROUES, url.split("/")[-1])
    attendu = taille_distante(url)
    dernier = -1
    for i in range(1, essais + 1):
        actuel = os.path.getsize(fichier) if os.path.exists(fichier) else 0
        if attendu > 0 and actuel == attendu:
            return fichier, True
        if attendu > 0 and actuel > attendu:
            os.remove(fichier)
            actuel = 0
        cmd = [CURL, "-sS", "-L", "-C", "-", "--connect-timeout", "30",
               "--max-time", "120", "-o", fichier, url]
        subprocess.run(cmd, capture_output=True, text=True)
        actuel = os.path.getsize(fichier) if os.path.exists(fichier) else 0
        if actuel != dernier:
            pct = (100.0 * actuel / attendu) if attendu > 0 else 0
            print("    %-14s %5.1f %%  %d/%d" %
                  (nom, pct, actuel, attendu), flush=True)
            dernier = actuel
        if attendu > 0 and actuel == attendu:
            return fichier, True
        time.sleep(2)
    return fichier, False


def main():
    os.makedirs(ROUES, exist_ok=True)
    python_venv = os.path.join(VENV, "Scripts", "python.exe")

    if not os.path.exists(python_venv):
        print("creation du venv (avec acces au numpy global)...", flush=True)
        subprocess.run([sys.executable, "-m", "venv",
                        "--system-site-packages", VENV], check=True)

    roues = liste_roues()
    print("=== %d roues, total ~80 Mo ===" % len(roues), flush=True)

    restants = 0
    for nom, url in roues:
        chemin, ok = telecharger(nom, url)
        if not ok:
            restants += 1
            print("    INCOMPLET : %s" % nom, flush=True)

    if restants:
        print("\n%d roue(s) incomplete(s). Relance le script pour reprendre."
              % restants, flush=True)
        return 2

    print("\n=== installation depuis le dossier local ===", flush=True)
    r = subprocess.run([python_venv, "-m", "pip", "install", "--no-index",
                        "--find-links", ROUES, "manim"],
                       capture_output=True, text=True)
    print(r.stdout[-2500:])
    if r.returncode != 0:
        print(r.stderr[-2500:])
        return 3

    r = subprocess.run([python_venv, "-c",
                        "import manim, numpy, scipy; "
                        "print('manim', manim.__version__); "
                        "print('numpy', numpy.__version__); "
                        "print('scipy', scipy.__version__)"],
                       capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[-600:])

    s = 0
    for base, _, fichiers in os.walk(VENV):
        for f in fichiers:
            try:
                s += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    print("taille installee : %.0f Mo" % (s / 1048576))
    return 0


if __name__ == "__main__":
    sys.exit(main())
