# Architecture

This document describes how Quantix Studio is built and **why** each layer exists. It is written for someone who has to maintain or extend the pipeline, not only read it.

## Design principles

| Principle | Consequence in the code |
|---|---|
| **Determinism** | Frame *n* is always computed at time *n / fps*. No frame is captured from a live render loop. |
| **Incremental work** | Every shot is cached by an MD5 fingerprint of its parameters. Changing one shot costs one shot. |
| **Measurement over intuition** | Editorial rules live in `docs/` next to the numbers that justify them. |
| **Fail closed** | A render that fails one of the five checks is never delivered. |
| **Separation of concerns** | Generation, composition, verification and delivery are independent stages. |

## Layers

### 1. Episode data (`src/episodes/`)

An episode is **data, not code**: an ordered list of shots, each with a type (`vid`, `img`, `anim`), a source, a focal point, a duration and optional text. Adding an episode never means editing the engine.

### 2. Shot engine (`src/video_kit.py`)

Responsibilities:

- resolve each shot into a rendered clip;
- cache the result by fingerprint;
- assemble the timeline;
- expose a preview mode at 50 % resolution.

The cache key covers source file, crop, focal point, duration, playback speed and text overlay — anything that would change the pixels.

### 3. Renderers

| Renderer | Used for | Notes |
|---|---|---|
| FFmpeg | real footage, photos, final encode | `zoompan` for slow push-ins, `xfade` for transitions |
| Manim | vector schematics, numbers | sharp typography, no textures |
| Three.js | legacy 3D scenes | being replaced |
| Blender 4.5 / EEVEE | 3D scenes, materials, lighting | migration in progress |

Blender is used headless (`-b`) and scripted in Python, so a scene is reproducible from a file, not from manual manipulation.

### 4. Subtitles (`src/soustitres.py`)

Word timings are derived from the words actually spoken, then grouped into 2–3 word chunks. The output is a **single ASS track** rendered by libass — not a stack of image overlays.

Placing subtitles in the central third is not cosmetic: the lower part of a vertical video is covered by the platform interface.

### 5. Verification (`src/verifier.py`)

Five checks, run on the exported file:

1. decoded audio duration;
2. audio packet count and last PTS;
3. caption count, by colour;
4. integrated loudness and true peak;
5. resolution and frame rate.

A production render that fails any check is rejected before publication.

### 6. Delivery

- files are hosted on Supabase Storage;
- scheduling goes through the Buffer API;
- publication is always a **human decision**, never automatic.

## Output contract

Every delivered file satisfies:

| Property | Target |
|---|---|
| Container / codec | MP4 / H.264 |
| Resolution | 1080 × 1920 |
| Frame rate | 60 fps |
| Loudness | −14 LUFS integrated |
| True peak | ≤ −1 dBFS |
| Silence | no gap longer than 0.3 s |
| Text safe area | central third only |

## Determinism in practice

Two runs of the same episode must produce the same frames. This rules out:

- rendering from a live browser canvas;
- relying on wall-clock timing;
- letting the encoder pick variable frame rate.

The pipeline therefore renders frame sequences, or renders with an explicit constant frame rate, and encodes afterwards.

## Failure modes learned the hard way

| Symptom | Root cause | Fix |
|---|---|---|
| Subtitles drift mid-video | the TTS engine resets timestamps inside long text | synthesise sentence by sentence |
| Drifting crop | incremental zoom computed from the previous frame | anchor each shot to a focal point |
| Stuttering 3D | screenshot capture of a live canvas | compute each frame at an exact time |
| Executable silently refused | OS application-control policy | inspect the Code Integrity log |
| Download stalls | unstable link, no resume | resumable transfers with size verification |
