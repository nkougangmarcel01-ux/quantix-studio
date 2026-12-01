# -*- coding: utf-8 -*-
r"""
audit_video.py — Fait « regarder et écouter » une video par Gemini.

Pourquoi ce script ?
  Mon modele de travail ne lit ni l'image ni le son. Gemini, lui, est
  multimodal natif : il peut analyser une video entiere (image + audio) et
  rendre un rapport horodate. Ce script sert de pont :
      fichier .mp4  ->  API Gemini File  ->  rapport texte

Aucune dependance externe : uniquement urllib (bibliotheque standard).

Utilisation :
    set GEMINI_API_KEY=...
    py audit_video.py <chemin_video> [modele] [fichier_rapport]

Etapes de l'API File (protocole « resumable ») :
  1. POST  .../upload/v1beta/files  (start)  -> fournit une URL d'upload
  2. POST  <url>  (upload + finalize)         -> envoie les octets du fichier
  3. GET   .../v1beta/<nom>                   -> attend l'etat ACTIVE
  4. POST  .../generateContent                -> analyse proprement dite
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://generativelanguage.googleapis.com"
CLE = os.environ.get("GEMINI_API_KEY", "")

# Consigne envoyee a Gemini : on lui demande un audit de monteur video,
# pas une description vague. Les defauts doivent etre dates a la seconde.
CONSIGNE = """Tu es monteur video professionnel et tu contrôles une vidéo verticale
destinée à TikTok (format 1080x1920, 60 images/s, environ 42 secondes).

Regarde ET écoute la vidéo en entier, puis rends un audit technique.
Réponds en français, en texte brut, structuré ainsi :

## 1. Chronologie
Pour chaque séquence (donne les timecodes mm:ss), dis :
- ce qu'on voit ;
- ce qu'on entend (parole, silence, effet sonore, musique) ;
- le texte affiché à l'écran, recopié EXACTEMENT.

## 2. Silences et trous audio
Liste CHAQUE silence de plus de 0,4 seconde avec son timecode de début,
sa durée et ce qui se passe à l'image pendant ce silence.
Signale aussi tout moment où la voix s'arrête alors que la vidéo continue.

## 3. Désynchronisation image / voix
Liste les moments où l'image ne correspond pas à ce qui est dit
(exemple : on parle d'un trou de 2 mm et l'image montre la Terre).
Donne le timecode et explique le décalage.

## 4. Textes à l'écran
- Y a-t-il des mots en anglais ou des fautes d'orthographe ? Recopie-les.
- Un texte est-il trop petit, coupé, illisible ou affiché trop brièvement ?
- Le texte reste-t-il dans les bandes sombres, sans jamais chevaucher l'image ?

## 5. Son
- La musique de fond est-elle présente ? À quel volume par rapport à la voix ?
- Les effets sonores sont-ils audibles et pertinents ?
- La voix est-elle constante en volume ? Y a-t-il des saturations ?

## 6. Verdict
- Note sur 10 pour le rythme, sur 10 pour la synchronisation, sur 10 pour le son.
- Les 5 corrections les plus urgentes, classées par impact, chacune avec un timecode.

