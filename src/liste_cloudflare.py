"""Liste les modeles Cloudflare qui acceptent une image en entree.

Pourquoi ? Le modele vision prevu renvoie 403 : il faut savoir quels modeles
sont reellement autorises sur ce compte, sans en deviner un au hasard.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
from router_ia import charger_env  # noqa: E402


def main() -> int:
    charger_env(os.path.join(RACINE, ".env"))
    compte = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    jeton = os.environ["CLOUDFLARE_API_TOKEN"]

    url = f"https://api.cloudflare.com/client/v4/accounts/{compte}/ai/models/search?per_page=200"
    requete = urllib.request.Request(url, headers={"Authorization": f"Bearer {jeton}"})
    with urllib.request.urlopen(requete, timeout=90) as reponse:
        donnees = json.loads(reponse.read().decode("utf-8"))

    modeles = donnees.get("result") or []
    print(f"modeles visibles par ce jeton : {len(modeles)}")
    for modele in modeles:
        tache = (modele.get("task") or {}).get("name", "")
        if "image" in tache.lower() or "vision" in tache.lower():
            print(f"  {modele['name']:55s} | {tache}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
