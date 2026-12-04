"""Passerelle locale : un seul point d'entree OpenAI pour plusieurs fournisseurs.

Pourquoi ne pas utiliser le serveur officiel `litellm --config` ?
----------------------------------------------------------------
Ses dependances (extra "proxy") pesent 80 a 150 Mo : prisma, psycopg,
polars, azure-*, google-cloud-*, base PostgreSQL, panneau d'administration,
facturation. Sur une connexion mobile a 20 Ko/s, c'est plusieurs heures pour
des fonctions inutiles ici. Surtout : ces paquets servent a gerer des
utilisateurs et de la comptabilite, pas a router une requete.

Ce que fait ce fichier, et rien de plus :
  1. il lit `config/litellm.yaml` (memes alias : coder, redacteur...) ;
  2. il construit un `Router` LiteLLM, qui gere la bascule sur 429, les
     nouvelles tentatives et la mise en quarantaine d'un fournisseur ;
  3. il expose trois routes compatibles OpenAI, que OpenCode sait appeler.

Ce n'est pas une reimplementation de LiteLLM : le routage, la traduction des
formats et la lecture des quotas restent assures par LiteLLM.

Usage :
    py -3.12 src\\passerelle.py
    py -3.12 src\\passerelle.py --port 4000
"""

from __future__ import annotations

import argparse
import os
import sys

import yaml
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

# Le dossier src/ contient deja charger_env (lecture de .env).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from router_ia import charger_env  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RACINE, "config", "litellm.yaml")

ROUTEUR = None
ALIAS: list[str] = []

from contextlib import asynccontextmanager  # noqa: E402


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    """Prepare le routeur au demarrage, le libere a l'arret."""
    global ROUTEUR, ALIAS
    charger_env(os.path.join(RACINE, ".env"))
    ROUTEUR, ALIAS = construire_routeur()
    print(f"alias exposes : {', '.join(ALIAS)}", flush=True)
    yield
    ROUTEUR = None


app = FastAPI(title="Passerelle LiteLLM locale", version="1.0",
              lifespan=cycle_de_vie)


# ---------------------------------------------------------------------------
# 1. Construction du routeur a partir du YAML
# ---------------------------------------------------------------------------


def construire_routeur():
    """Lit le YAML et renvoie (Router, liste des alias)."""
    import litellm
    from litellm import Router

    with open(CONFIG, "r", encoding="utf-8") as fichier:
        reglages = yaml.safe_load(fichier)

    # drop_params : on retire les parametres qu'un modele ne comprend pas au
    # lieu de renvoyer une erreur. Indispensable en melangeant les fournisseurs.
    litellm.drop_params = bool(
        (reglages.get("litellm_settings") or {}).get("drop_params", True))
    # Les prompts ne doivent pas finir dans des journaux.
    litellm.turn_off_message_logging = True

    liste = []
    alias = []
    for entree in reglages.get("model_list", []):
        nom = entree["model_name"]
        liste.append({"model_name": nom, "litellm_params": entree["litellm_params"]})
        # Les alias "-repli" servent uniquement a la bascule : inutile de les
        # proposer comme modeles a OpenCode.
        if nom not in alias and not nom.endswith("-repli") and "-repli" not in nom:
            alias.append(nom)

    reglages_routeur = reglages.get("router_settings") or {}
    routeur = Router(
        model_list=liste,
        routing_strategy=reglages_routeur.get("routing_strategy", "simple-shuffle"),
        num_retries=reglages_routeur.get("num_retries", 0),
        cooldown_time=reglages_routeur.get("cooldown_time", 60),
        allowed_fails=reglages_routeur.get("allowed_fails", 3),
        # Ordre de repli impose par le YAML : LiteLLM essaie chaque alias listé
        # l'un apres l'autre quand le precedent echoue (429, panne, timeout).
        fallbacks=reglages_routeur.get("fallbacks", []),
    )
    return routeur, alias


