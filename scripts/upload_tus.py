# -*- coding: utf-8 -*-
r"""
upload_tus.py — envoi ROBUSTE d'une video vers Supabase Storage.

Pourquoi ce script ?
  Ton reseau coupe les longs envois (~1 min) et le debit montant est faible.
  Un envoi d'un seul bloc echoue donc toujours. On utilise le protocole
  **TUS** (envoi par morceaux reprenables) : chaque morceau est petit, et si
  la connexion tombe, on redemande la position atteinte et on reprend.

Configuration : .env (SUPABASE_URL, SUPABASE_SERVICE_ROLE, SUPABASE_BUCKET)

Usage :
    py scripts\upload_tus.py --file 03-exports\002_iss_v6.mp4
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(RACINE, ".env")
MORCEAU = 512 * 1024          # 512 Ko : tient sous la coupure de ~1 min


def lire_env():
    v = {}
    if os.path.exists(ENV):
        with open(ENV, "r", encoding="utf-8") as f:
            for l in f:
                l = l.strip()
                if not l or l.startswith("#") or "=" not in l:
                    continue
                k, val = l.split("=", 1)
                v[k.strip()] = val.strip().strip('"').strip("'")
    return v


def b64(s):
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def entetes(key):
    return {"apikey": key, "Authorization": "Bearer " + key}


def creer(base, key, bucket, nom, taille, essais=6):
    url = base.rstrip("/") + "/storage/v1/upload/resumable"
    meta = ",".join([
        "bucketName " + b64(bucket),
        "objectName " + b64(nom),
        "contentType " + b64("video/mp4"),
        "cacheControl " + b64("31536000"),
    ])
    for i in range(1, essais + 1):
        try:
            req = urllib.request.Request(url, data=b"", method="POST")
            for k, val in entetes(key).items():
                req.add_header(k, val)
            req.add_header("Tus-Resumable", "1.0.0")
            req.add_header("Upload-Length", str(taille))
            req.add_header("Upload-Metadata", meta)
            req.add_header("Content-Length", "0")
            with urllib.request.urlopen(req, timeout=120) as r:
                loc = r.headers.get("Location")
                if not loc:
                    raise RuntimeError("pas de Location")
                return loc
        except Exception as e:
            print("  creation %d/%d : %s" % (i, essais, type(e).__name__), flush=True)
            time.sleep(3 * i)
    raise SystemExit("impossible de creer la session d'envoi")


def position(loc, key):
    req = urllib.request.Request(loc, method="HEAD")
    for k, v in entetes(key).items():
        req.add_header(k, v)
    req.add_header("Tus-Resumable", "1.0.0")
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers.get("Upload-Offset", "0"))


def envoyer_morceau(loc, key, decalage, morceau):
    req = urllib.request.Request(loc, data=morceau, method="PATCH")
    for k, v in entetes(key).items():
        req.add_header(k, v)
    req.add_header("Tus-Resumable", "1.0.0")
    req.add_header("Upload-Offset", str(decalage))
    req.add_header("Content-Type", "application/offset+octet-stream")
    with urllib.request.urlopen(req, timeout=180) as r:
        return int(r.headers.get("Upload-Offset", str(decalage + len(morceau))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--nom", default=None)
    args = ap.parse_args()

    cfg = lire_env()
    for k in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE", "SUPABASE_BUCKET"):
        if not cfg.get(k):
            raise SystemExit("Configuration incomplete : " + k)
    if not os.path.exists(args.file):
        raise SystemExit("Fichier introuvable : " + args.file)

    nom = args.nom or os.path.basename(args.file)
    taille = os.path.getsize(args.file)
    print("Envoi %s (%.1f Mo) en morceaux de %d Ko"
          % (nom, taille / 1048576, MORCEAU // 1024), flush=True)

    loc = creer(cfg["SUPABASE_URL"], cfg["SUPABASE_SERVICE_ROLE"],
                cfg["SUPABASE_BUCKET"], nom, taille)
    print("  session creee", flush=True)

    with open(args.file, "rb") as f:
        decalage = 0
        echecs = 0
        while decalage < taille:
            try:
                if echecs:
                    decalage = position(loc, cfg["SUPABASE_SERVICE_ROLE"])
                f.seek(decalage)
                morceau = f.read(MORCEAU)
                if not morceau:
                    break
                decalage = envoyer_morceau(loc, cfg["SUPABASE_SERVICE_ROLE"],
                                           decalage, morceau)
                echecs = 0
                pct = 100.0 * decalage / taille
                print("  %5.1f %%  (%d / %d octets)" % (pct, decalage, taille), flush=True)
            except Exception as e:
                echecs += 1
                print("  coupure (%s), reprise..." % type(e).__name__, flush=True)
                time.sleep(min(2 * echecs, 15))
                if echecs > 40:
                    raise SystemExit("trop d'echecs, abandon")

    base = cfg["SUPABASE_URL"].rstrip("/")
    url = "%s/storage/v1/object/public/%s/%s" % (base, cfg["SUPABASE_BUCKET"], nom)
    print("\nURL PUBLIQUE :\n  " + url, flush=True)

    # verification
    try:
        req = urllib.request.Request(url, method="GET")
        req.add_header("Range", "bytes=0-1023")
        with urllib.request.urlopen(req, timeout=60) as r:
            print("verification : HTTP %d, type %s, %s"
                  % (r.status, r.headers.get("Content-Type"),
                     r.headers.get("Content-Range")), flush=True)
    except Exception as e:
        print("verification impossible : %s" % type(e).__name__, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
