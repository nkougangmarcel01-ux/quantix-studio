"""Teste chaque alias de la passerelle et dit QUI a reellement repondu.

Pourquoi ce script ?
--------------------
Un routeur qui bascule est invisible par nature : quand tout va bien, on ne
sait pas si c'est Gemini ou Groq qui a repondu. Ce script interroge la
passerelle pour chaque alias et affiche le champ `model` renvoye par LiteLLM,
qui contient le vrai modele upstream. On verifie donc le routage au lieu de
le supposer.

Usage :
    py -3.12 src\\test_pool.py
    py -3.12 src\\test_pool.py --alias coder
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402

BASE = "http://127.0.0.1:4000"
ALIAS_DEFAUT = ["coder", "redacteur", "analyste", "vision"]


def appeler(alias: str, question: str, cle: str | None) -> dict:
    """Envoie une requete minimale et renvoie la reponse decodee."""
    corps = {
        "model": alias,
        "messages": [{"role": "user", "content": question}],
        "max_tokens": 60,
        "stream": False,
    }
    requete = urllib.request.Request(
        f"{BASE}/v1/chat/completions",
        data=json.dumps(corps).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {cle}"} if cle else {}),
        },
    )
    with urllib.request.urlopen(requete, timeout=90) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Test des alias de la passerelle")
    parser.add_argument("--alias", action="append", choices=ALIAS_DEFAUT,
                        help="alias a tester (repetable)")
    parser.add_argument("--question", default="Reponds uniquement par OK.")
    arguments = parser.parse_args()

    charger_env(os.path.join(RACINE, ".env"))
    cle = os.environ.get("LITELLM_MASTER_KEY") or None
    alias = arguments.alias or ALIAS_DEFAUT

    echecs = 0
    for nom in alias:
        debut = time.perf_counter()
        try:
            reponse = appeler(nom, arguments.question, cle)
            duree = time.perf_counter() - debut
            # `model` = modele upstream reellement utilise par LiteLLM.
            upstream = reponse.get("model", "?")
            texte = (reponse["choices"][0]["message"].get("content") or "").strip()
            print(f"[OK]    {nom:10s} en {duree:5.1f} s")
            print(f"        repondu par : {upstream}")
            print(f"        texte       : {texte[:80]!r}")
        except urllib.error.HTTPError as erreur:
            echecs += 1
            detail = erreur.read().decode("utf-8", "replace")[:300]
            print(f"[ECHEC] {nom:10s} HTTP {erreur.code}")
            print(f"        {detail}")
        except Exception as erreur:  # passerelle eteinte, timeout...
            echecs += 1
            print(f"[ECHEC] {nom:10s} {type(erreur).__name__} : {erreur}")

    print()
    if echecs:
        print(f"{echecs} alias sur {len(alias)} ont echoue.")
        return 1
    print("Tous les alias ont repondu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
