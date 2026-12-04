"""Diagnostic : quel format d'image Cloudflare accepte-t-il ?

Trois formats sont envoyes au modele moondream, un seul devrait passer :
  1. image_url avec une data URI base64 (format OpenAI) ;
  2. image_url avec une URL https publique ;
  3. champ "image" en tableau d'octets (format historique Workers AI).

On affiche le corps complet de chaque erreur : c'est lui qui dit la verite.

Usage :
    py -3.12 src\\diag_vision.py
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402

IMAGE = os.path.join(RACINE, ".venv-graphics", "Lib", "site-packages", "playwright",
                     "driver", "package", "lib", "server", "chromium", "appIcon.png")
MODELE = "@cf/moondream/moondream3.1-9B-A2B"
TEXTE = "Decris cette image en une phrase."


def envoyer(url: str, jeton: str, corps: dict) -> None:
    donnees = json.dumps(corps).encode("utf-8")
    requete = urllib.request.Request(
        url, data=donnees,
        headers={"Authorization": f"Bearer {jeton}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=120) as reponse:
            print("   OK ->", reponse.read().decode("utf-8")[:300])
    except urllib.error.HTTPError as erreur:
        print(f"   HTTP {erreur.code} ->", erreur.read().decode("utf-8", "replace")[:400])
    except Exception as erreur:
        print(f"   {type(erreur).__name__}: {erreur}")


def main() -> int:
    charger_env(os.path.join(RACINE, ".env"))
    compte = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    jeton = os.environ["CLOUDFLARE_API_TOKEN"]
    base = f"https://api.cloudflare.com/client/v4/accounts/{compte}/ai"

    with open(IMAGE, "rb") as fichier:
        octets = fichier.read()
    encodee = base64.b64encode(octets).decode("ascii")

    print("1. format OpenAI, data URI base64")
    envoyer(f"{base}/v1/chat/completions", jeton, {
        "model": MODELE,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": TEXTE},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encodee}"}},
        ]}],
        "max_tokens": 200,
    })

    print("\n2. format OpenAI, URL publique")
    envoyer(f"{base}/v1/chat/completions", jeton, {
        "model": MODELE,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": TEXTE},
            {"type": "image_url",
             "image_url": {"url": "https://developers.cloudflare.com/favicon.png"}},
        ]}],
        "max_tokens": 200,
    })

    print("\n3. format historique Workers AI (octets bruts)")
    envoyer(f"{base}/run/{MODELE}", jeton, {
        "image": list(octets[:2000]),
        "prompt": TEXTE,
    })

    return 0


if __name__ == "__main__":
    sys.exit(main())
