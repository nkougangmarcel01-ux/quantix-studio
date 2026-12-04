# Build log

Every entry records a decision, a measurement or a failure — not an intention.

---

## 27–28 Nov 2026 — Setup

- Production tree, visual charter, fonts (Inter, Montserrat).
- First reusable shot engine (`video_kit.py`): per-shot cache, preview mode, pre-render checks.
- First episodes: 001 (Tacoma) and 002 (ISS).

## 29 Nov 2026 — Publishing the first three episodes

- Scheduled through Buffer at 10:00, 14:00 and 18:00 local time.
- Figures at 24 h (Buffer API):

| Episode | Views | Likes | Comments | Shares | Avg. watch |
|---|---|---|---|---|---|
| 002 ISS | 679 | 11 | 0 | 0 | 13.2 s |
| 003 EVA | 683 | 9 | 0 | 0 | 10.6 s |
| 001 Tacoma | 633 | 5 | 0 | 0 | 10.0 s |

- **Finding:** 665 average views against 6 500 followers (≈ 10 % of the audience reached), 24–33 % completion, zero shares.
  The problem is in the first three seconds, not in the ending.

## 30 Nov 2026 — Audit and redesign

- Extracted the opening frames of all three videos: every opening is a **static dark shot** with an
  **ambiguous number** (`400 KM`, `4 MONTHS`), no face, no action.
- Voice measured: pitch variation 3.3 semitones (acceptable), rate 192 words/min (too fast).
- Decisions:
  - hook = **concrete threat within 2 s**;
  - full-frame crop with a **focal point**, no blurred borders;
  - series badges removed;
  - subtitles raised above the platform interface;
  - spoken CTA removed: the open question and the pinned comment take over.

## 01 Dec 2026 — Tooling and 3D

- Installed Manim 0.22 (Smart App Control blocker lifted on unsigned DLLs) plus
  YouTube-AI-Motion-Graphics and Playwright.
- First Manim schematics (pressure, plug door) at 1080×1920@60.
- **Three.js** scene: aircraft door modelled, pressure rendered as volume, 5 s output.
- 12 s teaser assembled: the real → 3D transition works, but the flat 2D schematic that follows looks empty.
  → decision: continue **inside the same 3D scene** with an HUD instead of switching texture.

## 02 Dec 2026 — Blender and the environment

- Measured the machine: integrated GPU, no discrete graphics. Path tracing ruled out; EEVEE chosen.
- Four blockers diagnosed and resolved: silent application-control blocking, DNS failures through a VPN tunnel,
  a Store installer error, and an extension catalog that would not sync.
- Blender 4.5.17 LTS running headless with landscape, molecular, asset-library and Sketchfab extensions.
- Competitive cohort measured: 62 videos across 9 faceless accounts. Conclusion: the
  "technical explanation" register fails; only the **transformation** register survives without generated imagery.

## 04 Dec 2026 — Free AI pool

- Built a local OpenAI-compatible gateway (FastAPI + LiteLLM `Router`) so scripts and OpenCode can ask for an
  *intent* — `coder`, `redacteur`, `analyste`, `vision` — instead of a vendor.
- Rejected the official `litellm --config` server: its `proxy` extra is 80–150 MB of Prisma, PostgreSQL, polars and
  cloud SDKs for an admin panel a single local user never opens. The routing engine is unchanged.
- Five providers verified by real requests: Gemini, Groq, Z.ai, OpenRouter, Cloudflare Workers AI. Aggregate ≈ 2 000
  requests/day.
- Two bugs found by measurement, not by reading the config: `simple-shuffle` was ignoring the announced order
  (fixed with ordered `-repli` aliases), and `gpt-oss` returned empty strings when the token budget went entirely
  into internal reasoning.
- Failover proven by giving the primary provider a deliberately invalid key; the answer still arrived.
- Documented limits honestly: Cloudflare's only image-to-text model returns 429 on the free plan, so vision stays on
  Gemini and OpenRouter; Z.ai's free tier covers `glm-4.5-flash` only.
