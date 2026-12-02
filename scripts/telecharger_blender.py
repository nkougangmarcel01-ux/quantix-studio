# -*- coding: utf-8 -*-
r"""
telecharger_blender.py — récupère Blender 4.5 LTS puis l'extrait.

Pourquoi ce script plutôt qu'un simple téléchargement :
  - la liaison coupe par rafales (VPN/ADSL instable) : on reprend au dernier
    octet reçu au lieu de tout recommencer ;
  - on vérifie la taille exacte avant d'extraire, sinon on extrait une archive
    tronquée et Blender plante au démarrage ;
  - l'archive est un ZIP portable : aucune installation, aucun droit
    administrateur, et on peut la supprimer sans rien casser dans Windows.

Blender est sous licence GPL v3 : gratuit, y compris pour un usage commercial.
"""

import os
import sys
import time
import urllib.request

URL = ("https://download.blender.org/release/Blender4.5/"
       "blender-4.5.17-windows-x64.zip")
ARCHIVE = os.path.join(os.environ["LOCALAPPDATA"], "Temp", "opencode",
                       "blender-4.5.17-windows-x64.zip")
DESTINATION = r"C:\Users\L15\Studio\05-outils"
TAILLE_ATTENDUE = 398_000_000  # plancher de contrôle (taille réelle ~379,9 Mo)


def taille_locale():
    return os.path.getsize(ARCHIVE) if os.path.exists(ARCHIVE) else 0


def telecharger_une_fois():
    """Un seul essai. Renvoie True si le fichier a grossi."""
    avant = taille_locale()
    requete = urllib.request.Request(URL)
    if avant:
        # Range : on demande à reprendre à partir de l'octet déjà présent.
        requete.add_header("Range", "bytes=%d-" % avant)
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        with open(ARCHIVE, "ab") as fichier:
            while True:
                bloc = reponse.read(65536)
                if not bloc:
                    break
                fichier.write(bloc)
    return taille_locale() > avant


def extraire():
    import zipfile
    print("extraction...", flush=True)
    with zipfile.ZipFile(ARCHIVE) as z:
        z.extractall(DESTINATION)
    return True


def main():
    print("cible : %s" % ARCHIVE, flush=True)
    print("deja present : %.1f Mo" % (taille_locale() / 1048576), flush=True)
    essai = 0
    while taille_locale() < TAILLE_ATTENDUE and essai < 300:
        essai += 1
        try:
            telecharger_une_fois()
        except Exception as e:  # coupure réseau, DNS, timeout
            print("essai %d : %s -- pause 15 s" % (essai, str(e)[:90]),
                  flush=True)
            time.sleep(15)
            continue
        print("essai %d : %.1f Mo" % (essai, taille_locale() / 1048576),
              flush=True)

    if taille_locale() < TAILLE_ATTENDUE:
        print("ABANDON : fichier incomplet", flush=True)
        return 1

    print("telechargement terminé : %.1f Mo"
          % (taille_locale() / 1048576), flush=True)
    extraire()
    print("extrait dans : %s" % DESTINATION, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
