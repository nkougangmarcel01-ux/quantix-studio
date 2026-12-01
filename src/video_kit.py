# -*- coding: utf-8 -*-
r"""
video_kit.py — moteur de montage reutilisable pour « Science du danger ».

Probleme resolu
---------------
Chaque episode coutait un nouveau script de 600 lignes, avec les memes pieges
FFmpeg a redecouvrir (voir learnings_montage.md). Ce module sort le moteur du
contenu : l'episode devient un fichier de DONNEES, plus du code.

Ce que le moteur apporte
------------------------
  1. CACHE PAR CONTENU — chaque plan est identifie par une empreinte de ses
     parametres. Modifier un plan ne recalcule que ce plan, jamais les autres.
  2. MODE APERCU — rendu a 50 % de la taille en qualite basse : 4 a 8 fois
     plus rapide. On itere sur l'apercu, on ne fait le 1080p60 qu'une fois.
  3. CONTROLES AVANT LANCEMENT — sources presentes, durees coherentes,
     polices chargeables. Un rendu ne demarre plus pour echouer a la 4e minute.
  4. LES CORRECTIFS CONNUS SONT INTEGRES — recalage CFR apres concat,
     export en deux passes, garde de duree. On ne peut plus les oublier.

Usage
-----
    # apercu rapide
    py -m video_kit --episode episodes.ep_002_iss --apercu

    # rendu final
    py -m video_kit --episode episodes.ep_002_iss
"""

import hashlib
import os
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFont

VERSION = "1.0"          # a incrementer si la facon de rendre change

# ----------------------------------------------------------------------------
# 1. Outils bas niveau
# ----------------------------------------------------------------------------

FFMPEG = os.path.join(os.environ["LOCALAPPDATA"], r"Programs\ffmpeg\bin\ffmpeg.exe")
FFPROBE = FFMPEG.replace("ffmpeg.exe", "ffprobe.exe")


class ErreurMontage(Exception):
    """Erreur lisible : on affiche un message clair plutot qu'une trace."""


def lancer(cmd, quoi, cwd=None):
    """Execute FFmpeg et leve une erreur explicite en cas d'echec."""
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode != 0:
        raise ErreurMontage(f"{quoi} a echoue :\n{r.stderr[-2000:]}")
    return r


def duree(chemin):
    """Duree d'un fichier media, en secondes."""
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", chemin],
                       capture_output=True, text=True)
    return float(r.stdout.strip().replace(",", "."))


def pair(n):
    """Ramene un entier au pair inferieur : yuv420p exige des dimensions paires."""
    n = int(n)
    return n if n % 2 == 0 else n - 1


def empreinte(*morceaux):
    """Empreinte stable d'un ensemble de parametres, pour le cache des plans."""
    h = hashlib.md5()
    for m in morceaux:
        h.update(repr(m).encode("utf-8"))
    return h.hexdigest()[:16]


# ----------------------------------------------------------------------------
# 2. Description d'un episode (donnees, pas de code)
# ----------------------------------------------------------------------------

class Plan:
    """Un plan du montage."""

    def __init__(self, type, src, dur, bloc=0, deb=0.0, z0=1.0, z1=1.0, pan=0.0):
        self.type = type      # "img" (photo + Ken Burns), "vid" (extrait), "anim" (clip deja pret)
        self.src = src
        self.dur = dur
        self.bloc = bloc
        self.deb = deb
        self.z0 = z0
        self.z1 = z1
        self.pan = pan


class Ligne:
    """Une ligne de texte sur un carton."""

    def __init__(self, texte, police, taille, graisse, y, couleur, contour=8):
        self.texte = texte
        self.police = police
        self.taille = taille
        self.graisse = graisse
        self.y = y
        self.couleur = couleur
        self.contour = contour


