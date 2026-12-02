# -*- coding: utf-8 -*-
r"""
telecharger_veille.py — téléchargement résistant aux coupures DNS/VPN.

Contexte : la liaison passe par un tunnel (ProTUN). Le DNS tombe par rafales,
ce qui fait échouer yt-dlp même avec ses propres tentatives internes.

Principe :
  1. avant chaque essai, je vérifie le DNS moi-même (socket) ;
  2. si le DNS est tombé, j'attends sans lancer yt-dlp (économie de temps) ;
  3. sinon, j'appelle yt-dlp avec --continue : il reprend au dernier octet ;
  4. une vidéo déjà complète est sautée ;
  5. je boucle jusqu'à ce que tout soit là, ou jusqu'à épuisement du budget.

Aucune création : ce script ne produit que des fichiers de veille dans
06-travail\veille2.
"""

import os
import socket
import subprocess
import sys
import time

RACINE = r"C:\Users\L15\Studio"
SORTIE = os.path.join(RACINE, "06-travail", "veille2")
JOURNAL = os.path.join(SORTIE, "telechargement.log")

VIDEOS = [
    ("stellasciences", "7579667333547838742"),
    ("stellasciences", "7580784681226931478"),
    ("stellasciences", "7580418359607495958"),
    ("zee_famm", "7714041916622490913"),
    ("zee_famm", "7713565843237375271"),
    ("zee_famm", "7712893941401554215"),
]

HOTES = ["www.tiktok.com", "v16-webapp-prime.tiktok.com"]
TENTATIVES_MAX = 40       # par vidéo
ATTENTE_DNS = 20          # secondes quand le DNS est muet
ATTENTE_ECHEC = 25        # secondes après un échec de yt-dlp


def journaliser(message):
    ligne = "%s  %s" % (time.strftime("%H:%M:%S"), message)
    print(ligne, flush=True)
    with open(JOURNAL, "a", encoding="utf-8") as fh:
        fh.write(ligne + "\n")


def dns_ok():
    """Vrai si au moins un hôte TikTok se résout. Test volontairement court :
    un DNS mort répond en erreur immédiate, un DNS lent se traduit par un timeout."""
    for hote in HOTES:
        try:
            socket.setdefaulttimeout(5)
            socket.getaddrinfo(hote, 443)
            return True
        except socket.gaierror:
            continue
        except OSError:
            continue
    return False


def deja_complet(compte, ident):
    chemin = os.path.join(SORTIE, "%s_%s.mp4" % (compte, ident))
    # 1 Mo est un plancher de sécurité : plus petit, le fichier est un résidu.
    return os.path.exists(chemin) and os.path.getsize(chemin) > 1_000_000


def telecharger(compte, ident):
    url = "https://www.tiktok.com/@%s/video/%s" % (compte, ident)
    cible = os.path.join(SORTIE, "%s_%s.%%(ext)s" % (compte, ident))
    commande = [
        sys.executable, "-m", "yt_dlp",
        "--no-warnings", "--continue",
        "--retries", "15", "--fragment-retries", "15",
        "--retry-sleep", "4", "--socket-timeout", "25",
        "-f", "mp4/best",
        "-o", cible,
        "--cookies-from-browser", "firefox",
        url,
    ]
    r = subprocess.run(commande, capture_output=True, text=True, errors="replace")
    return r.returncode, (r.stderr or "")[-300:]


def main():
    os.makedirs(SORTIE, exist_ok=True)
    journaliser("=== demarrage (%d videos) ===" % len(VIDEOS))
    for compte, ident in VIDEOS:
        nom = "%s_%s" % (compte, ident)
        if deja_complet(compte, ident):
            journaliser("%s : deja complet, ignore" % nom)
            continue
        for essai in range(1, TENTATIVES_MAX + 1):
            if not dns_ok():
                journaliser("%s essai %d : DNS muet, pause %ds"
                            % (nom, essai, ATTENTE_DNS))
                time.sleep(ATTENTE_DNS)
                continue
            journaliser("%s essai %d : telechargement..." % (nom, essai))
            code, fin = telecharger(compte, ident)
            if code == 0 and deja_complet(compte, ident):
                mo = os.path.getsize(os.path.join(SORTIE, nom + ".mp4")) / 1048576
                journaliser("%s : TERMINE (%.1f Mo)" % (nom, mo))
                break
            journaliser("%s essai %d : echec (code %d) %s"
                        % (nom, essai, code, fin.replace("\n", " ")[-160:]))
            time.sleep(ATTENTE_ECHEC)
        else:
            journaliser("%s : ABANDON apres %d essais" % (nom, TENTATIVES_MAX))
    journaliser("=== fin ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
