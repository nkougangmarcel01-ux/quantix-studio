# -*- coding: utf-8 -*-
r"""
recuperer_hdri.py — télécharge un HDRI de studio depuis Poly Haven (CC0).

Un HDRI est une photo à 360° de la lumière réelle. Posé dans la scène, il sert
de source d'éclairage ET de reflet : c'est ce qui fait qu'un métal ressemble à
du métal au lieu de ressembler à du plastique.

Résolution 2k : suffisante pour des reflets nets, et ~4 Mo au lieu de ~40 Mo.
"""

import json
import os
import urllib.request

API = "https://api.polyhaven.com/files/"
ASSET = "studio_small_09"
DOSSIER = r"C:\Users\L15\Studio\05-outils\bibliotheques\hdri"
ENTETES = {"User-Agent": "Blender/4.5 studio"}


def url_du_hdri():
    """Interroge l'API et retourne l'URL du fichier .hdr en 2k."""
    requete = urllib.request.Request(API + ASSET, headers=ENTETES)
    with urllib.request.urlopen(requete, timeout=60) as reponse:
        donnees = json.load(reponse)
    hdri = donnees["hdri"]["2k"]["hdr"]
    return hdri["url"], hdri["size"]


def telecharger(url, taille, cible):
    print("telechargement de %.1f Mo..." % (taille / 1048576), flush=True)
    requete = urllib.request.Request(url, headers=ENTETES)
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        with open(cible, "wb") as fichier:
            while True:
                bloc = reponse.read(65536)
                if not bloc:
                    break
                fichier.write(bloc)


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    url, taille = url_du_hdri()
    cible = os.path.join(DOSSIER, ASSET + "_2k.hdr")
    if os.path.exists(cible) and os.path.getsize(cible) > taille * 0.95:
        print("deja present : %s" % cible)
        return 0
    telecharger(url, taille, cible)
    print("enregistre : %s (%.1f Mo)"
          % (cible, os.path.getsize(cible) / 1048576))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
