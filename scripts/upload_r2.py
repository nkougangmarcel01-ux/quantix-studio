# -*- coding: utf-8 -*-
r"""
upload_r2.py — envoie une video sur Cloudflare R2 et renvoie une URL publique.

Pourquoi ce fichier existe
-------------------------
Buffer n'accepte QUE des URL publiques pour une video (pas de fichier local).
Ce script televerse le fichier sur R2 (stockage compatible S3, 10 Go gratuits)
et imprime l'URL que Buffer pourra lire.

Pas de dependance externe
-------------------------
On n'installe rien : on signe la requete a la main (signature AWS v4), avec la
bibliotheque standard de Python. C'est la meme signature que boto3, en 60 lignes.

Configuration (fichier .env a la racine du projet)
--------------------------------------------------
    R2_ACCOUNT_ID=...
    R2_ACCESS_KEY_ID=...
    R2_SECRET_ACCESS_KEY=...
    R2_BUCKET=quantix-videos
    R2_PUBLIC_BASE=https://pub-xxxxxxxx.r2.dev      # ou ton domaine perso

Usage
-----
    py scripts\\upload_r2.py --file 03-exports\\003_eva_v1.mp4
    py scripts\\upload_r2.py --file 03-exports\\003_eva_v1.mp4 --key videos/eva.mp4
"""

import argparse
import datetime
import hashlib
import hmac
import os
import sys
import urllib.parse
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(RACINE, ".env")


def lire_env():
    """Charge .env sans dependance externe (KEY=VALUE, # commentaire)."""
    valeurs = {}
    if os.path.exists(ENV):
        with open(ENV, "r", encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if not ligne or ligne.startswith("#") or "=" not in ligne:
                    continue
                k, v = ligne.split("=", 1)
                valeurs[k.strip()] = v.strip().strip('"').strip("'")
    return valeurs


def _hmac(cle, msg):
    return hmac.new(cle, msg.encode("utf-8"), hashlib.sha256).digest()


def _sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def televerser(fichier, cle_objet, cfg):
    """PUT signe AWS v4 vers R2. Renvoie le code HTTP."""
    compte = cfg["R2_ACCOUNT_ID"]
    bucket = cfg["R2_BUCKET"]
    region = "auto"                      # R2 utilise la region « auto »
    service = "s3"

    with open(fichier, "rb") as f:
        corps = f.read()
    contenu_sha = _sha256_hex(corps)

    hote = f"{compte}.r2.cloudflarestorage.com"
    chemin = "/" + bucket + "/" + cle_objet.lstrip("/")
    uri_canonique = urllib.parse.quote(chemin, safe="/~")

    maintenant = datetime.datetime.now(datetime.timezone.utc)
    amz_date = maintenant.strftime("%Y%m%dT%H%M%SZ")
    date_courte = maintenant.strftime("%Y%m%d")

    # --- requete canonique ---------------------------------------------
    entetes_signes = "content-type;host;x-amz-content-sha256;x-amz-date"
    entetes_canoniques = (
        "content-type:video/mp4\n"
        f"host:{hote}\n"
        f"x-amz-content-sha256:{contenu_sha}\n"
        f"x-amz-date:{amz_date}\n"
    )
    requete_canonique = (
        "PUT\n"
        f"{uri_canonique}\n"
        "\n"
        f"{entetes_canoniques}\n"
        f"{entetes_signes}\n"
        f"{contenu_sha}"
    )

    # --- chaine a signer ------------------------------------------------
    portee = f"{date_courte}/{region}/{service}/aws4_request"
    a_signer = (
        "AWS4-HMAC-SHA256\n"
        f"{amz_date}\n"
        f"{portee}\n"
        f"{_sha256_hex(requete_canonique.encode('utf-8'))}"
    )

    # --- cle de signature ----------------------------------------------
    k = _hmac(("AWS4" + cfg["R2_SECRET_ACCESS_KEY"]).encode("utf-8"), date_courte)
    k = _hmac(k, region)
    k = _hmac(k, service)
    k = _hmac(k, "aws4_request")
    signature = hmac.new(k, a_signer.encode("utf-8"), hashlib.sha256).hexdigest()

    autorisation = (
        "AWS4-HMAC-SHA256 "
        f"Credential={cfg['R2_ACCESS_KEY_ID']}/{portee}, "
        f"SignedHeaders={entetes_signes}, "
        f"Signature={signature}"
    )

    url = f"https://{hote}{uri_canonique}"
    requete = urllib.request.Request(url, data=corps, method="PUT")
    requete.add_header("Content-Type", "video/mp4")
    requete.add_header("x-amz-content-sha256", contenu_sha)
    requete.add_header("x-amz-date", amz_date)
    requete.add_header("Authorization", autorisation)
    requete.add_header("Content-Length", str(len(corps)))

    try:
        with urllib.request.urlopen(requete, timeout=300) as reponse:
            return reponse.status
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:800]
        raise SystemExit(f"R2 a refuse l'envoi (HTTP {e.code}) :\n{detail}")


def main():
    ap = argparse.ArgumentParser(description="Televerse une video sur Cloudflare R2")
    ap.add_argument("--file", required=True, help="chemin local du fichier")
    ap.add_argument("--key", default=None,
                    help="nom de l'objet sur R2 (defaut : nom du fichier)")
    args = ap.parse_args()

    cfg = lire_env()
    manquants = [k for k in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID",
                             "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
                 if not cfg.get(k)]
    if manquants:
        raise SystemExit(
            "Configuration incomplete : " + ", ".join(manquants) +
            "\nRenseigne ces valeurs dans le fichier .env "
            "(voir scripts\\R2_SETUP.md)."
        )
    if not os.path.exists(args.file):
        raise SystemExit(f"Fichier introuvable : {args.file}")

    cle = args.key or os.path.basename(args.file)
    taille_mo = os.path.getsize(args.file) / 1024 / 1024
    print(f"Envoi de {os.path.basename(args.file)} ({taille_mo:.1f} Mo) "
          f"vers R2://{cfg['R2_BUCKET']}/{cle} ...")
    code = televerser(args.file, cle, cfg)
    print(f"  HTTP {code} — envoi termine")

    base = cfg.get("R2_PUBLIC_BASE", "").rstrip("/")
    if base:
        print("\nURL PUBLIQUE (a donner a Buffer) :")
        print(f"  {base}/{urllib.parse.quote(cle)}")
    else:
        print("\nR2_PUBLIC_BASE absent du .env : l'objet est envoye mais "
              "aucune URL publique n'est affichee.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