class Carton:
    """Un carton de texte, visible entre t0 et t1."""

    def __init__(self, nom, lignes, t0, t1, dessin=None, superpose=False):
        self.nom = nom
        self.lignes = lignes
        self.t0 = t0
        self.t1 = t1
        self.dessin = dessin      # callable(draw, moteur) pour les motifs speciaux
        self.superpose = superpose  # True = reste visible sur les autres (badge)


# ----------------------------------------------------------------------------
# 3. Le moteur
# ----------------------------------------------------------------------------

class Monteur:
    def __init__(self, *,
                 nom,
                 racine,
                 assets,
                 voix,
                 build,
                 export,
                 sortie,
                 shots,
                 cartons,
                 voix_fichiers,
                 voix_durees,
                 gaps,
                 gel_final=0.9,
                 music_pad=True,
                 sous_titres=None,
                 echelle=1.0,
                 crf=18,
                 preset="veryfast",
                 fps=60,
                 largeur=1080,
                 hauteur=1920,
                 bande_y=555,
                 bande_h=810):
        self.nom = nom
        self.racine = racine
        self.assets = assets
        self.images = os.path.join(assets, "images")
        self.voix = voix
        self.build = build
        self.export = export
        self.sortie = sortie
        self.shots = shots
        self.cartons = cartons
        self.voix_fichiers = voix_fichiers
        self.voix_durees = voix_durees
        self.gaps = gaps
        self.gel_final = gel_final
        self.music_pad = music_pad
        self.sous_titres = sous_titres or []
        self.fps = fps

        # --- echelle : 1.0 = final, 0.5 = apercu
        self.ech = echelle
        self.L = pair(largeur * echelle)
        self.H = pair(hauteur * echelle)
        self.BANDE_H = pair(bande_h * echelle)
        self.BANDE_Y = pair(bande_y * echelle)

        self.crf = crf
        self.preset = preset
        self.polices = os.path.join(racine, r"05-templates\fonts")

        # Durees : chaque bloc porte sa pause
        self.duree_bloc = {b: voix_durees[b] + gaps[b] for b in voix_durees}
        self.duree_totale = sum(self.duree_bloc.values())
        self.debut = {}
        t = 0.0
        for b in sorted(self.duree_bloc):
            self.debut[b] = t
            t += self.duree_bloc[b]

        os.makedirs(build, exist_ok=True)
        os.makedirs(export, exist_ok=True)
        os.makedirs(os.path.join(build, "plans"), exist_ok=True)

    # -- journal -----------------------------------------------------------
    def log(self, m):
        print(m, flush=True)

    # -- conversion d'echelle ---------------------------------------------
    def px(self, n):
        return max(1, int(round(n * self.ech)))

    # -- polices -----------------------------------------------------------
    def police(self, nom, taille, graisse):
        f = ImageFont.truetype(os.path.join(self.polices, nom), max(8, self.px(taille)))
        try:
            f.set_variation_by_name(graisse)
        except Exception:
            pass
        return f

    # =====================================================================
    # 3.1 Controles avant lancement
    # =====================================================================
    def preflight(self):
        """Verifie tout ce qui peut faire echouer un rendu long, en 2 secondes."""
        pbs = []

        # a) toutes les sources existent
        for i, p in enumerate(self.shots, start=1):
            chemin = os.path.join(self.assets, p.src.replace("/", os.sep))
            if not os.path.exists(chemin):
                pbs.append(f"plan {i:02d} : source absente -> {chemin}")

        # b) les durees tombent juste
        total_plans = sum(p.dur for p in self.shots) + self.gel_final
        if abs(total_plans - self.duree_totale) > 0.02:
            pbs.append(
                f"durees incoherentes : plans {total_plans:.3f} s "
                f"!= voix {self.duree_totale:.3f} s "
                f"(ecart {total_plans - self.duree_totale:+.3f} s)")

        # c) les voix existent
        for b, f in self.voix_fichiers.items():
            chemin = os.path.join(self.voix, f)
            if not os.path.exists(chemin):
                pbs.append(f"voix du bloc {b} absente -> {chemin}")

        # d) les polices se chargent
        for carton in self.cartons:
            for ligne in carton.lignes:
                try:
                    self.police(ligne.police, ligne.taille, ligne.graisse)
                except Exception as e:
                    pbs.append(f"police introuvable : {ligne.police} ({e})")
                    break

        # e) les cartons ne se chevauchent pas et restent dans la duree
        tries = sorted([c for c in self.cartons if not c.superpose], key=lambda c: c.t0)
        for a, b in zip(tries, tries[1:]):
            if b.t0 < a.t1 - 0.01:
                pbs.append(f"cartons qui se chevauchent : {a.nom} et {b.nom}")
        for c in self.cartons:
            if c.t1 > self.duree_totale + 0.02:
                pbs.append(f"carton {c.nom} depasse la duree totale")

        if pbs:
            raise ErreurMontage("Controles avant lancement :\n  - " + "\n  - ".join(pbs))
        self.log(f"  preflight OK : {len(self.shots)} plans, "
                 f"{len(self.cartons)} cartons, {self.duree_totale:.3f} s")
        return True

    # =====================================================================
    # 3.2 Rendu d'un plan (avec cache par contenu)
    # =====================================================================
    def _fond_flou(self, entree):
        """Fond agrandi, flou et assombri, a la taille de l'ecran."""
        return (
            f"[{entree}]scale={self.px(270)}:{self.px(480)}:force_original_aspect_ratio=increase,"
            f"crop={self.px(270)}:{self.px(480)},boxblur={max(2, self.px(14))}:2,"
            f"scale={self.L}:{self.H}:flags=bilinear,"
            "eq=brightness=-0.30:saturation=0.12[bg];"
        )

    def _cle_plan(self, p):
        """Empreinte du plan : si rien ne change, on reutilise le fichier."""
        chemin = os.path.join(self.assets, p.src.replace("/", os.sep))
        mtime = os.path.getmtime(chemin) if os.path.exists(chemin) else 0
        return empreinte(VERSION, self.ech, self.fps, p.type, p.src, mtime,
                         p.dur, p.deb, p.z0, p.z1, p.pan, self.L, self.BANDE_H)

    def rendre_plan(self, i, p):
        cle = self._cle_plan(p)
        out = os.path.join(self.build, "plans", f"{cle}.mp4")
        if os.path.exists(out):
            return out

        chemin = os.path.join(self.assets, p.src.replace("/", os.sep))
        if p.type == "img":
            out = self._rendre_image(out, chemin, p)
        elif p.type == "vid":
            out = self._rendre_video(out, chemin, p)
        elif p.type == "anim":
            out = self._rendre_anim(out, chemin, p)
        else:
            raise ErreurMontage(f"type de plan inconnu : {p.type}")
        return out

    def _cmd_plan(self, out, entrees, filtre, duree=None):
        cmd = [FFMPEG, "-y", "-v", "error"]
        if duree is not None:
            cmd += ["-t", f"{duree:.3f}"]
        for e in entrees:
            cmd += ["-i", e]
        cmd += ["-filter_complex", filtre, "-map", "[o]", "-an",
                "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
                "-pix_fmt", "yuv420p", "-r", str(self.fps), out]
        lancer(cmd, "rendu d'un plan")
        return out

    def _rendre_image(self, out, chemin, p):
        """Photo + Ken Burns : zoom lent et panoramique optionnel."""
        n = max(2, int(round(p.dur * self.fps)))
        dz = p.z1 - p.z0
        # « on » = numero de l'image de sortie : progression lineaire, sans
        # min()/max() dont les virgules casseraient le parseur de filtres.
        if p.pan:
            x = f"({0.5 - p.pan / 2:.4f}+{p.pan:.4f}*on/{n})*(iw-iw/zoom)"
        else:
            x = "(iw-iw/zoom)/2"
        fw, fh = self.px(1620), self.px(1215)
        filt = (
            "[0:v]split=2[bgv][fgv];"
            + self._fond_flou("bgv")
            + f"[fgv]scale={fw}:{fh}:force_original_aspect_ratio=increase,"
              f"crop={fw}:{fh},"
              f"zoompan=z='{p.z0}+{dz}*on/{n}':x='{x}':y='(ih-ih/zoom)/2':"
              f"d=1:s={self.L}x{self.BANDE_H}:fps={self.fps},setsar=1,format=yuv420p[fg];"
            + f"[bg][fg]overlay=0:{self.BANDE_Y}[o]"
        )
        cmd = [FFMPEG, "-y", "-v", "error",
               "-loop", "1", "-framerate", str(self.fps), "-t", f"{p.dur:.3f}",
               "-i", chemin, "-filter_complex", filt, "-map", "[o]", "-an",
               "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
               "-pix_fmt", "yuv420p", "-r", str(self.fps), out]
        lancer(cmd, "rendu photo")
        return out

    def _rendre_video(self, out, chemin, p):
        filt = (
            "[0:v]split=2[bgv][fgv];"
            + self._fond_flou("bgv")
            + f"[fgv]scale={self.L}:{self.BANDE_H}:force_original_aspect_ratio=increase,"
              f"crop={self.L}:{self.BANDE_H},unsharp=5:5:0.7:5:5:0.0,"
              f"fps={self.fps},setsar=1,format=yuv420p[fg];"
            + f"[bg][fg]overlay=0:{self.BANDE_Y}[o]"
        )
        cmd = [FFMPEG, "-y", "-v", "error", "-ss", f"{p.deb:.3f}", "-t", f"{p.dur:.3f}",
               "-i", chemin, "-filter_complex", filt, "-map", "[o]", "-an",
               "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
               "-pix_fmt", "yuv420p", "-r", str(self.fps), out]
        lancer(cmd, "rendu extrait video")
        return out

    def _rendre_anim(self, out, chemin, p):
        """
        Clip deja dessine (schema anime) : il occupe exactement la bande nette.
        Le fond flou vient d'une photo, jamais du clip : un schema presque noir
        ne produirait qu'un grand vide en haut de l'image.
        """
        fond = os.path.join(self.images, "soyuz_amarre_iss.jpg")
        filt = (
            f"[1:v]scale={self.px(270)}:{self.px(480)}:force_original_aspect_ratio=increase,"
            f"crop={self.px(270)}:{self.px(480)},boxblur={max(2, self.px(14))}:2,"
            f"scale={self.L}:{self.H}:flags=bilinear,"
            "eq=brightness=-0.42:saturation=0.10[bg];"
            f"[0:v]scale={self.L}:{self.BANDE_H},fps={self.fps},setsar=1,format=yuv420p[fg];"
            f"[bg][fg]overlay=0:{self.BANDE_Y}[o]"
        )
        return self._cmd_plan(out, [chemin, fond], filt, duree=p.dur)

    # =====================================================================
    # 3.3 Cartons de texte
    # =====================================================================
    def _centre(self, d, texte, police, y, couleur, contour):
        """Texte centre avec une ombre portee pour la lisibilite."""
        c = contour
        d.text((self.L // 2, y + self.px(8)), texte, font=police, anchor="mm",
               fill=(0, 0, 0, 180), stroke_width=c, stroke_fill=(0, 0, 0, 180))
        d.text((self.L // 2, y), texte, font=police, anchor="mm",
               fill=couleur, stroke_width=c, stroke_fill=(0, 0, 0, 235))

    def _fabriquer_carton(self, carton):
        img = Image.new("RGBA", (self.L, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for ligne in carton.lignes:
            # un carton trop large deborderait de l'ecran : on reduit la police
            # jusqu'a ce qu'il tienne, plutot que de rogner le texte
            taille = ligne.taille
            fnt = self.police(ligne.police, taille, ligne.graisse)
            while taille > 40 and fnt.getlength(ligne.texte) > self.L * 0.88:
                taille -= 4
                fnt = self.police(ligne.police, taille, ligne.graisse)
            self._centre(d, ligne.texte, fnt,
                         self.px(ligne.y), ligne.couleur, self.px(ligne.contour))
        if carton.dessin:
            carton.dessin(d, self)
        p = os.path.join(self.build, f"carton_{carton.nom}.png")
        img.save(p)
        return p

    # =====================================================================
    # 3.4 Son : voix + pauses, puis nappe et effets
    # =====================================================================
    def _fabriquer_sfx(self):
        """Tous les sons sont calcules : aucun echantillon externe, donc libres."""
        boom = os.path.join(self.build, "sfx_boom.wav")
        whoosh = os.path.join(self.build, "sfx_whoosh.wav")
        hiss = os.path.join(self.build, "sfx_hiss.wav")
        nappe = os.path.join(self.build, "sfx_musique.wav")

        if not os.path.exists(nappe):
            # accord de quinte tenu (55 + 82,41 + 110 Hz) avec un leger
            # battement et un echo long : simule un volume immense
            sons = ("0.10*sin(2*PI*55*t)+0.07*sin(2*PI*82.41*t)"
                    "+0.055*sin(2*PI*110.3*t)+0.03*sin(2*PI*164.81*t)"
                    "+0.02*sin(2*PI*55.4*t)")
            total = self.duree_totale + 3
            lancer([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"aevalsrc='{sons}':d={total:.2f}:s=48000",
                    "-af", "tremolo=f=0.12:d=0.35,"
                           "aecho=0.8:0.9:280:0.45,"
                           "lowpass=f=1200,"
                           f"afade=t=in:d=3.5,afade=t=out:st={total - 5:.2f}:d=5",
                    nappe], "fabrication de la nappe")

        if not os.path.exists(boom):
            # impact : sinus qui descend de 90 a 35 Hz + une pointe de bruit
            lancer([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                    "aevalsrc='0.9*sin(2*PI*(90-45*t)*t)*exp(-3.5*t)':d=1.2:s=48000",
                    "-f", "lavfi", "-i", "anoisesrc=d=0.25:c=white:a=0.5",
                    "-filter_complex",
                    "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,"
                    "lowpass=f=900,afade=t=out:st=0.7:d=0.5", boom], "fabrication de l'impact")

        if not os.path.exists(whoosh):
            lancer([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anoisesrc=d=0.6:c=white:a=0.5",
                    "-af", "bandpass=f=900:width_type=o:w=1.2,"
                           "afade=t=in:d=0.35,afade=t=out:st=0.35:d=0.25,volume=0.9",
                    whoosh], "fabrication du whoosh")

        if not os.path.exists(hiss):
            # sifflement de l'air : bruit rose passe-haut, module par un
            # tremolo lent pour eviter l'effet « statique »
            lancer([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anoisesrc=d=12:c=pink:r=48000:a=0.35",
                    "-af", "highpass=f=1200,lowpass=f=6500,tremolo=f=0.18:d=0.5,"
                           "afade=t=in:d=1.2,afade=t=out:st=10:d=2",
                    hiss], "fabrication du sifflement")
        return boom, whoosh, hiss, nappe

    def _construire_voix(self):
        """Empile les blocs de voix en inserant la pause de chacun."""
        sortie = os.path.join(self.build, "audio.wav")
        with wave.open(sortie, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(48000)
            for b in sorted(self.voix_durees):
                w = os.path.join(self.build, f"voix_{b}.wav")
                lancer([FFMPEG, "-y", "-v", "error",
                        "-i", os.path.join(self.voix, self.voix_fichiers[b]),
                        "-ac", "1", "-ar", "48000", w], "conversion de la voix")
                with wave.open(w, "rb") as s:
                    out.writeframes(s.readframes(s.getnframes()))
                out.writeframes(b"\x00\x00" * int(self.gaps[b] * 48000))
        return sortie

    # =====================================================================
    # 3.5 Assemblage complet
    # =====================================================================
    def construire(self):
        self.log(f"Episode {self.nom} — {self.duree_totale:.2f} s"
                 f"{'  [APERCU ' + str(int(self.ech * 100)) + '%]' if self.ech != 1 else ''}")
        self.preflight()

        # --- les plans
        fichiers = []
        for i, p in enumerate(self.shots, start=1):
            fichiers.append(self.rendre_plan(i, p))
            self.log(f"  plan {i:02d}  {p.type}  {os.path.basename(p.src):<32}"
                     f"{p.dur:.2f}s  bloc {p.bloc}")
        self.log(f"  -> {len(fichiers)} plans")

        # --- le gel final couvre la derniere syllabe
        dernier = fichiers[-1]
        prolonge = os.path.join(self.build, "plan_final.mp4")
        lancer([FFMPEG, "-y", "-v", "error", "-i", dernier,
                "-vf", f"tpad=stop_mode=clone:stop_duration={self.gel_final}",
                "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
                "-pix_fmt", "yuv420p", prolonge], "prolongement du dernier plan")
        fichiers[-1] = prolonge

        # --- concat, puis recalage CFR (correctif du bug overlay)
        liste = os.path.join(self.build, "liste.txt")
        with open(liste, "w", encoding="utf-8") as f:
            for p in fichiers:
                f.write("file '%s'\n" % p.replace("\\", "/"))
        base = os.path.join(self.build, "base.mp4")
        lancer([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                "-i", liste, "-c", "copy", base], "concat des plans")

        base_cfr = os.path.join(self.build, "base_cfr.mp4")
        lancer([FFMPEG, "-y", "-v", "error", "-i", base, "-an",
                "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
                "-r", str(self.fps), "-fps_mode", "cfr", base_cfr],
               "recalage en debit constant")
        base = base_cfr

        # --- cartons + effets
        cartons = [(c, self._fabriquer_carton(c)) for c in self.cartons]
        boom, whoosh, hiss, nappe = self._fabriquer_sfx()
        audio = self._construire_voix()
        self.log("  cartons + audio + effets prets")

        # --- passe A : le son, seul et verifie
        t_rustine = self.debut.get(4, self.duree_totale * 0.5)
        t_air = self.debut.get(5, self.duree_totale * 0.7)
        t_chute = self.debut.get(6, self.duree_totale * 0.9)
        mix = [
            "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[vo];",
            f"[4:a]atrim=0:{self.duree_totale:.2f},volume=0.22[mu];" if self.music_pad else
            f"[4:a]atrim=0:{self.duree_totale:.2f},volume=0.0[mu];",
            "[3:a]atrim=0:4.5,volume=0.26[hi];",
            f"[2:a]volume=0.45,adelay={int(t_rustine * 1000)}[wh];",
            f"[1:a]volume=0.68,adelay={int(t_rustine * 1000)}[b1];",
            f"[1:a]volume=0.75,adelay={int(t_air * 1000)}[b2];",
            f"[1:a]volume=0.55,adelay={int(t_chute * 1000)}[b3];",
            "[vo][mu][hi][wh][b1][b2][b3]amix=inputs=7:duration=longest:normalize=0[am];",
            "[am]alimiter=limit=0.89:level=false,"
            f"apad=whole_dur={self.duree_totale:.3f}[aout]",
        ]
        son = os.path.join(self.build, "mix_final.wav")
        lancer([FFMPEG, "-y", "-v", "error",
                "-i", audio, "-i", boom, "-i", whoosh, "-i", hiss, "-i", nappe,
                "-filter_complex", "".join(mix), "-map", "[aout]",
                "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", son], "mixage du son")

        d_son = duree(son)
        self.log(f"  son mixe : {d_son:.3f} s (attendu {self.duree_totale:.3f} s)")
        if abs(d_son - self.duree_totale) > 0.05:
            raise ErreurMontage("la piste son n'a pas la bonne duree")

        # --- passe B : l'image, seule
        # FFmpeg est lance DEPUIS le dossier de travail, avec des chemins
        # relatifs : le filtre `subtitles` n'accepte pas un chemin Windows
        # absolu (le « C: » est lu comme un separateur d'options).
        cmd = [FFMPEG, "-y", "-v", "error", "-i", os.path.basename(base)]
        for _c, chemin in cartons:
            cmd += ["-i", os.path.basename(chemin)]

        f = ["[0:v]null[p0];"]
        courant = "p0"
        for k, (carton, _chemin) in enumerate(cartons, start=1):
            f.append(f"[{k}:v]format=rgba[t{k}];")
            f.append(f"[{courant}][t{k}]overlay=0:0:"
                     f"enable='between(t,{carton.t0:.3f},{carton.t1:.3f})'[p{k}];")
            courant = f"p{k}"

        # secousse breve quand l'air s'echappe
        secousse = (
            f"crop=iw-{self.px(40)}:ih-{self.px(40)}:"
            f"{self.px(20)}+{self.px(16)}*sin(2*PI*9*t)*between(t\\,{t_air:.2f}\\,{t_air + 1.4:.2f}):"
            f"{self.px(20)}+{self.px(16)}*cos(2*PI*8*t)*between(t\\,{t_air:.2f}\\,{t_air + 1.4:.2f}),"
            f"scale={self.L}:{self.H}"
        )
        f.append(f"[{courant}]{secousse}[ps];")

        # flashs : annonce du trou, puis rupture des rustines
        flash = (
            f"eq=brightness=0.26*between(t\\,0\\,0.07)"
            f"+0.30*between(t\\,{t_rustine:.2f}\\,{t_rustine + 0.08:.2f})"
            f"+0.32*between(t\\,{t_air:.2f}\\,{t_air + 0.08:.2f}):eval=frame"
        )
        f.append(f"[ps]{flash}[pf];")
        chaine = (f"[pf]fade=t=in:st=0:d=0.35,"
                  f"fade=t=out:st={self.duree_totale - 0.35:.3f}:d=0.35")

        # Sous-titres : une seule piste ASS, rendue par libass. Pas de chaine
        # de 120 overlays, donc pas de risque de casser l'image.
        if self.sous_titres:
            import soustitres
            soustitres.construire(self.sous_titres,
                                  os.path.join(self.build, "sous_titres.ass"))
            polices_rel = os.path.relpath(self.polices, self.build).replace("\\", "/")
            chaine += (f",subtitles=sous_titres.ass:fontsdir='{polices_rel}'")

        f.append(chaine + "[vf]")

        image = os.path.join(self.build, "image_finale.mp4")
        with open(os.path.join(self.build, "filtre_image.txt"), "w", encoding="utf-8") as fh:
            fh.write("".join(f))
        lancer(cmd + ["-filter_complex", "".join(f), "-map", "[vf]", "-an",
                      "-c:v", "libx264", "-preset", "medium" if self.ech == 1 else "veryfast",
                      "-crf", str(19 if self.ech == 1 else 28),
                      "-pix_fmt", "yuv420p", "-r", str(self.fps),
                      os.path.basename(image)], "composition de l'image",
               cwd=self.build)

        # --- passe C : muxage final
        lancer([FFMPEG, "-y", "-v", "error", "-i", image, "-i", son,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-t", f"{self.duree_totale:.3f}", "-movflags", "+faststart", self.sortie],
               "assemblage final")
        self.log(f"  EXPORT TERMINE -> {os.path.basename(self.sortie)}")
        return self.sortie