# ---------------------------------------------------------------------------
# 2. Verification de la cle locale
# ---------------------------------------------------------------------------


def autorise(requete: Request) -> bool:
    """Le port 4000 n'est ouvert qu'a la machine, mais on verifie quand meme.

    Sans cle maitresse definie, la passerelle accepte tout : pratique pour un
    premier test, a eviter si d'autres programmes tournent sur le PC.
    """
    attendu = os.environ.get("LITELLM_MASTER_KEY")
    if not attendu:
        return True
    entete = requete.headers.get("authorization", "")
    return entete.replace("Bearer ", "").strip() == attendu


# ---------------------------------------------------------------------------
# 3. Routes compatibles OpenAI
# ---------------------------------------------------------------------------


@app.get("/health/readiness")
def sante():
    return {"status": "ok", "alias": ALIAS}


@app.get("/v1/models")
def modeles():
    """La liste que OpenCode affichera dans /models."""
    return {
        "object": "list",
        "data": [
            {"id": nom, "object": "model", "owned_by": "local-passerelle"}
            for nom in ALIAS
        ],
    }


@app.post("/v1/chat/completions")
async def completions(requete: Request):
    if not autorise(requete):
        return JSONResponse({"error": {"message": "cle invalide"}}, status_code=401)

    corps = await requete.json()
    modele = corps.get("model")
    stream = bool(corps.get("stream"))

    if modele not in ALIAS:
        return JSONResponse(
            {"error": {"message": f"alias inconnu : {modele}",
                       "type": "invalid_request_error"}},
            status_code=404,
        )

    # On transmet tout sauf "model" (nom d'alias local) et "stream".
    # Les autres champs (messages, tools, temperature...) sont ceux d'OpenAI :
    # LiteLLM les traduit pour chaque fournisseur.
    parametres = {cle: valeur for cle, valeur in corps.items()
                  if cle not in ("model", "stream")}

    try:
        if not stream:
            reponse = await ROUTEUR.acompletion(model=modele, **parametres)
            return JSONResponse(content=reponse.model_dump())

        flux = await ROUTEUR.acompletion(model=modele, stream=True, **parametres)

        async def evenements():
            # Format SSE : "data: {json}" puis un marqueur de fin.
            async for morceau in flux:
                yield f"data: {morceau.model_dump_json()}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(evenements(), media_type="text/event-stream")

    except Exception as erreur:  # quota epuise, cle absente, panne reseau
        # On renvoie une erreur au format OpenAI : OpenCode l'affichera telle
        # quelle au lieu d'un ecran vide.
        return JSONResponse(
            {"error": {"message": str(erreur)[:500],
                       "type": "passerelle_error"}},
            status_code=502,
        )


# ---------------------------------------------------------------------------
# 4. Lancement
# ---------------------------------------------------------------------------


def main() -> int:
    import logging
    import uvicorn

    parser = argparse.ArgumentParser(description="Passerelle LiteLLM locale")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4000)
    arguments = parser.parse_args()

    # Journal fichier : lancee par une tache planifiee, la passerelle n'a pas de
    # console. Sans ce fichier, une erreur de demarrage serait invisible.
    journal = os.path.join(RACINE, "06-travail", "blender_setup", "passerelle.log")
    os.makedirs(os.path.dirname(journal), exist_ok=True)
    logging.basicConfig(
        filename=journal,
        level=logging.INFO,
        format="%(asctime)s  %(levelname)s  %(message)s",
        encoding="utf-8",
    )
    logging.info("demarrage demandee sur %s:%s", arguments.host, arguments.port)

    try:
        # log_config=None : uvicorn ecrit dans le logger racine, donc dans le
        # fichier ci-dessus, au lieu de la sortie standard.
        uvicorn.run(app, host=arguments.host, port=arguments.port,
                    log_level="warning", log_config=None)
    except Exception:
        logging.exception("arret sur erreur")
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
