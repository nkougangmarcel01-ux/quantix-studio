# -*- coding: utf-8 -*-
r"""
voix_v6.py — voix off + timings mot-a-mot, pour de vrais sous-titres.

Le probleme a resoudre
---------------------
edge-tts fournit les frontieres de mots, mais **ses horodatages se reinitialisent
au milieu d'un texte** : sur le bloc « montee », tout ce qui suit « Deux » etait
date a 4,68 s, donc faux. Verifie sur ce projet.

La parade : on synthetise **phrase par phrase**. Chaque appel a son propre
chronometre qui repart de zero, et c'est nous qui recollons les phrases en
connaissant exactement la duree de chacune. Plus aucun decalage possible.

Bonus : les pauses entre phrases deviennent un choix, pas un residu du moteur.

Deux niveaux de silence
-----------------------
  INTRA = 0,14 s  entre deux mots d'une meme phrase (on garde le naturel)
  INTER = 0,22 s  entre deux phrases (on aere sans casser le rythme)

Sortie :
  06-travail\voix_v6\<bloc>.wav     le son resserre
  06-travail\voix_v6\<bloc>.json    les mots (texte, debut, fin) en temps absolu du bloc
  06-travail\voix_v6\cache\         une phrase deja synthetisee n'est jamais refaite
"""

import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import wave

import numpy as np

RACINE = r"C:\Users\L15\Studio"
SORTIE = os.path.join(RACINE, r"06-travail\voix_v6")
CACHE = os.path.join(SORTIE, "cache")
FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")

VOIX = "fr-FR-HenriNeural"
RATE = "+2%"
PITCH = "-1Hz"

SR = 48000
MARGE = 0.040          # marge gardee autour de chaque mot (secondes)
INTRA = 0.14           # silence maximal entre deux mots d'une phrase
INTER = 0.22           # silence entre deux phrases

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


# ----------------------------------------------------------------------------
# 1. Synthese d'une phrase (avec cache)
# ----------------------------------------------------------------------------

async def _synthetiser(texte, mp3):
    import edge_tts

    audio = bytearray()
    mots = []
    com = edge_tts.Communicate(texte, VOIX, rate=RATE, pitch=PITCH,
                               boundary="WordBoundary")
    async for morceau in com.stream():
        if morceau["type"] == "audio":
            audio.extend(morceau["data"])
        elif morceau["type"] == "WordBoundary":
            mots.append({"texte": morceau["text"],
                         "debut": morceau["offset"] / 1e7,
                         "fin": (morceau["offset"] + morceau["duration"]) / 1e7})
    with open(mp3, "wb") as f:
        f.write(audio)
    return mots


def synthetiser(texte, mp3, essais=4):
    """Le reseau coupe regulierement : on reessaie au lieu de tout perdre."""
    derniere = None
    for essai in range(1, essais + 1):
        try:
            return asyncio.run(_synthetiser(texte, mp3))
        except Exception as e:
            derniere = e
            print("    tentative %d/%d echouee (%s)"
                  % (essai, essais, type(e).__name__), flush=True)
            time.sleep(1.5 * essai)
    raise derniere


# ----------------------------------------------------------------------------
# 2. Audio : lecture, ecriture, resserrement
# ----------------------------------------------------------------------------

