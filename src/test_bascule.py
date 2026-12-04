"""Preuve que la bascule fonctionne reellement.

Pourquoi ce test ?
------------------
Un routeur qui bascule est facile a *declarer* et difficile a *verifier* :
tant que les quotas ne sont pas epuises, on ne voit jamais le repli. Ce
script force donc la panne : le fournisseur principal recoit une cle
volontairement invalide. Si la reponse arrive quand meme, c'est bien le
repli qui a travaille.

Ce test n'utilise pas la passerelle : il parle directement au Router de
LiteLLM, comme le fait la passerelle. Il ne consomme qu'une requete Groq.

Usage :
    py -3.12 src\\test_bascule.py
"""

from __future__ import annotations

import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402


def main() -> int:
    charger_env(os.path.join(RACINE, ".env"))

    if not os.environ.get("GROQ_API_KEY"):
        print("GROQ_API_KEY absente de .env : impossible de tester le repli.")
        return 1

    from litellm import Router

    routeur = Router(
        model_list=[
            {
                "model_name": "principal",
                "litellm_params": {
                    "model": "gemini/gemini-3.5-flash-lite",
                    # Cle fausse : le fournisseur doit refuser.
                    "api_key": "cle-volontairement-fausse",
                },
            },
            {
                "model_name": "secours",
                "litellm_params": {
                    "model": "groq/openai/gpt-oss-20b",
                    "api_key": os.environ["GROQ_API_KEY"],
                },
            },
        ],
        fallbacks=[{"principal": ["secours"]}],
        num_retries=0,
        cooldown_time=5,
    )

    print("appel de 'principal' (cle invalide) — le repli doit prendre le relais...")
    reponse = routeur.completion(
        model="principal",
        messages=[{"role": "user", "content": "Reponds uniquement: OK"}],
        max_tokens=20,
        timeout=60,
    )

    modele = reponse.model
    texte = (reponse.choices[0].message.content or "").strip()
    print(f"repondu par : {modele}")
    print(f"texte       : {texte!r}")

    if "gpt-oss" in modele:
        print("\nBASCULE CONFIRMEE : le repli a repondu a la place d'un principal en panne.")
        return 0
    print("\nINATTENDU : le principal a repondu malgre la cle fausse.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
