# Competitive analysis

Method: the last 8–12 videos of each competitor were listed through the platform's public pages, then downloaded and measured locally with `ffprobe` and FFmpeg scene detection. Figures below are measured on 2026-12-01, not estimated.

## Why this document exists

The first three episodes performed almost identically and were judged "fine" by intuition. They were not: completion sat at 24–33 % and nobody shared them. This analysis replaced intuition with numbers, and most of the initial assumptions turned out to be wrong.

## Measured data — French accounts

| Account | Duration | Views | Median views | Notes |
|---|---|---|---|---|
| @docnozman | 85–208 s | 50 k – 2.1 M | ~736 k | face on camera, practical experiments |
| @zebroloss_yt | 70–120 s | 12 k – 101 k | ~35 k | astronomy, highest engagement rate |
| @monsieurlechat94 | 45–121 s | 5 k – 97 k | ~23 k | physics teacher, humour |
| @scilabus | 71–171 s | 1.6 k – 20 k | ~3 k | everyday science |
| @ordresdegrandeur | 44–157 s | 507 – 1 290 | ~0.9 k | **faceless in French** |

## Measured data — faceless accounts (the decisive cohort)

| Account | Format | Median views | Like rate |
|---|---|---|---|
| @stellasciences | 62–67 s, generated visuals | **433 k** | **12.3 %** |
| @youbuiltit | 66–78 s, isometric 3D | **129 k** | 5.9 % |
| @zee_famm | 76–118 s, single 3D scene | 28 k | 8.0 % |
| @animagraffs | 128–763 s, 3D cutaways | 7.8 k | **1.0 %** |
| @theengineeringmindset | 30–114 s, schematics | 1.9 k | 4.2 % |
| @primalspace | 65–108 s | 1.4 k | 3.7 % |
| @jaredowenanimations | 50–114 s, high-end 3D | **1.2 k** | 5.3 % |
| @hazegrayart | 29–59 s, rocket renders | **0.4 k** | 4.8 % |

## What the numbers destroyed

**1. Beautiful 3D does not create views.** Four separate accounts produce better 3D than this project and sit between 400 and 8 000 median views. One of them renders the Hoover Dam in detail with a 1 % like rate.

**2. The “technical explanation” register is a trap.** CPU caches, rectifier bridges, dam construction: 40 measured videos, none above 50 000 views. These topics only interest people who already know the subject.

**3. Faceless in French is not an advantage by itself.** The one French faceless account measured sits at roughly 900 views per video.

**4. Cuts do not create retention.** The 2.2 M-view video has the *longest* average shot (4.7 s); the account cutting every 1.8 s has 12 700 views.

**5. Resolution and loudness are not levers.** A 2.1 M-view video plays at 576 × 1024.

## What survived

Only two engines work without a face:

| Engine | Example | Works because | Usable here |
|---|---|---|---|
| Transformation of a familiar object | @youbuiltit | the viewer stays to see the result | yes |
| “This is about you” | @stellasciences | the viewer is the subject | no — its visuals are generated |

The second outperforms the first and is excluded by the project's rule against generated imagery. That leaves **one proven engine**: transformation.

## Decisions applied

1. Duration moved from 42 s to 62–67 s.
2. The episode must show a transformation with a stake, not explain a mechanism.
3. A payoff every 3–5 seconds; no static establishing shot.
4. Shot length 3–5 s, with no reward for cutting faster.
5. 60 fps and −14 LUFS kept — conforming to the best performers costs nothing.

## Method limits

- Only the last 8–12 videos per account were sampled, not full histories.
- Retention is not exposed publicly; view counts and like rates are measured, watch time is not.
- Three handles turned out to be non-existent or unrelated accounts and were discarded rather than counted.
