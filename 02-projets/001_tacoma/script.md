# Projet 001 — Le pont de Tacoma Narrows

- **Durée cible** : 52 s
- **Sources visuelles** : `01-sources\archive\tacoma\CEP176_tacoma_collapse.mpg` (125 s, 720×480, domaine public, Internet Archive `CEP176`)
- **Statut** : script validé, en attente de voix + montage

---

## Hook (0 – 3 s)

**Image** : tablier tordu à l'extrême (extrait 00:01:48 → 00:01:51)

**Voix** : « Ce pont était le troisième plus long du monde. Il a tenu quatre mois. »

**Texte à l'écran** : `4 MOIS` en rouge, plein cadre.

---

## Contexte (3 – 12 s)

**Image** : vue d'ensemble du pont et de la ville (00:00:00 → 00:00:06)

**Voix** :
« 1940. Le pont de Tacoma Narrows, dans l'État de Washington. 1 800 mètres de long, une seule travée, et une particularité : sa chaussée est un simple mur plein, pas une structure à claire-voie. »

**Texte** : `1940 — 1 800 m` puis `chaussée pleine` (cyan).

**Pourquoi ce passage ?** On plante un détail technique qui semble anodin — c'est lui qui va tuer. Le spectateur ne le sait pas encore, mais son cerveau enregistre.

---

## Montée (12 – 32 s)

**Image** : la foule qui regarde (00:00:52 → 00:00:55), puis le tablier qui se tord (00:00:56 → 00:01:02)

**Voix** :
« Dès le premier jour, les ouvriers l'ont senti bouger. Ils l'ont surnommé « Gertie la Galopante ». Le vent s'engouffre sous la chaussée pleine et la soulève. Elle se tord. Pas de haut en bas : en torsion. Une moitié monte pendant que l'autre descend. »

**Texte** : `« Gertie la Galopante »` puis `TORSION` en rouge.

**Montage** : couper toutes les 2 s, alterner plan large / plan rapproché pour créer le vertige.

---

## Choc (32 – 44 s)

**Image** : effondrement, la travée centrale tombe (00:01:52 → 00:02:00)

**Voix** *(ralentir, baisser d'un ton)* :
« Le 7 novembre 1940, à 68 km/h de vent — une brise. Le tablier se met à tourner sur lui-même à 45 degrés. Puis il casse. »

**Silence** : 0,4 s de blanc juste avant « Puis il casse. »

**Texte** : `68 km/h` en rouge, seul sur fond noir.

---

## Chute (44 – 52 s)

**Image** : l'eau, puis retour sur l'épave

**Voix** :
« Un chien est mort. C'est tout. Et pourtant, cette catastrophe a réécrit toutes les règles du génie civil. Aujourd'hui, chaque pont suspendu du monde est calculé pour résister à ce que Tacoma n'avait pas prévu : lui-même. »

**Texte final** : `La leçon de Tacoma` + `⚠ 01/03`

**CTA implicite** : pas de « abonne-toi » explicite — on laisse la question ouverte, l'algorithme fait le reste.

---

## Découpage technique

| Séquence | Source `in` | `out` | Effet |
|---|---|---|---|
| 1 Hook | 00:01:48 | 00:01:51 | recadrage 9:16, contraste +10 % |
| 2 Contexte | 00:00:00 | 00:00:06 | vue d'ensemble, léger zoom avant |
| 2b Ambiance | 00:00:42 | 00:00:48 | panoramique ville depuis le pont |
| 3 Montée | 00:00:52 | 00:01:02 | foule puis torsion, coupes 2 s |
| 3b Preuve | 00:01:40 | 00:01:48 | piéton sur le tablier incliné |
| 4 Choc | 00:01:52 | 00:02:00 | effondrement, ralenti ×0,5 |
| 5 Chute | 00:02:00 | 00:02:05 | poussière / eau, fondu noir |

**Timecodes vérifiés par extraction d'images** (planches `06-travail\verif_tacoma\` et `verif_tacoma2\`).
Contenu réel de la source :

| Timecode | Contenu observé |
|---|---|
| 00:00 – 00:10 | plans d'ensemble, voitures, ville |
| 00:00:42 | caméra sur le pont, voitures |
| 00:00:46 | panorama vallée depuis le tablier |
| 00:00:52 | foule de badauds, homme en lunettes au premier plan |
| 00:00:56 – 01:02 | tablier qui se tord (le plan le plus célèbre) |
| 01:00 | tablier vu depuis la chaussée, inclinaison forte |
| 01:40 – 01:48 | piéton seul sur le tablier incliné |
| 01:48 | torsion extrême |
| 01:52 – 02:00 | effondrement, chute dans l'eau |
| 02:00 – 02:05 | projections d'eau, poussière |

**Note** : la vidéo source est en 4:3 (720×480). Recadrage 9:16 = on perd les côtés. À vérifier plan par plan qu'aucun élément clé n'est coupé.
