# Quantix Studio — Science du danger

Pipeline complet de production de vidéos verticales **faceless** (TikTok / Shorts / Reels) :
recherche de sujet, script, voix off, rendu, sous-titres, vérification et publication programmée.

Tout est **déterministe et mesuré** : chaque vidéo est vérifiée par FFmpeg avant livraison, et chaque
décision éditoriale est confrontée aux statistiques réelles.

---

## Aperçu

| Épisode 001 — Tacoma | Épisode 002 — ISS | Épisode 003 — EVA-23 | Épisode 004 — Porte d'avion (3D) |
|---|---|---|---|
| ![](docs/img/001_tacoma.jpg) | ![](docs/img/002_iss.jpg) | ![](docs/img/003_eva.jpg) | ![](docs/img/004_porte.jpg) |

---

## Le projet

Trois piliers éditoriaux : **catastrophes d'ingénierie**, **limites du corps humain**, **dangers de l'espace**.
Format : 38–45 s, narration française, aucune image générée par IA (archives réelles, schémas vectoriels, 3D).

Contraintes de production appliquées à chaque épisode :

- 1080 × 1920, 60 fps, H.264
- audio normalisé à −14 LUFS, crête ≤ −1 dBFS
- aucun silence > 0,3 s
- textes dans le tiers central (jamais sous l'interface TikTok)
- sous-titres karaoké 2–3 mots, synchronisés au mot près

---

## Stack

| Domaine | Outils |
|---|---|
| Montage / encodage | **FFmpeg** (filtres, `zoompan`, `xfade`, ASS via libass) |
| Schémas animés | **Manim** (Community 0.22) |
| Rendu 3D | **Three.js** + Chrome headless (Playwright) |
| Voix off | **edge-tts** (fr-FR-HenriNeural), synthèse phrase par phrase, direction prosodique |
| Sous-titres | timings mot-à-mot → **ASS karaoké** |
| Images | Python (Pillow), graphiques vectoriels |
| Données | API Pixabay, Wikimedia Commons, NASA |
| Publication | **Buffer API** (programmation), Supabase Storage (hébergement des fichiers) |
| Vérification | `ffprobe` + script maison (5 contrôles obligatoires) |

---

## Pipeline

```
sujet → script (5 temps) → voix (blocs) → plans (réels / schémas / 3D)
      → assemblage (moteur à cache) → sous-titres ASS → mixage (−14 LUFS)
      → 5 contrôles → aperçu → rendu final → hébergement → programmation
```

Le moteur (`src/video_kit.py`) met en cache **chaque plan** par empreinte de ses paramètres :
modifier un plan ne recalcule que ce plan. Un mode `--apercu` rend à 50 % pour itérer vite.

---

## Épisodes

| # | Sujet | Durée | Vues (24 h) | Likes | Temps moyen |
|---|---|---|---|---|---|
| 001 | Effondrement du pont de Tacoma Narrows (1940) | 42,0 s | 633 | 5 | 10,0 s |
| 002 | Fuite d'air dans l'ISS (2018) | 40,5 s | 679 | 11 | 13,2 s |
| 003 | EVA-23 : de l'eau dans le casque (2013) | 38,7 s | 683 | 9 | 10,6 s |
| 004 | La porte d'avion qui ne peut pas s'ouvrir | en production | — | — | — |

Mesures relevées via l'API Buffer le 30/11/2026. Les trois premiers essais ont servi de base de comparaison :
**compréhension à 24–33 %**, 0 partage — ce qui a déclenché la refonte du hook et de la direction artistique.

---

## Points techniques

- **Timings mot-à-mot fiables.** edge-tts réinitialise ses horodatages au milieu d'un texte : la synthèse
  est donc faite **phrase par phrase**, puis recollée avec des durées connues.
- **Sous-titres ASS karaoké.** Une seule piste libass (pas 120 overlays), mot actif surligné, groupes de 2–3 mots.
- **Recadrage plein écran avec point focal.** Chaque plan porte un `focus_x/focus_y` pour que le sujet tombe
  toujours au même endroit (ancrage visuel).
- **Rendu 3D déterministe.** La scène Three.js expose `setTime(t)` : chaque frame est capturée à un instant
  exact, donc aucun risque de frame manquante ou dupliquée.
- **Vérification systématique.** Durée audio décodée, dernier PTS, comptage des cartons, loudness, résolution.

---

## Structure

```
.
├── src/                 moteur de montage, voix, sous-titres, vérificateur
│   └── episodes/        données de chaque épisode (plans, cartons, textes)
├── scripts/             outils : upload, rendu 3D, collecte d'images
├── projects/            fiche de chaque épisode (script, technique, résultats)
├── docs/                charte visuelle, pipeline, images
└── JOURNAL.md           journal de bord : décisions et mesures
```

Les vidéos ne sont pas versionnées ici : elles sont publiées dans les **Releases**.

---

## Licence

Code sous MIT. Les contenus (scripts, voix, vidéos) restent la propriété de l'auteur.
Les images proviennent de Pixabay, Wikimedia Commons et NASA (domaine public / licences libres) ;
les crédits sont conservés dans les manifestes de chaque projet.
