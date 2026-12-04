"""Lance le serveur LiteLLM sans passer par un .exe.

Pourquoi ce fichier ?
---------------------
Le paquet installe un raccourci `litellm.exe` dans un dossier utilisateur.
Smart App Control bloque les executables non signes : cet .exe est donc
inutilisable sur cette machine. Python, lui, est signe et autorise.

`litellm.proxy.proxy_cli.run_server` est une commande Click : elle lit
directement les arguments de la ligne de commande. Ce script sert donc
uniquement de point d'entree equivalent a `litellm ...`.

Usage :
    py -3.12 scripts\\lancer_litellm.py --config config\\litellm.yaml --port 4000
"""

import sys

from litellm.proxy.proxy_cli import run_server

if __name__ == "__main__":
    try:
        run_server()
    except SystemExit:
        # Click leve SystemExit apres --help : ce n'est pas une erreur.
        raise
    except KeyboardInterrupt:
        sys.exit(0)
