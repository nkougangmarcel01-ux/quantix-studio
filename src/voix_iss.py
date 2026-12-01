# -*- coding: utf-8 -*-
"""
voix_iss.py — Genere la voix off de l'episode 002 (fuite de l'ISS).

Deux etapes par bloc :
  1. edge-tts genere un MP3 avec la meme voix que Tacoma (fr-FR-HenriNeural,
     +2% de vitesse, -1 Hz de hauteur) pour garder une identite sonore.
  2. FFmpeg compresse les silences : edge-tts laisse ~1 s de blanc entre chaque
     phrase, ce qui cree des "trous" desagreables. On ramene tout a 0,30 s et on
     supprime le silence du debut.

Sortie : 02-projets\\002_iss\\voix_v3\\<bloc>.mp3 (brut) et <bloc>_t.mp3 (resserre)
"""

import os
import subprocess
import sys

RACINE = r"C:\Users\L15\Studio"
SORTIE = os.path.join(RACINE, r"02-projets\002_iss\voix_v3")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")
FFPROBE = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffprobe.exe")

VOIX = "fr-FR-HenriNeural"
RATE = "+2%"
PITCH = "-1Hz"

# Le decoupage suit le script : bloc 4 est coupe en 4a / 4b pour menager
# une pause dramatique avant « Pendant ce temps, l'air continue de sortir ».
TEXTES = {
    "b1_hook": "À quatre cents kilomètres au-dessus de la Terre, "
               "l'air de la station spatiale commence à fuir.",
    "b2_contexte": "Vingt-neuf août deux mille dix-huit. Six astronautes vivent "
                   "dans la Station spatiale internationale. La pression chute "
                   "lentement. Trop lentement pour être une erreur de capteur.",
    "b3_montee": "Les équipes remontent le fil. La fuite ne vient pas de la "
                 "station, elle vient d'un vaisseau Soyouz amarré. Deux "
                 "millimètres de trou, dans le module orbital.",
    "b4a": "Un astronaute bouche le trou avec son doigt. Puis du ruban adhésif. "
           "Puis de la résine époxy et de la gaze.",
    "b4b": "Pendant ce temps, l'air continue de sortir par un trou de la taille "
           "d'une pointe de stylo.",
    "b5_chute": "L'enquête conclura à un trou percé à l'usine, puis rebouché à "
                "la va-vite. Un défaut de fabrication. Dans l'espace, il n'y a "
                "pas de deuxième chance.",
}


def duree(p):
    """Duree en secondes, lue par ffprobe."""
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip().replace(",", "."))


def main():
    os.makedirs(SORTIE, exist_ok=True)
    total = 0.0
    for nom, texte in TEXTES.items():
        brut = os.path.join(SORTIE, nom + ".mp3")
        serre = os.path.join(SORTIE, nom + "_t.mp3")

        # 1. synthese vocale
        r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", VOIX,
                            "--rate=" + RATE, "--pitch=" + PITCH,
                            "--text", texte, "--write-media", brut],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("ERREUR edge-tts sur %s :\n%s" % (nom, r.stderr[-800:]))
            return 1

        # 2. compression des silences
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", brut, "-af",
                        "silenceremove=start_periods=1:start_threshold=-40dB:"
                        "start_silence=0.05:stop_periods=-1:stop_duration=0.30:"
                        "stop_threshold=-40dB", serre], check=True)

        d0, d1 = duree(brut), duree(serre)
        total += d1
        print("%-12s %6.2f s -> %5.2f s" % (nom, d0, d1), flush=True)

    print("voix totale resserree : %.2f s" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
