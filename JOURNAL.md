# Journal de bord

Chaque entrée consigne une décision, une mesure ou un échec — pas une intention.

---

## 27–28/11/2026 — Mise en place

- Arborescence de production, charte visuelle, polices (Inter, Montserrat).
- Premier moteur de montage réutilisable (`video_kit.py`) : cache par plan, mode aperçu, contrôles avant rendu.
- Premiers épisodes : 001 (Tacoma) et 002 (ISS).

## 29/11/2026 — Publication des trois premiers épisodes

- Publication programmée via Buffer : 10 h, 14 h, 18 h (heure locale).
- Chiffres à 24 h (API Buffer) :

| Épisode | Vues | Likes | Commentaires | Partages | Temps moyen |
|---|---|---|---|---|---|
| 002 ISS | 679 | 11 | 0 | 0 | 13,2 s |
| 003 EVA | 683 | 9 | 0 | 0 | 10,6 s |
| 001 Tacoma | 633 | 5 | 0 | 0 | 10,0 s |

- **Enseignement** : 665 vues en moyenne pour 6 500 abonnés (≈ 10 % de la base atteinte), complétion 24–33 %,
  zéro partage. Le problème se situe dans les trois premières secondes, pas dans la fin.

## 30/11/2026 — Audit et refonte

- Extraction des premières images des trois vidéos : les trois ouvertures montrent un **plan fixe sombre**
  et un **chiffre ambigu** (`400 KM`, `4 MOIS`), sans visage ni action.
- Mesure de la voix : variation de hauteur 3,3 demi-tons (correcte), débit 192 mots/min (rapide).
- Décisions :
  - hook = **menace concrète en 2 s** ;
  - plein écran avec **point focal**, fin des bandes floues ;
  - suppression des badges de série ;
  - sous-titres remontés au-dessus de l'interface ;
  - le CTA parlé disparaît : la question ouverte et le commentaire épinglé prennent le relais.

## 01/12/2026 — Outils et 3D

- Installation de Manim 0.22 (blocage Smart App Control levé sur les DLL non signées) et de
  YouTube-AI-Motion-Graphics + Playwright.
- Premiers schémas Manim (pression, porte-bouchon) en 1080×1920@60.
- Scène **Three.js** : porte d'avion modélisée, pression en volume, rendu 5 s.
- Teaser de 12 s assemblé : le passage réel → 3D est bon, mais le schéma 2D qui suit paraît vide.
  → décision : poursuivre la séquence **dans la même scène 3D** avec un HUD, au lieu de changer de texture.
