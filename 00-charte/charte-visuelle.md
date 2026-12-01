# Charte visuelle — « Science du danger »

> Document de référence pour toutes les vidéos du compte.
> Toute production doit respecter ces valeurs, sans exception.

---

## 1. Positionnement

- **Sujet** : ce qui peut tuer, casser, exploser — catastrophes d'ingénierie, limites du corps humain, dangers de l'espace.
- **Ton** : factuel, tendu, jamais putaclic gratuit. On promet un danger réel, on le tient.
- **Public** : 18–34 ans, francophone, curieux, consomme du vertical.
- **Promesse implicite** : « en 50 secondes, tu comprends un truc que tu ne savais pas, et ça fait un peu peur. »

---

## 2. Couleurs

| Rôle | Hex | Usage |
|---|---|---|
| Fond | `#0B0F14` | fond par défaut, noir bleuté (pas noir pur : plus doux, plus premium) |
| Danger | `#FF3B30` | chiffres clés, mots-chocs, compteur d'alerte |
| Info | `#22D3EE` | données neutres, unités, repères scientifiques |
| Texte | `#F5F7FA` | texte principal, blanc cassé (lisibilité maximale) |

Règle : **jamais plus de 2 couleurs d'accent dans une même image.** Le rouge domine, le cyan ponctue.

---

## 3. Typographie

| Rôle | Police | Taille | Graisse |
|---|---|---|---|
| Accroche (hook) | Montserrat | 110 px | ExtraBold |
| Sous-titres | Inter | 68 px | SemiBold |
| Chiffres / données | Montserrat | 96 px | Black |
| Source / crédit | Inter | 36 px | Regular |

Fichiers : `05-templates\fonts\Montserrat-Variable.ttf`, `Inter-Variable.ttf`

**Pourquoi ces deux-là ?** Montserrat a des capitales larges et massives → lisible même sur un écran de 5 pouces en mouvement. Inter a une hauteur d'x élevée → les sous-titres restent nets à petite taille.

---

## 4. Zones de sécurité (1080 × 1920)

```
┌─────────────────────────┐
│  120 px  HAUT (vide)    │  ← pseudo, nom du compte
│                         │
│      ZONE VISUELLE      │  ← 120 → 1560
│      (vidéo + texte)    │
│                         │
│  300 px  BAS (vide)     │  ← légende, boutons, barre de progression
│  130 px  DROITE (vide)  │  ← boutons d'action TikTok
└─────────────────────────┘
```

Aucun texte critique ne doit entrer dans ces marges. Un sous-titre qui passe sous la légende TikTok est un sous-titre perdu.

---

## 5. Élément récurrent de marque

Compteur d'alerte en haut à gauche, toujours au même endroit :

```
⚠ 01/03
```

- Montserrat 54 px, rouge `#FF3B30`, léger halo noir pour la lisibilité.
- Il crée un réflexe de reconnaissance : au 5e visionnage, l'abonné sait que c'est toi avant de lire le titre.

---

## 5 bis. Sources 16:9 dans un cadre 9:16

Les archives sont presque toutes en 16:9 ou 4:3 (Tacoma 720×480, NASA 640×360). **On ne recadre pas en plein cadre** : on perdrait les côtés et on agrandirait 5× une image déjà molle.

Méthode retenue :

```
┌─────────────────────┐
│  FOND FLOU AGRANDI  │  ← même image, zoom + flou + assombri
│ ┌─────────────────┐ │
│ │  VIDÉO 1080 px  │ │  ← source 16:9 à pleine largeur, centrée
│ └─────────────────┘ │
│  FOND FLOU AGRANDI  │  ← zones où se placent les gros titres
└─────────────────────┘
```

- La vidéo garde son cadrage d'origine → aucune perte d'information.
- Les bandes floues ne sont pas du vide : ce sont les zones de texte (accroche en haut, chiffre choc en bas).
- Rend visuellement « pro » et évite le rendu amateur du zoom numérique.

Exception : Tacoma, dont les images sont emblématiques en 4:3 → la vidéo occupe 1080×810, laissant 555 px en haut et en bas.

---

