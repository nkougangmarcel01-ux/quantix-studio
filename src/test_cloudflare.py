"""Teste les modeles Cloudflare Workers AI accessibles avec le jeton du .env.

Pourquoi un script et pas une commande ? Parce que PowerShell ajoute un BOM
a ses fichiers UTF-8 et casse la lecture du JSON. Python gere la requete de
bout en bout : on teste le modele, pas le shell.

Usage :
    py -3.12 src\\test_cloudflare.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402

MODELES = [
    "@cf/openai/gpt-oss-120b",
    "@cf/qwen/qwen3.8-27b",
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    "@cf/zai-org/glm-5.3",
    "@cf/openai/gpt-oss-20b",
]


def main() -> int:
    charger_env(os.path.join(RACINE, ".env"))
    compte = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    jeton = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not compte or not jeton:
        print("CLOUDFLARE_ACCOUNT_ID ou CLOUDFLARE_API_TOKEN absent de .env")
        return 1

    url = f"https://api.cloudflare.com/client/v4/accounts/{compte}/ai/v1/chat/completions"
    retenus = []
    for modele in MODELES:
        corps = json.dumps({
            "model": modele,
            "messages": [{"role": "user", "content": "Reponds uniquement: OK"}],
            "max_tokens": 80,
        }).encode("utf-8")
        requete = urllib.request.Request(
            url, data=corps,
            headers={"Authorization": f"Bearer {jeton}",
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(requete, timeout=90) as reponse:
                donnees = json.loads(reponse.read().decode("utf-8"))
        except Exception as erreur:
            print(f"[ECHEC]  {modele:52s} {type(erreur).__name__}: {erreur}")
            continue

        choix = donnees.get("choices") or []
        if not choix:
            print(f"[VIDE]   {modele:52s} reponse sans 'choices'")
            continue
        contenu = (choix[0]["message"].get("content") or "").strip()
        fin = choix[0].get("finish_reason")
        neutrons = (donnees.get("usage") or {}).get("neurons")
        etat = "OK" if contenu else "VIDE"
        print(f"[{etat:6s}] {modele:52s} fin={fin} neurons={neutrons} -> {contenu[:40]!r}")
        if contenu:
            retenus.append((modele, neutrons))

    print()
    if retenus:
        print("Modeles utilisables comme repli :")
        for modele, neutrons in retenus:
            cout = f"{neutrons:.2f} neurons" if isinstance(neutrons, (int, float)) else "?"
            print(f"  {modele}  ({cout} pour 1 requete courte)")
        print("\nRappel : quota gratuit = 10 000 neurons/jour, tous modeles confondus.")
        return 0
    print("Aucun modele n'a renvoye de texte exploitable.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
