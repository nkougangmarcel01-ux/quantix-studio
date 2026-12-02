# -*- coding: utf-8 -*-
r"""
installer_extensions.py — installe des extensions Blender depuis le catalogue
officiel (extensions.blender.org), sans passer par la commande « sync » qui
échoue sur cette machine.

Principe :
  1. on lit le catalogue déjà téléchargé (extapi.json) ;
  2. on récupère l'URL d'archive de chaque paquet voulu ;
  3. on télécharge le .zip ;
  4. on l'installe avec « blender --command extension install-file ».

Usage : py installer_extensions.py antlandscape atomic_blender_pdb_xyz
"""

import json
import os
import subprocess
import sys
import tempfile
import urllib.request

BLENDER = r"C:\Users\L15\Studio\05-outils\blender-4.5.17-windows-x64\blender.exe"
CATALOGUE = os.path.join(tempfile.gettempdir(), "extapi.json")
DOSSIER = r"C:\Users\L15\Studio\06-travail\blender_setup\extensions"


def charger_catalogue():
    with open(CATALOGUE, encoding="utf-8") as fh:
        return json.load(fh)["data"]


def choisir(data, ident):
    """Garde la version la plus récente du paquet demandé."""
    versions = [e for e in data if e.get("id") == ident]
    if not versions:
        return None
    return max(versions, key=lambda e: e.get("version", "0"))


def telecharger(url, nom, taille_attendue):
    os.makedirs(DOSSIER, exist_ok=True)
    cible = os.path.join(DOSSIER, nom + ".zip")
    if os.path.exists(cible) and abs(os.path.getsize(cible) - taille_attendue) < 1024:
        print("  deja telecharge")
        return cible
    print("  telechargement de %.1f Mo..." % (taille_attendue / 1048576), flush=True)
    # Le serveur renvoie 403 si l'en-tête User-Agent est celui d'urllib.
    requete = urllib.request.Request(
        url, headers={"User-Agent": "Blender/4.5 extensions-installer"})
    with urllib.request.urlopen(requete, timeout=60) as reponse:
        with open(cible, "wb") as fichier:
            while True:
                bloc = reponse.read(65536)
                if not bloc:
                    break
                fichier.write(bloc)
    return cible


def installer(zip_path):
    # -r : dépôt de destination. « user_default » = extensions de l'utilisateur,
    # modifiables, sans toucher à l'installation de Blender.
    r = subprocess.run([BLENDER, "-b", "--command", "extension",
                        "install-file", "-r", "user_default", zip_path],
                       capture_output=True, text=True, errors="replace")
    return r.returncode, (r.stdout or "")[-200:] + (r.stderr or "")[-200:]


def main():
    demandes = sys.argv[1:]
    data = charger_catalogue()
    for ident in demandes:
        paquet = choisir(data, ident)
        if not paquet:
            print("%s : introuvable dans le catalogue" % ident)
            continue
        print("%s (%s, %.1f Mo)" % (paquet["name"], paquet["version"],
                                    paquet.get("archive_size", 0) / 1048576))
        zip_path = telecharger(paquet["archive_url"], ident,
                               paquet.get("archive_size", 0))
        code, sortie = installer(zip_path)
        print("  installation : code %s %s" % (code, sortie.strip()[:120]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
