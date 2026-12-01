# 004 — La porte d'avion qui ne peut pas s'ouvrir

**Sujet.** En plein vol, une porte d'avion est bloquée par la pression : environ 9 tonnes sur un panneau
de 1,8 m². Et même sans cette force, sa forme l'empêche de sortir.

## Script (42 s, 127 mots)

| Temps | Voix | Visuel |
|---|---|---|
| 0,0–5,0 | Même l'homme le plus fort du monde ne pourrait pas ouvrir cette porte en plein vol. | réel → 3D |
| 5,2–9,0 | Neuf tonnes d'air la plaquent contre son cadre. L'équivalent de six voitures. | 3D + HUD |
| 9,2–13,7 | Et ce n'est pas la serrure. C'est la pression, qui monte à chaque mètre. | 3D, jauge |
| 13,9–17,6 | Mais le vrai piège est ailleurs : dans la forme de la porte. | coupe, réel |
| 17,9–24,8 | Une porte d'avion est plus grande que son cadre. Pour l'ouvrir, il faut d'abord la tirer vers l'intérieur. Contre ces neuf tonnes. | 3D porte-bouchon |
| 25,0–30,0 | Plus l'avion monte, plus la pression la verrouille toute seule. Comme un bouchon trop large pour son goulot. | 3D |
| 30,2–34,3 | Pourtant, au sol, un passager peut l'ouvrir. À ton avis, pourquoi ? | réel, tarmac |
| 34,5–41,5 | La réponse est dans la pression. Et à dix mille mètres, même l'homme le plus fort du monde ne pourrait pas l'ouvrir. | boucle |

La question n'est **jamais** répondue dans la vidéo : la réponse va dans le commentaire épinglé.

## Vérification du chiffre

- pression cabine à 10 000 m ≈ 0,75 bar (cabine à ~2 400 m)
- pression extérieure ≈ 0,26 bar
- écart ≈ 0,49 bar ≈ 5 t/m²
- porte ≈ 1,8 m² → **≈ 8,8 t**, arrondi à 9 t

## Technique

- **3D Three.js** rendue frame par frame via Chrome headless (`setTime(t)` déterministe).
- Modèle : paroi percée (ExtrudeGeometry avec trou), porte plus grande que l'ouverture, joint, hublot,
  poignée, boulons, flèches de pression en volume, poussière.
- Éclairage : rim light cyan, remplissage chaud, environnement sombre généré (PMREM).
- Post-traitement : bloom discret, vignette.
- Sous-titres ASS karaoké, ancrage fixe du sujet.

## État

En production. Le teaser de 12 s a révélé une rupture de texture trop brutale entre la 3D et le schéma 2D :
la séquence de pression est donc reprise **dans la scène 3D** avec un HUD (jauge, compteur, `9 TONNES`).
