"""Verifie deux choses que les autres tests ne couvrent pas.

1. Un modele "raisonneur" (gpt-oss) renvoie-t-il du texte avec un budget de
   jetons realiste ? Avec max_tokens=60 il depense tout dans son raisonnement
   interne et rend une chaine vide — ce n'est pas une panne du routeur.
2. L'alias `vision` de la passerelle accepte-t-il une image encodee en
   base64, comme le fera OpenCode quand il enverra un rendu Blender ?

Note : Cloudflare n'est pas teste ici. Son seul modele Image-to-Text renvoie
429 sur l'offre gratuite (verifie le 04/12/2026) : la vision reste donc sur
Gemini et OpenRouter.

Usage :
    py -3.12 src\\test_vision.py
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import sys
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402

IMAGE = os.path.join(RACINE, "02-projets", "002_iss", "assets", "images",
                     "cupola_interieur.jpg")
BASE_LOCAL = "http://127.0.0.1:4000/v1/chat/completions"


def appel(modele: str, messages: list, max_tokens: int = 400) -> dict:
    """Envoie une requete a la passerelle locale."""
    corps = json.dumps({"model": modele, "messages": messages,
                        "max_tokens": max_tokens}).encode("utf-8")
    requete = urllib.request.Request(
        BASE_LOCAL, data=corps,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(requete, timeout=180) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def resume(donnees: dict) -> tuple[str, str]:
    choix = (donnees.get("choices") or [{}])[0]
    message = choix.get("message") or {}
    return (message.get("content") or "").strip(), choix.get("finish_reason") or "?"


def main() -> int:
    charger_env(os.path.join(RACINE, ".env"))
    echecs = 0

    # --- 1. gpt-oss avec un budget realiste --------------------------------
    print("1. passerelle / coder, max_tokens=400")
    try:
        donnees = appel("coder", [{"role": "user", "content": "Dis bonjour en 5 mots."}], 400)
        texte, fin = resume(donnees)
        print(f"   modele={donnees.get('model')} fin={fin} texte={texte[:70]!r}")
        if not texte:
            echecs += 1
            print("   [!] reponse vide alors que le budget etait suffisant")
    except Exception as erreur:
        echecs += 1
        print(f"   [!] {type(erreur).__name__}: {erreur}")

    # --- 2. alias vision sur une image reelle ------------------------------
    print("\n2. passerelle / vision, image reelle")
    if not os.path.exists(IMAGE):
        print(f"   image introuvable : {IMAGE}")
        echecs += 1
    else:
        type_mime = mimetypes.guess_type(IMAGE)[0] or "image/jpeg"
        with open(IMAGE, "rb") as fichier:
            encodee = base64.b64encode(fichier.read()).decode("ascii")
        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": "Decris cette image en une phrase."},
                {"type": "image_url",
                 "image_url": {"url": f"data:{type_mime};base64,{encodee}"}},
            ],
        }]
        try:
            donnees = appel("vision", messages, 300)
            texte, fin = resume(donnees)
            print(f"   modele={donnees.get('model')} fin={fin}")
            print(f"   texte={texte[:160]!r}")
            if not texte:
                echecs += 1
                print("   [!] vide")
        except Exception as erreur:
            echecs += 1
            print(f"   [!] {type(erreur).__name__}: {erreur}")

    print()
    print("OK" if not echecs else f"{echecs} verification(s) en echec")
    return 0 if not echecs else 1


if __name__ == "__main__":
    sys.exit(main())
