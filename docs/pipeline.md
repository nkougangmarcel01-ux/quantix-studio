# Pipeline de production

## 1. Sujet

Sélection sur quatre critères : danger réel, **10 plans réels disponibles en ≥ 1080p**, hook en une phrase,
projection personnelle (« envoie ça à… »). Un sujet sans images exploitables est écarté, même s'il est bon.

## 2. Script

Structure en cinq temps (hook, contexte, re-hook, mécanisme, question + boucle). Débit visé : 170–190 mots/min,
soit 115–130 mots pour 42 s. Le débit est **calculé** (mots / durée), jamais estimé à l'oreille.

## 3. Voix

`edge-tts` (fr-FR-HenriNeural), synthèse **phrase par phrase**. edge-tts réinitialise ses horodatages
au milieu d'un texte : découper par phrase supprime le problème et permet de fixer la pause exacte entre
deux phrases. Traitement : resserrage des silences, normalisation à −14 LUFS, léger EQ et souffle.

## 4. Plans

Trois textures :

| Type | Rendu | Source |
|---|---|---|
| `vid` | extrait recadré, zoom lent, point focal | Pexels, Pixabay, NASA, archives |
| `img` | photo + Ken Burns | Wikimedia, NASA |
| `anim` | schéma Manim ou clip 3D | code |

Le moteur (`src/video_kit.py`) met en cache chaque plan par empreinte MD5 de ses paramètres.
Changer un plan ne recalcule que ce plan.

## 5. Composition

- fond : jamais de bande noire ; recadrage plein écran avec `focus_x/focus_y`
- cartons : PNG 1080×1920 dessinés en 1:1 (aucun étirement)
- sous-titres : une seule piste ASS (libass), pas d'overlays empilés

## 6. Mixage

Voix −14 LUFS, musique à −24 dB, bruitages (boom, whoosh, souffle) sous la voix, limiteur à −1 dBFS.
Ducking si musique.

## 7. Vérification (5 contrôles obligatoires)

1. durée audio réellement décodée
2. nombre et dernier PTS des paquets audio
3. comptage des cartons par couleur
4. loudness / crête
5. résolution / cadence

`py src/verifier.py --episode <nom>` exécute les cinq. Aucun rendu n'est livré sans ces mesures.

## 8. Pièges FFmpeg rencontrés

- `-vsync` déprécié → `-fps_mode`
- virgules à échapper dans les expressions de filtre
- `alimiter ... level=false` pour ne pas renormaliser
- recoder en CFR après `concat -c copy` avant tout overlay
- le filtre `subtitles` refuse un chemin Windows absolu : lancer FFmpeg depuis le dossier de travail,
  avec des chemins relatifs
