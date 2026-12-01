# -*- coding: utf-8 -*-
r"""
rendre.py — point d'entree en ligne de commande du moteur video.

Usage :
    py src\rendre.py --episode ep_002_iss --apercu    # apercu rapide (50 %)
    py src\rendre.py --episode ep_002_iss             # rendu final 1080p60

L'apercu sert a iterer : on regarde, on corrige, on relance. Le rendu final
ne se lance qu'une fois, quand tout est valide.
"""

import argparse
import importlib
import os
import sys
import traceback

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

from video_kit import ErreurMontage


def main():
    ap = argparse.ArgumentParser(description="Monte un episode decrit dans src/episodes/")
    ap.add_argument("--episode", required=True, help="nom du module dans src/episodes/")
    ap.add_argument("--apercu", action="store_true", help="rendu a moitie resolution, rapide")
    ap.add_argument("--preflight", action="store_true",
                    help="verifie seulement les sources et les durees")
    args = ap.parse_args()

    try:
        module = importlib.import_module(f"episodes.{args.episode}")
    except ModuleNotFoundError:
        print(f"Episode introuvable : {args.episode} (dans src/episodes/)")
        sys.exit(1)

    try:
        m = module.creer(apercu=args.apercu)
        if args.preflight:
            m.preflight()
            print("Controles OK.")
            return
        m.construire()
    except ErreurMontage as e:
        print("\nECHEC DU MONTAGE\n" + str(e))
        sys.exit(1)
    except Exception:
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
