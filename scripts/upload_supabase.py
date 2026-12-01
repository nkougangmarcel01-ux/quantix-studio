# -*- coding: utf-8 -*-
r"""
upload_supabase.py — envoie une video dans un bucket public Supabase Storage
et renvoie son URL publique directe (celle que Buffer pourra lire).

Pourquoi Supabase ?
  - gratuit, sans carte bancaire ;
  - bucket public => URL directe, type video/mp4, stable ;
  - Buffer n'accepte QUE des URL publiques, pas de fichier local.

Configuration (.env a la racine, jamais versionne)
--------------------------------------------------
    SUPABASE_URL=https://xxxxxxxx.supabase.co
    SUPABASE_SERVICE_ROLE=eyJhbGci...        # cle service_role (SECRETE)
    SUPABASE_BUCKET=quantix-videos           # bucket PUBLIC

Usage
-----
    py scripts\\upload_supabase.py --file 03-exports\\003_eva_v1.mp4
    py scripts\\upload_supabase.py --file ... --nom videos/eva.mp4
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(RACINE, ".env")


def lire_env():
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


def url_publique(base, bucket, nom):
    return f"{base.rstrip('/')}/storage/v1/object/public/{bucket}/{nom.lstrip('/')}"


def televerser(base, cle, bucket, nom, corps):
    """POST signe vers l'API Storage. x-upsert: true ecrase si existe."""
    url = f"{base.rstrip('/')}/storage/v1/object/{bucket}/{nom.lstrip('/')}"
    requete = urllib.request.Request(url, data=corps, method="POST")
    requete.add_header("Authorization", f"Bearer {cle}")
    requete.add_header("Content-Type", "video/mp4")
    requete.add_header("x-upsert", "true")
    requete.add_header("Cache-Control", "31536000")
    try:
        with urllib.request.urlopen(requete, timeout=600) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:800]
        raise SystemExit(f"Supabase a refuse l'envoi (HTTP {e.code}) :\n{detail}")


def verifier(url):
    """Verifie que l'URL publique sert bien un fichier video complet."""
    requete = urllib.request.Request(url, method="GET")
    requete.add_header("Range", "bytes=0-1023")
    try:
        with urllib.request.urlopen(requete, timeout=120) as r:
            type_contenu = r.headers.get("Content-Type", "?")
            plage = r.headers.get("Content-Range") or r.headers.get("Content-Length", "?")
            r.read(1024)
            return r.status, type_contenu, plage
    except urllib.error.HTTPError as e:
        return e.code, "?", "?"


def main():
    ap = argparse.ArgumentParser(description="Televerse une video sur Supabase Storage")
    ap.add_argument("--file", required=True)
    ap.add_argument("--nom", default=None, help="chemin dans le bucket (defaut: nom du fichier)")
    args = ap.parse_args()

    cfg = lire_env()
    manquants = [k for k in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE", "SUPABASE_BUCKET")
                 if not cfg.get(k)]
    if manquants:
        raise SystemExit("Configuration incomplete : " + ", ".join(manquants) +
                         "\nRenseigne le fichier .env (voir la procedure).")
    if not os.path.exists(args.file):
        raise SystemExit(f"Fichier introuvable : {args.file}")

    nom = args.nom or os.path.basename(args.file)
    with open(args.file, "rb") as f:
        corps = f.read()
    print(f"Envoi de {os.path.basename(args.file)} ({len(corps)/1024/1024:.1f} Mo) "
          f"vers {cfg['SUPABASE_BUCKET']}/{nom} ...")

    code, reponse = televerser(cfg["SUPABASE_URL"], cfg["SUPABASE_SERVICE_ROLE"],
                               cfg["SUPABASE_BUCKET"], nom, corps)
    print(f"  HTTP {code} — envoi termine")
    try:
        print("  reponse :", json.loads(reponse))
    except Exception:
        print("  reponse :", reponse[:200])

    url = url_publique(cfg["SUPABASE_URL"], cfg["SUPABASE_BUCKET"], nom)
    print("\nURL PUBLIQUE (a donner a Buffer) :")
    print(f"  {url}")

    st, typ, plage = verifier(url)
    print("\nVerification du lien :")
    print(f"  HTTP {st} — type {typ} — {plage}")
    if st in (200, 206) and "video" in typ:
        print("  OK : le lien sert bien une video.")
    else:
        print("  ATTENTION : verifier le bucket (doit etre PUBLIC) et le type.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
