# Projet 002 — La fuite de l'ISS

- **Durée cible** : 50 s
- **Sources visuelles** (inventaire complet : `assets\INVENTAIRE.md`) :
  - `assets\iss_earth_views.mp4` — 640×360, 200 s (b-roll Terre)
  - `assets\iss_spacewalk.mp4` — 640×360, 352 s (sortie extravéhiculaire)
  - `assets\images\soyuz_amarre_iss.jpg` — 8256×5504
  - `assets\images\cupola_interieur.jpg` — 5568×3712
  - `assets\images\detecteur_fuite*.jpg` — 4928×3280
  - `assets\images\iss_exterieur_flyaround.jpg` — 4096×4096
  - `assets\images\soyuz_ms09_atterrissage.jpg` — 1920×1450
- **Statut** : script rédigé, en attente de voix + montage

---

## Hook (0 – 3 s)

**Image** : photo `detecteur_fuite.jpg` avec zoom lent, ou intérieur ISS

**Voix** : « À 400 kilomètres au-dessus de la Terre, l'air de la station spatiale commence à fuir. »

**Texte** : `400 KM` en cyan, puis `FUITE` en rouge.

**Pourquoi ce hook ?** Il combine trois leviers : altitude (vertige), huis clos (peur), et une horloge implicite (l'air s'en va). Le cerveau veut savoir combien de temps il reste.

---

## Contexte (3 – 12 s)

**Image** : `iss_earth_views.mp4` — la Terre qui défile

**Voix** :
« 29 août 2018. Six astronautes vivent dans la Station spatiale internationale. La pression chute lentement. Trop lentement pour être une erreur de capteur. »

**Texte** : `29 AOÛT 2018` + `6 PERSONNES À BORD`

---

## Montée (12 – 30 s)

**Image** : `soyuz_amarre_iss.jpg` (deux Soyouz amarrés, Ken Burns) puis `cupola_interieur.jpg`

**Voix** :
« Les équipes remontent le fil. La fuite ne vient pas de la station : elle vient d'un vaisseau Soyouz amarré. Deux millimètres de trou, dans le module orbital. »

**Texte** : `2 MM` en rouge, très gros.

**Montage** : à chaque chiffre, un léger « punch in » (zoom brutal de 5 %) — technique de retention : le mouvement relance l'attention.

---

## Choc (30 – 42 s)

**Image** : photo `detecteur_fuite_2.jpg`, puis `iss_spacewalk.mp4`

**Voix** :
« Un astronaute bouche le trou avec son doigt. Puis du ruban adhésif. Puis de la résine époxy et de la gaze. Pendant ce temps, l'air continue de sortir par un trou de la taille d'une pointe de stylo. »

**Silence** : 0,4 s avant « l'air continue de sortir ».

**Texte** : `DOIGT → RUBAN → ÉPOXY` (trois mots qui apparaissent un par un)

**Pourquoi cette gradation ?** Trois solutions de plus en plus dérisoires face à un vide spatial. C'est l'humour noir involontaire qui rend la scène mémorable.

---

## Chute (42 – 50 s)

**Image** : retour `iss_earth_views.mp4`, plan calme

**Voix** :
« L'enquête conclura à un trou percé à l'usine, puis rebouché à la va-vite. Un défaut de fabrication. Dans l'espace, il n'y a pas de deuxième chance. »

**Texte final** : `DÉFAUT DE FABRICATION` + `⚠ 02/03`

---

## Découpage technique

| Séquence | Source | Effet |
|---|---|---|
| 1 Hook | `images\detecteur_fuite.jpg` | Ken Burns zoom avant 1,0 → 1,12 |
| 2 Contexte | `iss_earth_views.mp4` (00:00:05 → 00:00:13) | 16:9 centré + fond flou |
| 3 Montée | `images\soyuz_amarre_iss.jpg` → `images\cupola_interieur.jpg` | Ken Burns + pan latéral |
| 4 Choc | `images\detecteur_fuite_2.jpg` + `iss_spacewalk.mp4` | coupes rapides |
| 5 Chute | `images\soyuz_ms09_atterrissage.jpg` puis `iss_earth_views.mp4` (00:00:30 → 00:00:38) | fondu noir |

**Mention obligatoire** : `Photos : NASA — domaine public` en bas, 2 s.

---

## À vérifier avant montage

- [x] Durées et résolutions contrôlées avec `ffprobe` → voir `assets\INVENTAIRE.md`.
- [x] Photos assez grandes pour le zoom (minimum 1920 px de large) → OK.
- [x] `iss_cupola.mp4` écarté (320×212, 15 fps) et remplacé par `cupola_interieur.jpg`.
- [ ] Le trou de 2 mm est confirmé par la source officielle (rapport Roscosmos / déclarations NASA) — ne pas inventer de chiffre.
