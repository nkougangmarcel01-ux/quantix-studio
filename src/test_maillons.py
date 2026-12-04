"""Verifie chaque maillon de la chaine de repli, un par un.

Pourquoi ? `test_pool.py` prouve que l'alias repond, pas QUE le repli a servi.
Ici on appelle directement chaque alias de secours a travers le Router de
LiteLLM : si celui de Cloudflare repond, c'est que l'URL et le jeton sont
correctement resolus depuis le YAML.

Usage :
    py -3.12 src\\test_maillons.py
    py -3.12 src\\test_maillons.py --seulement coder
"""

from __future__ import annotations

import argparse
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402

MAILLONS = {
    "coder": ["coder", "coder-repli", "coder-repli2", "coder-repli3", "coder-repli4"],
    "redacteur": ["redacteur", "redacteur-repli", "redacteur-repli2",
                  "redacteur-repli3", "redacteur-repli4"],
    "analyste": ["analyste", "analyste-repli", "analyste-repli2",
                 "analyste-repli3", "analyste-repli4"],
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Test maillon par maillon")
    parser.add_argument("--seulement", default=None, help="coder, redacteur ou analyste")
    arguments = parser.parse_args()

    charger_env(os.path.join(RACINE, ".env"))
    from passerelle import construire_routeur

    routeur, _ = construire_routeur()
    familles = ([arguments.seulement] if arguments.seulement else list(MAILLONS))

    echecs = 0
    for famille in familles:
        print(f"\n=== {famille} ===")
        for maillon in MAILLONS[famille]:
            try:
                reponse = routeur.completion(
                    model=maillon,
                    messages=[{"role": "user", "content": "Reponds uniquement: OK"}],
                    max_tokens=300,
                    timeout=90,
                )
                texte = (reponse.choices[0].message.content or "").strip()
                print(f"  [OK]    {maillon:18s} -> {reponse.model:46s} {texte[:20]!r}")
            except Exception as erreur:
                echecs += 1
                print(f"  [ECHEC] {maillon:18s} -> {type(erreur).__name__}: {str(erreur)[:120]}")

    print()
    print("Tous les maillons repondent." if not echecs else f"{echecs} maillon(s) en echec.")
    return 0 if not echecs else 1


if __name__ == "__main__":
    sys.exit(main())
