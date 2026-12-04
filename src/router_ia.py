"""Routeur d'IA : un seul point d'entree vers plusieurs fournisseurs.

Pourquoi ce fichier ?
---------------------
Chaque fournisseur (Google, Groq, Mistral...) a sa propre syntaxe et son propre
quota gratuit. Sans couche d'abstraction, changer de fournisseur = reecrire le
code. LiteLLM uniformise les appels ; ce fichier ajoute par-dessus la seule
chose que LiteLLM ne devine pas : *quelle tache merite quel modele*, et *dans
quel ordre basculer quand un quota est epuise*.

Utilisation
-----------
    py -3.12 src\\router_ia.py "Explique la pression cabine" --tache redaction

Les cles se lisent dans les variables d'environnement (ou dans .env) :
    GEMINI_API_KEY, GROQ_API_KEY, MISTRAL_API_KEY, OPENROUTER_API_KEY

Aucune cle n'est ecrite dans ce fichier : il est versionne sur GitHub.
"""

from __future__ import annotations

import argparse
import os
import sys

# ---------------------------------------------------------------------------
# 1. Lecture facultative du fichier .env
# ---------------------------------------------------------------------------
# LiteLLM lit deja les variables d'environnement. On ajoute la lecture de .env
# pour eviter de redefinir les cles a chaque ouverture de terminal.
# Le format .env est trivial (CLE=valeur), inutile d'imposer une dependance.


def charger_env(chemin: str = ".env") -> None:
    """Copie les paires CLE=valeur de .env dans l'environnement du processus."""
    if not os.path.exists(chemin):
        return
    with open(chemin, "r", encoding="utf-8-sig") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#") or "=" not in ligne:
                continue
            cle, valeur = ligne.split("=", 1)
            # setdefault : une variable deja definie dans le terminal gagne.
            os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


# ---------------------------------------------------------------------------
# 2. Chaines de modeles par tache
# ---------------------------------------------------------------------------
# Principe : du moins cher au plus capable. Le premier disponible repond ;
# si son quota est epuise, on descend d'un cran sans interrompre le programme.
# Le nom "fournisseur/modele" est la convention de LiteLLM.

# Verifie le 4 decembre 2026 sur les pages officielles.
# Deux pieges corriges depuis la premiere version de ce fichier :
#   - Groq a retire les modeles Llama du plan gratuit le 16 aout 2026 ;
#     les seuls modeles gratuits restants sont gpt-oss et Qwen 3.8.
#   - Gemini 2.5 Flash n'est plus ouvert aux nouveaux comptes ; l'offre
#     gratuite est passee aux modeles Flash-Lite et Flash 3.x.

CHAINE = {
    # Rediger : le travail le plus frequent, donc le quota le plus large d'abord.
    # Flash-Lite autorise ~500 requetes/jour, contre ~20 pour Flash.
    "redaction": [
        "gemini/gemini-3.5-flash-lite",
        "groq/openai/gpt-oss-120b",
        "gemini/gemini-flash-latest",
    ],
    # Analyser : classer, resumer, extraire des chiffres. Un petit modele suffit.
    "analyse": [
        "gemini/gemini-3.1-flash-lite",
        "groq/openai/gpt-oss-20b",
        "gemini/gemini-3.5-flash-lite",
    ],
    # Verifier une image : il faut un modele qui *voit*.
    "vision": [
        "gemini/gemini-3.5-flash-lite",
        "gemini/gemini-flash-latest",
    ],
}

# Erreurs qui justifient une bascule. Un quota epuise (429) ou un modele
# indisponible (503) : le suivant fera l'affaire.
# Une erreur de cle invalide ne se regle pas en changeant de modele, mais
# basculer reste utile : un autre fournisseur peut avoir une cle valide.
ERREURS_BASCULE = (Exception,)


# ---------------------------------------------------------------------------
# 3. Appel avec bascule automatique
# ---------------------------------------------------------------------------


def demander(texte: str, tache: str = "redaction", systeme: str | None = None,
             temperature: float = 0.7) -> str:
    """Envoie `texte` au premier modele disponible de la chaine de `tache`.

    Renvoie la reponse en texte brut. Leve une erreur seulement si TOUS les
    modeles de la chaine echouent.
    """
    import litellm  # import tardif : le script reste lisible meme sans LiteLLM

    # On coupe les messages de progression de LiteLLM, trop bavards.
    litellm.suppress_debug_info = True

    messages = []
    if systeme:
        messages.append({"role": "system", "content": systeme})
    messages.append({"role": "user", "content": texte})

    erreurs = []
    for modele in CHAINE[tache]:
        try:
            reponse = litellm.completion(
                model=modele,
                messages=messages,
                temperature=temperature,
                # 60 s : au-dela, la connexion mobile a de toute facon coupe.
                timeout=60,
                num_retries=1,
            )
            print(f"[modele utilise : {modele}]", file=sys.stderr)
            return reponse.choices[0].message.content or ""
        except ERREURS_BASCULE as erreur:
            # On note la raison et on passe au suivant : c'est exactement
            # le comportement demande (bascule quand le quota est fini).
            raison = str(erreur).split("\n")[0][:120]
            erreurs.append(f"{modele} -> {raison}")
            print(f"[bascule] {modele} indisponible : {raison}", file=sys.stderr)

    raise RuntimeError("aucun modele disponible :\n  " + "\n  ".join(erreurs))


# ---------------------------------------------------------------------------
# 4. Interface en ligne de commande
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Envoie un texte a la chaine de modeles de la tache choisie.")
    parser.add_argument("texte", help="la demande a envoyer")
    parser.add_argument("--tache", default="redaction", choices=sorted(CHAINE),
                        help="redaction (defaut), analyse ou vision")
    parser.add_argument("--systeme", default=None,
                        help="consigne de role, par exemple 'tu es scenariste'")
    parser.add_argument("--temperature", type=float, default=0.7)
    arguments = parser.parse_args()

    charger_env()
    try:
        print(demander(arguments.texte, arguments.tache, arguments.systeme,
                       arguments.temperature))
    except RuntimeError as erreur:
        print(f"ECHEC : {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