def lire_wav(chemin):
    tmp = chemin + ".tmp.wav"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", chemin,
                    "-ac", "1", "-ar", str(SR), "-f", "wav", tmp], check=True)
    with wave.open(tmp, "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    os.remove(tmp)
    return data


def ecrire_wav(chemin, data):
    with wave.open(chemin, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.astype(np.int16).tobytes())


def resserrer(mots, audio, cible):
    """
    Raccourcit les silences d'une phrase et renvoie la nouvelle position des mots.

    On travaille sur des « intervalles gardes » : chaque mot plus une marge.
    Les intervalles qui se touchent sont fusionnes, sinon on couperait un son
    a l'interieur d'un mot.
    """
    total = len(audio) / SR

    bruts = []
    for m in mots:
        bruts.append([max(0.0, m["debut"] - MARGE),
                      min(total, m["fin"] + MARGE)])

    gardes = []
    for d, f in bruts:
        if gardes and d <= gardes[-1][1] + 0.01:
            gardes[-1][1] = max(gardes[-1][1], f)
        else:
            gardes.append([d, f])
    if not gardes:
        return audio, []

    morceaux = []
    nouveau_debut = []
    curseur = 0.0
    for i, (d, f) in enumerate(gardes):
        nouveau_debut.append(curseur)
        a, b = int(d * SR), int(f * SR)
        morceaux.append(audio[a:b])
        curseur += (b - a) / SR
        if i + 1 < len(gardes):
            trou = max(0.0, min(gardes[i + 1][0] - f, cible))
            morceaux.append(np.zeros(int(trou * SR), dtype=np.int16))
            curseur += trou

    sortie = np.concatenate(morceaux) if morceaux else np.zeros(0, dtype=np.int16)

    def nouveau_temps(t):
        for i, (d, f) in enumerate(gardes):
            if t <= f:
                return nouveau_debut[i] + max(0.0, t - d)
        return curseur

    nouveaux = []
    for m in mots:
        nouveaux.append({"texte": m["texte"],
                         "debut": round(nouveau_temps(m["debut"]), 4),
                         "fin": round(nouveau_temps(m["fin"]), 4)})
    return sortie, nouveaux


# ----------------------------------------------------------------------------
# 3. Decoupage en phrases et assemblage d'un bloc
# ----------------------------------------------------------------------------

def phrases(texte):
    """Decoupe en phrases, en gardant la ponctuation finale."""
    morceaux = re.split(r"(?<=[.!?…])\s+", texte.strip())
    return [m for m in morceaux if m]


def traiter_phrase(texte):
    """Renvoie (audio numpy, mots avec temps locaux) pour une phrase."""
    cle = hashlib.md5(texte.encode("utf-8")).hexdigest()[:16]
    os.makedirs(CACHE, exist_ok=True)
    wav_cache = os.path.join(CACHE, cle + ".wav")
    js_cache = os.path.join(CACHE, cle + ".json")

    if os.path.exists(wav_cache) and os.path.exists(js_cache):
        with open(js_cache, "r", encoding="utf-8") as f:
            mots = json.load(f)
        return lire_wav(wav_cache), mots

    mp3 = os.path.join(CACHE, cle + ".mp3")
    brut = synthetiser(texte, mp3)
    audio = lire_wav(mp3)
    audio, mots = resserrer(brut, audio, INTRA)
    ecrire_wav(wav_cache, audio)
    with open(js_cache, "w", encoding="utf-8") as f:
        json.dump(mots, f, ensure_ascii=False)
    os.remove(mp3)
    return audio, mots


def construire_bloc(nom, texte):
    """Assemble les phrases d'un bloc et renvoie (audio, mots absolus, duree)."""
    audio_total = []
    mots_total = []
    curseur = 0.0

    for i, ph in enumerate(phrases(texte)):
        audio, mots = traiter_phrase(ph)
        d = len(audio) / SR
        audio_total.append(audio)
        for m in mots:
            mots_total.append({"texte": m["texte"],
                               "debut": round(m["debut"] + curseur, 4),
                               "fin": round(m["fin"] + curseur, 4)})
        curseur += d
        if i < len(phrases(texte)) - 1:
            audio_total.append(np.zeros(int(INTER * SR), dtype=np.int16))
            curseur += INTER

    audio = np.concatenate(audio_total) if audio_total else np.zeros(0, dtype=np.int16)
    return audio, mots_total, len(audio) / SR


def main():
    os.makedirs(SORTIE, exist_ok=True)
    total = 0.0
    for nom, texte in TEXTES.items():
        wav = os.path.join(SORTIE, nom + ".wav")
        js = os.path.join(SORTIE, nom + ".json")

        if os.path.exists(wav) and os.path.exists(js):
            with open(js, "r", encoding="utf-8") as f:
                d = json.load(f)
            total += d["duree"]
            print("%-12s deja fait   %5.2f s   %3d mots"
                  % (nom, d["duree"], len(d["mots"])), flush=True)
            continue

        audio, mots, duree = construire_bloc(nom, texte)
        ecrire_wav(wav, audio)
        with open(js, "w", encoding="utf-8") as f:
            json.dump({"bloc": nom, "duree": round(duree, 3), "mots": mots},
                      f, ensure_ascii=False, indent=1)
        total += duree
        print("%-12s %5.2f s   %3d mots" % (nom, duree, len(mots)), flush=True)

    print("voix totale : %.2f s" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