## 5 ter. Grille de texte (v6 — remplace les cartons libres)

Avant la v6, chaque carton était composé à la main : tailles de 27 à 230 px,
positions de 1400 à 1620 px. Résultat illisible comme identité.

La v6 impose **deux emplacements fixes**, et deux seulement :

```
┌─────────────────────────┐
│ ⚠ 02/03                 │  ← badge, toujours en haut à gauche
│       2 MM              │  ← CHIFFRE CHOC : y = 300, centré
│                         │
│   ┌─────────────────┐   │
│   │     VIDÉO       │   │  ← bande nette 1080×810 à y = 555
│   └─────────────────┘   │
│   DEUX MILLIMÈTRES      │  ← SOUS-TITRE : y = 1560, centré
└─────────────────────────┘
```

| Élément | Spécification |
|---|---|
| **Chiffre choc** | Montserrat 150 px Black, contour 12, y = 300, 2 lignes max |
| **Sous-titre** | Montserrat 80 px, blanc `#F5F7FA`, contour noir 8, y = 1560 |
| **Mot actif** | cyan `#22D3EE`, un seul mot à la fois |
| **Découpage** | 2 à 3 mots, coupure aux virgules et aux points |
| **Largeur max** | 960 px — au-delà, on coupe la ligne, jamais on ne réduit la police |

### Le CTA de fin (règle du 29/11/2026)

`ABONNE-TOI` seul est une injonction sèche : il ne donne aucune raison de
s'abonner. Le CTA doit porter une **promesse**.

| Élément | Spécification |
|---|---|
| Texte | `ABONNE-TOI` + **une promesse propre à l'épisode**. L'exemple « mystères de la Terre » illustre la *forme* (une raison de s'abonner), pas le contenu : ne jamais le recopier tel quel. |
| Durée | **1,5 s** minimum (contre 0,9 s en v6) |
| Réglage | le fondu de sortie ne doit **jamais** assombrir le CTA (0,35 s max) |
| Avant le CTA | une question ouverte qui crée le manque, plutôt qu'un résumé |

Le CTA n'est pas décoratif : c'est la seule action demandée au spectateur.


Le sous-titre est rendu en **ASS via libass**, pas en images : une seule piste,
synchronisée sur la voix mot par mot. Les timings viennent d'edge-tts, donc ils
sont exacts par construction.

**Ce qui a disparu :** les cartons de 27 px en bas, les tailles variables, les
textes qui chevauchent la vidéo. Un seul emplacement par fonction.

---

## 6. Rythme de montage

| Segment | Durée | Fonction |
|---|---|---|
| Hook | 0 – 3 s | image choc + phrase d'accroche |
| Contexte | 3 – 12 s | on pose le décor, chiffres clés |
| Montée | 12 – 35 s | ça se dégrade, la tension monte |
| Choc | 35 – 45 s | le moment que tout le monde attend |
| Chute | 45 – 52 s | explication + question ouverte |

Règle : **un changement d'image toutes les 2 à 3 secondes maximum.** Jamais d'image fixe plus de 4 s (sauf effet Ken Burns en mouvement).

---

## 7. Audio

- Voix : dry, sans reverb, volume normalisé à **−14 LUFS** (standard TikTok/YouTube).
- Musique : **jamais intégrée au montage**. Elle sera ajoutée dans l'app TikTok (catalogue libre de droits + bonus algorithmique).
- Silence : un blanc de 0,4 s juste avant le « choc » augmente l'impact.

---

## 8. Export

| Paramètre | Valeur |
|---|---|
| Conteneur | `.mp4` |
| Codec vidéo | H.264 (`libx264`) |
| Résolution | 1080 × 1920 |
| Images/s | 60 |
| Codec audio | AAC 192 kb/s, 48 kHz |
| Profil | High, niveau 4.2 |
| Débit | CRF 18 (qualité constante, pas de débit fixe) |

---

## 9. Mentions obligatoires

- Crédit source en bas pendant 2 s minimum : `NASA` / `Internet Archive — domaine public`.
- Aucune image dont les droits ne sont pas confirmés (pas de presse, pas de Getty, pas de capture TikTok).
