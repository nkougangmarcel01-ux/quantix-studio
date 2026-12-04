# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Local OpenAI-compatible gateway exposing four task aliases (`coder`, `redacteur`, `analyste`, `vision`) over five free AI providers, with ordered fallback on quota exhaustion.
- Fallback verification scripts: per-alias test, per-link test, and a forced-break test using an invalid key.
- Windows scheduled task starting the gateway at login through `pythonw.exe`.
- Free-tier measurements for Gemini, Groq, Z.ai, OpenRouter and Cloudflare Workers AI (`docs/free-ai-pool.md`).
- English documentation set: architecture, editorial guidelines, competitive analysis.
- Blender 4.5 LTS / EEVEE rendering path, alongside the legacy Three.js renderer.
- Extension installer that works around a failing extension catalog sync.

### Changed
- Episode 004 reframed from a 42 s explainer to a 66 s transformation format, based on measured competitor data.
- Repository documentation restructured for external readers.

### Fixed
- Subtitles moved to the central third, above the platform interface.
- Download pipeline made resumable, with byte-exact size verification before extraction.
- Fallback order now follows the configuration instead of shuffling, by separating providers into `-repli` aliases linked by an ordered `fallbacks` list.
- Z.ai chain pointed at `glm-4.5-flash`; paid models answered `429 insufficient balance`.

## [0.4.0] — 2026-12-01

### Added
- Episode 004: 3D cutaway scene of an aircraft fuselage section and its plug door.
- Word-accurate subtitle generation from spoken words.
- Five-check verifier (`src/verifier.py`).

### Changed
- Voice direction split into blocks, each with its own rate and pitch offset.

## [0.3.0] — 2026-11-28

### Added
- Episode 003 (EVA-23), episode 002 (ISS air leak), episode 001 (Tacoma Narrows).
- Buffer scheduling and Supabase Storage delivery.
- MD5 shot cache with half-resolution preview mode.

### Changed
- Verification became mandatory before delivery.

## [0.1.0] — 2026-11-20

### Added
- Initial shot engine, voice synthesis and ASS subtitle pipeline.