Sois précis et sévère : je dois pouvoir corriger le montage à partir de ton rapport seul.
"""


def requete(url, donnees=None, entetes=None, methode=None, timeout=300, tentatives=3):
    """Appel HTTP generique, avec reprises automatiques.

    Le reseau est instable (coupures TLS, DNS capricieux) : chaque appel est
    retente jusqu'a `tentatives` fois, avec une pause qui double a chaque echec
    (3 s, 6 s, 12 s...). Les erreurs HTTP definitives (4xx) ne sont pas
    retentees : elles signalent un probleme de requete, pas de reseau.
    """
    entetes = entetes or {}
    derniere = None
    for essai in range(tentatives):
        r = urllib.request.Request(url, data=donnees, headers=entetes,
                                   method=methode or ("POST" if donnees else "GET"))
        try:
            with urllib.request.urlopen(r, timeout=timeout) as rep:
                return rep.status, rep.headers, rep.read()
        except urllib.error.HTTPError as e:
            corps = e.read().decode("utf-8", "replace")[:1200]
            if 400 <= e.code < 500:
                raise RuntimeError(f"HTTP {e.code} sur {url.split('?')[0]}\n{corps}")
            derniere = RuntimeError(f"HTTP {e.code} sur {url.split('?')[0]}\n{corps}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            derniere = e
        if essai < tentatives - 1:
            pause = 3 * (2 ** essai)
            print(f"    reseau instable ({type(derniere).__name__}), "
                  f"nouvelle tentative dans {pause} s...", flush=True)
            time.sleep(pause)
    raise RuntimeError(f"Echec apres {tentatives} tentatives sur "
                       f"{url.split('?')[0]} : {derniere}")


def televerser(chemin):
    """Envoie le fichier via l'API File et renvoie son URI."""
    taille = os.path.getsize(chemin)
    nom = os.path.basename(chemin)

    # --- etape 1 : demander une URL d'upload
    entetes = {
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(taille),
        "X-Goog-Upload-Header-Content-Type": "video/mp4",
        "Content-Type": "application/json",
    }
    corps = json.dumps({"file": {"display_name": nom}}).encode()
    _, ent, _ = requete(f"{BASE}/upload/v1beta/files?key={CLE}", corps, entetes)
    url_upload = ent.get("X-Goog-Upload-URL")
    if not url_upload:
        raise RuntimeError("URL d'upload absente de la reponse")

    # --- etape 2 : envoyer les octets
    print(f"  envoi de {taille / 1e6:.1f} Mo...", flush=True)
    with open(chemin, "rb") as f:
        octets = f.read()
    entetes = {
        "X-Goog-Upload-Offset": "0",
        "X-Goog-Upload-Command": "upload, finalize",
        "Content-Length": str(taille),
        "Content-Type": "video/mp4",
    }
    _, _, rep = requete(url_upload, octets, entetes, timeout=900)
    info = json.loads(rep)
    uri = info["file"]["uri"]
    nom_api = info["file"]["name"]

    # --- etape 3 : attendre que le fichier soit pret
    for _ in range(60):
        _, _, rep = requete(f"{BASE}/v1beta/{nom_api}?key={CLE}")
        etat = json.loads(rep).get("state")
        if etat == "ACTIVE":
            print("  fichier pret chez Gemini", flush=True)
            return uri, nom_api
        if etat == "FAILED":
            raise RuntimeError("Gemini n'a pas pu traiter la video")
        time.sleep(2)
    raise RuntimeError("Delai depasse : le fichier n'est jamais passe ACTIVE")


def analyser(uri, modele):
    """Envoie la video + la consigne au modele, renvoie le texte du rapport."""
    corps = {
        "contents": [{
            "parts": [
                {"file_data": {"mime_type": "video/mp4", "file_uri": uri}},
                {"text": CONSIGNE},
            ]
        }],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 8192},
    }
    url = f"{BASE}/v1beta/models/{modele}:generateContent?key={CLE}"
    _, _, rep = requete(url, json.dumps(corps).encode(),
                        {"Content-Type": "application/json"},
                        timeout=900, tentatives=4)
    data = json.loads(rep)
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise RuntimeError("Reponse inattendue :\n" + json.dumps(data)[:1200])


# Ordre de repli : les modeles Google tombent souvent en 503 (« haute
# demande ») ; on bascule sur le suivant au lieu d'abandonner.
SECOURS = ["gemini-3.8-flash", "gemini-flash-latest", "gemini-3-flash-preview",
           "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]


def main():
    if len(sys.argv) < 2:
        print("usage : py audit_video.py <video.mp4> [modele] [rapport.md]")
        return 1
    video = sys.argv[1]
    modele = sys.argv[2] if len(sys.argv) > 2 else "gemini-2.5-flash"
    rapport = sys.argv[3] if len(sys.argv) > 3 else None

    if not CLE:
        print("ERREUR : la variable GEMINI_API_KEY n'est pas definie")
        return 1
    if not os.path.exists(video):
        print("ERREUR : fichier introuvable :", video)
        return 1

    print(f"Audit de {os.path.basename(video)} avec {modele}", flush=True)
    uri, nom_api = televerser(video)

    # Cascade : on essaie le modele demande, puis les secours.
    ordre = [modele] + [m for m in SECOURS if m != modele]
    texte, derniere_erreur = None, None
    for m in ordre:
        print(f"  analyse avec {m} (peut prendre 1 a 3 minutes)...", flush=True)
        try:
            texte = analyser(uri, m)
            print(f"  reponse obtenue de {m}", flush=True)
            break
        except RuntimeError as e:
            derniere_erreur = e
            print(f"    {m} indisponible, on essaie le suivant", flush=True)
    if texte is None:
        raise RuntimeError(f"Aucun modele n'a repondu. Derniere erreur :\n{derniere_erreur}")

    if rapport:
        os.makedirs(os.path.dirname(rapport), exist_ok=True)
        with open(rapport, "w", encoding="utf-8") as f:
            f.write(texte)
        print("  rapport ecrit :", rapport, flush=True)

    print("\n" + texte)

    # menage : on supprime le fichier distant pour ne pas saturer le quota
    try:
        requete(f"{BASE}/v1beta/{nom_api}?key={CLE}", methode="DELETE")
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
