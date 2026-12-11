---
name: image-gen
description: "Canonical local image-generation workflow (ComfyUI + AMD RX 6600 XT): z_image_turbo_int8_convrot via gen_z.py is THE model for everything (characters, sprites, sheets, scenes, backgrounds, cards, props, drafts), animagine-xl-4.0-opt via gen.py is a documented backup only, proven recipes, anatomy negatives, face detailing, turnaround sheets, and the mandatory ledger rule. Encodes all experience to date — follow it instead of rediscovering."
---

# image-gen — canonical anime generation workflow

## 0. Machine setup (do once per PC, verify per session)

Portable env contract — NO machine paths below, only variable names.
Full install instructions (no binaries in this repo, ever):
`docs/MACHINE-SETUP.md`.

- Server: `start-comfyui.ps1` in this repo (`COMFY_DIR` + `COMFY_PYTHON`
  required; port parsed from `COMFY_URL`, default 8188) → patientx-cfz
  fork flags `--lowvram --disable-pinned-memory --preview-method auto
  --disable-auto-launch`. The launcher DETACHES the server (Start-Process;
  logs land in `COMFY_DIR\user\logs\`) and forces UTF-8 + `TQDM_DISABLE=1`.
  Never launch ComfyUI inheriting a shell's console pipes: a dead parent
  leaves a dead stderr handle and every job then fails at the first tqdm
  write (`OSError [Errno 22]`, proven 2026-10-20).
- GPU: AMD RX 6600 XT (gfx1032) via TheRock nightly builds — official ROCm
  7.x lacks gfx1032. Adrenalin 26.x + TdrDelay/TdrDdiDelay=60+.
- Checkpoints (installed per MACHINE-SETUP §3, never committed):
  **`z_image_turbo_int8_convrot` + CLIP `qwen_3_4b_fp8_mixed` + VAE `ae`
  — THE MODEL FOR EVERYTHING. Submit via `gen_z.py` (8-step proven graph).
  Primary and default for all final work: anime characters, sprites,
  character sheets, scenes, backgrounds, cards, props, and quick drafts.
  Evidence (2026-12-11 audit): 68/68 shipped asset workflows in
  `project-FATHER/characters/heroine_2d` used this UNET; zero used a
  checkpoint model.** `animagine-xl-4.0` + `-opt` is **BACKUP ONLY** —
  `gen.py` with explicit `--ckpt/--steps/--cfg`, used only when Z-Image
  repeatedly fails one specific subject and the attempt history is in the
  ledger; never the default, never a silent fallback.
  `sd_xl_base_1.0` (logos/marks only).
  **`sd_xl_turbo_1.0_fp16` was REMOVED from the machine (2026-10-20):** the
  4-step draft recipe it rode on produced misleading "final-looking" mush
  (root cause of a banner-rebuild failure chain); never re-install it for
  regular work — Z-Image covers quick drafts too (`gen_z.py`, 1024²).
- Paths: `COMFY_URL` (server), `COMFY_INPUT` (REQUIRED), `ART_OUTPUT_DIR`
  (default `output/` in repo — the single staging folder),
  `ART_ESRGAN_MODEL` (REQUIRED for esrgan), `ART_VENV_PY`,
  `ART_PIPELINE_DIR`, `HF_HOME`. Scripts fail loudly naming the missing
  var.
- Gated downloads: `hf` CLI (v2.x name — `huggingface-cli` is dead).
- Ops (start/probe/queue/stop without losing time): `docs/COMFYUI-OPS.md`
  — REQUIRED reading before scripting any run (documents the
  `Invoke-WebRequest /` non-interactive probe bug).
- Crash ban (measured): plain `euler` above 512px kills the GPU. Finals use
  `euler_ancestral` (Animagine) / `dpmpp_2m/karras` (SDXL base) /
  `res_multistep` (Z-Image — fixed in `gen_z.py`). Clients must enforce
  this (exit, don't run). Prompt ban (measured 2026-10-20): stacking
  "cinematic/haze/shallow depth of field/bokeh" on SDXL base yields fog;
  concrete subjects + composition guards hold detail. Off-bucket sizes
  (e.g. 1344×768) = BSOD risk through the wrapper — 1024×1024 only, or
  proven native buckets.

## 1. Recipe table (start here, deviate only with a ledger note)

| use | ckpt | sampler / sched | steps / CFG | size |
|---|---|---|---|---|
| smoke probe | z_image_turbo_int8 (via `smoke.py` → `gen_z.py`) | res_multistep / simple (frozen) | 8 / 1.0 | 1024² |
| **everything final (default)** | **`gen_z.py` / z_image_turbo_int8_convrot** | res_multistep / simple (frozen) | 8 / 1.0 | 1024² or 1280×720 — **the only two probed sizes** (§1.1) |
| characters, sprites, sheets (final) | `gen_z.py` / z_image_turbo_int8_convrot | res_multistep / simple (frozen) | 8 / 1.0 | 1024² (proven: full-body 1024² trims and cuts cleanly) |
| anime scene / background (final) | `gen_z.py` / z_image_turbo_int8_convrot | res_multistep / simple (frozen) | 8 / 1.0 | 1280×720 landscape, or 1024² for portrait sources |
| portrait/9:16 output | same render, then **crop/outpaint in post** | — | — | never render 720×1280 — banned (§1.1) |
| logos/marks | sd_xl_base_1.0 via `gen.py` | dpmpp_2m / karras | 40 / 7.0 | 1024² native |
| quick draft (never ship) | `gen_z.py` / z_image_turbo_int8_convrot | res_multistep / simple (frozen) | 8 / 1.0 | 1024² |
| **backup only** — a subject Z-Image provably fails | animagine-xl-4.0-**opt** via `gen.py` | euler_ancestral / normal | 28 / 5.0 | 832×1216 portrait, 1024² square |

**One model, one graph.** `gen_z.py` is the submitter for every final. The
animagine row exists so a documented failure has an escape hatch — reaching
for it before Z-Image has been tried and recorded is a pipeline violation,
not a preference.

Native buckets only — off-bucket sizes degrade anatomy by themselves.

### 1.1 Z-Image-Turbo resolutions (official buckets + machine verdicts)

Official buckets (demo `app.py` `RES_CHOICES`, 2026-10-16; rule from the
repo README: total area 512²–2048², any aspect ratio):

| category | 1:1 | 4:3 / 3:4 | 3:2 / 2:3 | 16:9 / 9:16 | 21:9 / 9:21 | misc |
|---|---|---|---|---|---|---|
| 1024 | 1024² | 1152×864 / 864×1152 | 1248×832 / 832×1248 | **1280×720** / 720×1280 | 1344×576 / 576×1344 | 1152×896 / 896×1152 (9:7) |
| 1280 | 1280² | 1472×1104 / 1104×1472 | 1536×1024 / 1024×1536 | 1536×864 / 864×1536 | 1680×720 / 720×1680 | 1440×1120 / 1120×1440 (9:7) |
| 1536 | 1536² | 1728×1296 / 1296×1728 | 1872×1248 / 1248×1872 | 2048×1152 / 1152×2048 | 2016×864 / 864×2016 | 1728×1344 / 1344×1728 (9:7) |

Machine verdicts (RX 6600 XT gfx1032, 8 GB, measured 2026-10-16):

- PROVEN: 1024² (~100–160 s/gen), **1280×720** (50–130 s/gen — fastest,
  exact viewport match for 1280×720 landscape targets).
- BANNED: **1536×864** — VAE decode stalls gfx1032 (8+ min silence at
  `AutoencodingEngine prepared`, queue timeouts, process kill took the
  server down with it). Larger buckets untested = banned until probed.
- BANNED (measured 2026-12-11): **720×1280** — the 9:16 portrait twin of the
  proven landscape bucket is NOT symmetric on this card. A real job sat in
  the queue past 300 s with GPU at 3%, then failed at `VAEDecode` with
  `CUDA error: unspecified launch failure` / `hipErrorLaunchFailure`.
  Same failure class as 1536×864. Portrait work is produced at **1024² or
  1280×720 and cropped**, never by rotating a proven bucket.
- Policy (binding): never batch on an unprobed size. One still-life probe
  first; a size that stalls decode once is banned, not retried. A bucket
  appearing in the official resolution table is NOT a verdict — the table
  is the model's vocabulary, this list is the card's.
- Operational preference (binding): **change resolution rarely, and match the
  surface, not the subject.** **1024²** is the battle-proven default and the
  correct source for every portrait surface (heroes, cards, sprites, the
  9:16 home screen) and for props/drafts. **1280×720** is for landscape
  surfaces only (battle stage in landscape, world map, desktop home).
  Assign a size to a *surface*, never to a batch convenience: rendering a
  9:16 target from a 16:9 source throws away most of the frame and crops
  through a composition authored for the wrong aspect. Do not re-roll sizes
  inside a batch — every bucket change pays model re-init and re-opens
  decode risk.

## 2. Prompt patterns

- Tag-style, comma phrases. Composition guards always:
  `centered with generous margins on all sides`, `facing viewer`,
  `full body` (forces complete bodies, no cropped torsos).
- **Z-Image takes tag-style prompts as well** — the shipped
  `project-FATHER` characters and scenes are Z-Image renders driven by the
  same comma-phrase grammar (e.g. `1girl, solo, anime heroine, … full body
  head to feet, feet planted on the ground, facing viewer, centered with
  generous margins on all sides, plain solid white background`). Write one
  prompt grammar for the whole pipeline; do not switch grammars per model.
- **Sprite prompts are assembled, not written.** Four parts — frozen canon
  (identity), pose/affect (the only variable), tail (framing + finish),
  frozen negative — plus seed-lock per character. Full contract, clause
  table and evidence: `docs/SPRITE-PROMPTS.md`.
- **Props stay outside the silhouette.** A weapon held across the body's
  centerline fuses with torso and hands at 8 steps (`point-down greatsword`
  failed; `rapier down at her side` worked, same seed and prompt body).
  Generate the character clean; add centerline props as a separate ornament.
- Character sheets: `character reference sheet`, plain white/light
  background, `neutral expression`, outfit locked per phrase.
- Provenance: the `featured/` quality run (seeds 911–919) is archived with
  full workflows in the art-pipeline repo `reference/featured-workflows/`
  — steal structure from those prompts before inventing.

## 3. Negative blocks (layered — use ALL THREE for characters)

1. Base: `lowres, bad anatomy, bad hands, text, error, missing finger,
   extra digits, fewer digits, cropped, worst quality, low quality,
   low score, bad score, average score, signature, watermark`
2. Face (the sharp-eyes upgrade): `deformed face, deformed eyes,
   asymmetrical eyes, crossed eyes, ugly face`
3. Task-specific: photorealistic/3d/neon/monochrome exclusions per brief.

**For character sprites the layering above is not enough** — the shipped
`project-FATHER` block also bans framing and background noise, and those
clauses are load-bearing. Paste this verbatim (append, never remove):

```
lowres, bad anatomy, bad hands, missing finger, extra digits, fewer digits, cropped, worst quality, deformed face, deformed eyes, asymmetrical eyes, crossed eyes, ugly face, watermark, text, duplicate limbs, ghost limbs, extra arms, fused fingers, photorealistic, 3d render, monochrome, legs cut off, feet out of frame, gray background, speckles, noise, gradient background
```

Measured on `starlace/hero_04`, seed 550813, identical positive: with a
hand-written subset the face came back blank, the sword fused through the
torso, and the field was speckled off-white; with the block above, the
same seed produced a resolved face, clean cel lineart and a pure white
field. `gray background, speckles, noise` is what kills keying fringe;
`legs cut off, feet out of frame` is what guarantees a trimmable cutout.

## 4. Face detailing (mandatory for close-up quality)

- Impact Pack FaceDetailer preferred; install if absent and RECORD version.
  Fallback (hires-fix / bbox refiner / RealESRGAN upscale) allowed ONLY
  with the reason named. RealESRGAN-upscale alone is NOT a face detailer.
- Ledger MUST name which detailer ran (answers "are you using it" with
  evidence, not memory).

## 5. Turnaround sheets (character reference for 3D)

- Deliverable: front, left side, right side, back — same outfit/face.
  Posed splash art is never a concept.
- Method: winning look → seed-locked img2img per view + IPAdapter identity
  reference; grade consistency per view in the ledger.
- SF3D input: rembg + square center-crop → 1024px, cut from the FRONT view.

## 6. Cloud fallback (free)

- SeaArt free tier (150 credits/day, ControlNet + character consistency +
  img2img, anime models, no watermark): use for fast look exploration and
  prompt prototyping ONLY. Local stays primary + backup: cloud has queues,
  daily caps, no automation contract, and ledger must be recorded by hand
  (prompt/seed/model/current date per image).
- ZeroGPU demo Spaces (e.g. animagine demos): instant drafts only, same
  ledger-by-hand rule. Never a pipeline stage: no pose control, no Opt
  guarantee, no reproducibility.

## 7. Batch + finish discipline

- Batches of 3 candidates, pick best with written reasons; img2img refine
  at low denoise for finalists only. Never ship un-reviewed drafts raw —
  and never mistake a 4-step draft recipe for a final (the retired
  sd_xl_turbo trap; finals are `gen_z.py` 8-step or `gen.py` with explicit
  `--steps`).
- **Cutouts: use `cutout.py` (2026-12-11).** One command, no per-image
  tuning: `cutout.py --inn IN --out OUT --trim --json`. It builds both a
  plain and an alpha-matted candidate, erodes neutral-white fringe, unblends
  the edge band, scores both on visible artefacts, and keeps the better one
  (matting must win by 15% to be preferred; it clips interior detail on a
  near-tie). It exists because no single matte covers every sprite:
  - a plain learned mask keeps **baked glow** (a lantern bloom survived
    `rmbg --dc` as a large halo);
  - a border flood-fill (`key_white.py`) cannot reach **enclosed** white
    (between legs, inside a ring halo);
  - alpha matting fixes enclosed regions but can nibble thin interior
    details.
  Score terms: `boundary_white` (near-white hugging the edge = the halo you
  see on a dark background) + `2 * stray_white` (white not connected to the
  body = islands/leftover card). A white costume scores on neither, so it
  survives.
- **Legacy tools stay**: `rmbg.py` (raw rembg), `key_white.py` (pure white
  key), `dematte.py`, `atten.py` — reach for them only when `cutout.py`
  misbehaves on a named case, and say which one and why in the ledger.
- Always verify with `verify.py` (magenta composite `(255,0,255)` + JSON
  pixel audit), never by eyeballed previews. Upscale opaque BEFORE masking
  (upscalers invent detail in transparent zones). Trim to the alpha bbox
  before handing an asset to a layout.
- Warm-server limit (OBSERVED 2026-10-16, cause UNCONFIRMED): full Windows
  BSOD during prolonged warm-ComfyUI generation. Restart the server
  between long batches; never leave it warm overnight. One server, one
  job at a time; prove it down after (`/` connection-refused).
- **Decode crash leaves a wedged worker (measured 2026-12-11).** After a
  failed `VAEDecode`, the process can stay alive with an open port while no
  job ever runs: `/queue` accepts submissions, `running` stays 0, GPU ~2%,
  and `interrupt` + `queue clear` return 200 without helping. "Server
  answers" is NOT "worker alive". Recovery is a PID restart —
  `docs/COMFYUI-OPS.md` §3 (signature) and §7 (procedure). Preflight every
  batch: the previous run must have ended `saved`, not `FAILED`.

## 8. LEDGER RULE (binding — the reason this skill exists)

Every shipped image carries its generation record. Minimum: checkpoint,
full positive + negative prompt, seed, sampler/scheduler/steps/CFG, size,
device flags, detailer + installs with sizes, output sha256. Store as
`<asset-name>.json` (or ledger.md row) BESIDE the asset, same commit.
Never strip PNG workflow metadata before ledgering. An unledgered image is
an anecdote — unrepeatable by design (see: the `featured/` loss,
recovered only from raw ComfyUI outputs).
