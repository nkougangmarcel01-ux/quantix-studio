# -*- coding: utf-8 -*-
r"""
rendre_3d.py — rendu image par image de la scene Three.js.

Pourquoi un serveur local ?
  Chrome refuse de charger des modules ES depuis file:// (securite). On sert
  donc le dossier en HTTP sur 127.0.0.1, puis Playwright pilote Chrome.

Determinisme : la page expose window.setTime(t) ; chaque image est capturee
apres avoir fixe t = i / fps. Aucune animation "temps reel", donc aucun
risque de frame manquante ou dupliquee.

Usage :
    .venv-graphics\Scripts\python scripts\rendre_3d.py --dossier 05-outils\three-render --duree 5 --fps 60
"""

import argparse
import functools
import http.server
import os
import socketserver
import subprocess
import sys
import threading
import time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")


def servir(dossier, port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=dossier)
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    httpd.allow_reuse_address = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", default=r"05-outils\three-render")
    ap.add_argument("--page", default="scene.html")
    ap.add_argument("--duree", type=float, default=5.0)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--sortie", default=None)
    ap.add_argument("--debut", type=float, default=0.0)
    args = ap.parse_args()

    dossier = os.path.join(RACINE, args.dossier) if not os.path.isabs(args.dossier) else args.dossier
    images = os.path.join(RACINE, "06-travail", "rendu_004", "frames")
    os.makedirs(images, exist_ok=True)
    for f in os.listdir(images):
        if f.endswith(".png"):
            os.remove(os.path.join(images, f))

    port = 8899
    httpd = servir(dossier, port)
    time.sleep(0.5)

    from playwright.sync_api import sync_playwright

    total = int(args.duree * args.fps)
    with sync_playwright() as p:
        navigateur = p.chromium.launch(
            channel="chrome", headless=True,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                  "--disable-gpu-sandbox", "--no-sandbox",
                  "--hide-scrollbars", "--force-device-scale-factor=1"])
        page = navigateur.new_page(viewport={"width": 1080, "height": 1920})
        page.goto("http://127.0.0.1:%d/%s" % (port, args.page))
        page.wait_for_function("window.__ready === true", timeout=60000)
        page.wait_for_timeout(400)

        t0 = time.time()
        for i in range(total):
            t = args.debut + i / args.fps
            page.evaluate("(t) => window.setTime(t)", t)
            page.screenshot(path=os.path.join(images, "f_%04d.png" % i), type="png")
            if i % 30 == 0:
                print("  image %d/%d  (%.0f s)" % (i, total, time.time() - t0), flush=True)
        navigateur.close()

    httpd.shutdown()

    sortie = args.sortie or os.path.join(RACINE, "06-travail", "rendu_004", "ouverture_3d.mp4")
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-framerate", str(args.fps), "-i", os.path.join(images, "f_%04d.png"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", sortie], check=True)
    print("TERMINE : " + sortie, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
