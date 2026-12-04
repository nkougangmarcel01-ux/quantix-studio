# Free-tier AI pool

A local OpenAI-compatible gateway that spreads work across several free AI
providers and fails over automatically when one quota runs out.

**Why it exists.** Small repetitive jobs — writing a hook, summarising 60
competitor captions, reading a rendered frame — do not need a paid frontier
model. They need *a* model, reliably, without a human noticing which one
answered. Free tiers are enough in aggregate but each has a daily cap, so the
useful unit is not "a provider" but "an ordered chain of providers".

```
OpenCode  ──HTTP──▶  gateway :4000  ──▶  LiteLLM Router  ──▶  provider A
                                            │
                                            ├─ 429 / error ─▶ provider B
                                            ├─ 429 / error ─▶ provider C
                                            └─ 429 / error ─▶ provider D
```

## Components

| Path | Role |
|---|---|
| `config/litellm.yaml` | the only file to edit: model chains, fallback order |
| `src/passerelle.py` | local FastAPI server exposing `/v1/chat/completions` |
| `src/router_ia.py` | standalone router used by scripts (no server needed) |
| `scripts/demarrer_passerelle.ps1` | start / check the gateway |
| `.env` | API keys, git-ignored |

The gateway is **not** the official `litellm --config` server. That server
pulls a `proxy` extra of 80–150 MB — Prisma, PostgreSQL, polars, Azure and
Google Cloud SDKs, an admin panel and billing — for features a single local
user never touches. Here the routing engine is still LiteLLM's `Router`; only
the packaging was replaced by ~150 lines of FastAPI.

## Task aliases

Callers ask for an *intent*, never a vendor. Fallback order is strict, left to
right:

| Alias | 1st | 2nd | 3rd | 4th | 5th |
|---|---|---|---|---|---|
| `coder` | Groq gpt-oss-120b | Gemini 3.5 Flash-Lite | Z.ai glm-4.5-flash | OpenRouter nemotron-3-ultra | Cloudflare gpt-oss-120b |
| `redacteur` | Gemini 3.5 Flash-Lite | Groq gpt-oss-120b | Z.ai glm-4.5-flash | OpenRouter nemotron-3-ultra | Cloudflare llama-3.3-70b |
| `analyste` | Gemini 3.1 Flash-Lite | Groq gpt-oss-20b | Z.ai glm-4.5-flash | OpenRouter ernie-5.5-flash | Cloudflare llama-3.3-70b |
| `vision` | Gemini 3.5 Flash-Lite | Gemini Flash latest | OpenRouter nemotron-vl | — | — |

Aliases are distinct `model_name` entries linked by `router_settings.fallbacks`.
Putting several deployments under one alias would make LiteLLM treat them as a
shuffle pool — the announced order would not hold. That bug was found and
fixed here.

## Measured quotas (2026-12-04)

| Provider | Free allowance | Notes |
|---|---|---|
| Gemini | ~500 req/day per Flash-Lite model, ~20 per Flash | limits are per model *and* per project, not per key |
| Groq | 1 000 req/day | 30 RPM; tool calling supported |
| Z.ai | free `glm-4.5-flash` only | paid models answer `429 insufficient balance` |
| OpenRouter | 50 req/day | 20 RPM; individual `:free` models can be rate-limited upstream |
| Cloudflare Workers AI | 10 000 neurons/day | `llama-3.3-70b` ≈ 1.5 neurons per short call, `gpt-oss-120b` ≈ 5 |
| Ollama | local | no quota, no network |

Aggregate ≈ **2 000 requests/day** across the three text chains.

## Verified behaviour

```
py -3.12 src\test_pool.py            # which model actually answered, per alias
py -3.12 src\test_maillons.py        # each fallback link in isolation
py -3.12 src\test_bascule.py         # forces a break: invalid key on the primary
py -3.12 src\test_vision.py          # reasoning-model budget + image input
```

`test_bascule.py` is the important one: it gives the primary provider a
deliberately invalid key, and the answer still arrives from the fallback. That
is evidence, not a promise.

## Failure modes found the hard way

- **Reasoning models swallow the token budget.** `gpt-oss` with
  `max_tokens=60` spends everything on internal reasoning and returns an empty
  string. Real requests need ≥ 300 tokens. Not a routing failure.
- **`simple-shuffle` breaks the announced order.** Solved with separate
  `-repli` aliases plus an ordered `fallbacks` list.
- **Cloudflare's `moondream` vision model returns 429 on the free plan**, and
  its OpenAI-compatible endpoint rejects `image_url` for that model. Vision
  therefore stays on Gemini and OpenRouter; the limitation is documented in
  the YAML rather than left as a broken fallback.
- **OpenRouter `:free` models can be saturated upstream** (`gemma-4-26b`
  returned 429 while `ernie-5.5-flash` answered). A chain is only resilient if
  its links come from different vendors.

## Operation

The gateway starts at login through the Windows scheduled task
`Passerelle IA LiteLLM`, running `pythonw.exe` so no console window appears.
Execution time limit is disabled, and it keeps running on battery.

```powershell
Start-ScheduledTask   -TaskName "Passerelle IA LiteLLM"
Stop-ScheduledTask    -TaskName "Passerelle IA LiteLLM"
Get-ScheduledTaskInfo -TaskName "Passerelle IA LiteLLM"
```

Logs: `06-travail\blender_setup\passerelle.log`.

Why not `litellm.exe`: Smart App Control blocks unsigned executables on this
machine. `pythonw.exe` is signed, so the task points at it directly.

## Adding a provider

1. Add one entry to `model_list` with a new `model_name` ending in `-repliN`.
2. Append that name to the matching `fallbacks` list, in the desired position.
3. Add the key to `.env` and to `.env.example` (empty value).
4. Restart the task, then run `src\test_maillons.py` — a provider that has not
   answered a real request is not part of the pool.

## Security

- `.env` is git-ignored (verified with `git check-ignore`).
- The gateway listens on `127.0.0.1` only; `LITELLM_MASTER_KEY` can add a
  bearer check if other processes on the machine must be kept out.
- Prompt logging is disabled (`turn_off_message_logging`).
- Keys pasted into a chat transcript should be treated as exposed and rotated
  once the setup is stable.
