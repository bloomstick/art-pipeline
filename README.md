# art-pipeline — shared local image-gen workflow (ComfyUI + rembg)

Single source of truth for the generative-art pipeline used by
`noveldream` (visual-novel sprites/BGs) and `emberpact` (battler
tokens/arenas). Versioned with semver tags; apps consume it as a git
submodule pinned to a tag — never copy these scripts into an app repo.

Provenance: extracted 2026-10-11 from noveldream `tools/art/` at
noveldream@`4ecb3b2` (PR #13: vendored from `C:\AI\media\`, origin
snapshot kept as `WORKFLOW.orig.md`).

## Consuming (pinned, no drift)

In an app repo (mount point `tools/art`):

```powershell
git submodule add https://github.com/bloomstick/art-pipeline.git tools/art
git -C tools/art checkout v1.0.0
git add .gitmodules tools/art
```

Upgrading is always explicit: `git -C tools/art fetch --tags`,
`checkout vX.Y.Z`, verify (`python -m compileall tools/art`, regen one
known asset, compare), commit the pointer bump. Apps may pin different
tags — that is intentional and recorded in each app's
`docs/art-pipeline.md`. Worktrees/clones need
`git submodule update --init` once.

## Prerequisites (machine-level, one-time — full instructions: `docs/MACHINE-SETUP.md`)

Portable env contract (no machine paths here — set per PC, see MACHINE-SETUP):

- ComfyUI server: `start-comfyui.ps1` (`COMFY_DIR` + `COMFY_PYTHON`
  required; port parsed from `COMFY_URL`, default 8188) with patientx-cfz
  fork flags `--lowvram --disable-pinned-memory --preview-method auto
  --disable-auto-launch` (stock ROCm 7.x lacks gfx1032 support).
  Requires Adrenalin 26.x + TdrDelay/TdrDdiDelay=60+.
- Checkpoints (installed per MACHINE-SETUP §3, never committed):
  **`z_image_turbo_int8_convrot` + CLIP `qwen_3_4b_fp8_mixed` + VAE `ae` —
  THE MODEL FOR EVERYTHING** (via `gen_z.py`, 8-step proven graph). This is
  the primary and default for *all* final work — anime characters, sprites,
  character sheets, scenes, backgrounds, cards, props, and quick drafts
  alike. Evidence (2026-12-11 audit): 68 of 68 shipped asset workflows in
  `project-FATHER/characters/heroine_2d` used this UNET; zero used a
  checkpoint model. `animagine-xl-4.0` + `-opt` is a **BACKUP ONLY** — it
  runs through `gen.py` with explicit `--ckpt/--steps/--cfg` and is used
  solely when Z-Image repeatedly fails a specific subject (hands, tight
  multi-character staging) and the attempt history is recorded in the
  ledger. It is never the default, never a silent fallback, and never a
  per-task convenience choice. `sd_xl_base_1.0` (logos/marks only — Opt is
  an illustration model, not a mark tool). **`sd_xl_turbo_1.0_fp16` REMOVED
  from the machine (2026-10-20)** — its 4-step recipe produced draft-quality
  finals; only re-download with a ledger justification.
  IPAdapter (`models/ipadapter` + `models/clip_vision`) for `ipa.py`.
  Upscaler `RealESRGAN_x4plus.pth` (`ART_ESRGAN_MODEL`) for `cupscale.py`.
- Python 3.12 with `rembg[cpu]`, `Pillow`, `numpy`, `opencv-python`
  (any venv; `ART_VENV_PY` for plugin use). `dematte.py` additionally needs
  `pymatting`. `svgprobe.py` is stdlib-only.
- VTracer binary (external, not vendored — licensed third-party tool)
  for logo marks only.

## Scripts (in pipeline order)

| script | purpose |
|---|---|
| `smoke.py` | Server check: waits for ComfyUI, runs one Z-Image-Turbo int8 render via `gen_z.py` (`smoke.py [OUT]`), 1024² |
| `gen.py` | ComfyUI txt2img from a **checkpoint** model. `--prompt --out --ckpt --steps [--cfg --sampler --scheduler --w --h --seed]`. Checkpoint models are BACKUP ONLY (`animagine-xl-4.0-opt`), never the default — primary work uses `gen_z.py`. `--ckpt`/`--steps` are required on purpose. |
| `ipa.py` | Style-locked txt2img via IPAdapter (`--ref` style anchor, `--weight` default 0.5 locked, `--wtype`) |
| `refine.py` | img2img polish / expression variants (`--denoise`, expression-only prompt deltas) |
| `patch.py` | Surgical patch: crop `--box` → img2img repaint → feathered paste-back (anti-hallucination ladder step 1) |
| `cupscale.py` | ESRGAN upscale inside ComfyUI. OPAQUE ONLY, before masking |
| `esrgan.py` | Direct Real-ESRGAN x4 (tile-safe for 8 GB, CUDA→CPU fallback). Alternative to `cupscale.py` when ComfyUI is down |
| `upscale.py` | Pillow Lanczos fallback (CPU, always available) |
| `rmbg.py` | Cutout. `--model birefnet-general --dc` for sprites (see app pipeline docs) |
| `whiten.py` | Corner flood-fill to white (deterministic assist, unproven) |
| `key_white.py` | White-bg keying via border flood-fill + unblended edge band (`key_white.py IN OUT [thr]`) |
| `unwhite.py` | White-background removal by exact unblend (`unwhite.py IN OUT`) |
| `dematte.py` | Closed-form alpha matting refinement (`--rad`; needs `pymatting`) |
| `rmsig2.py` | Signature/cartouche removal via boxed Telea inpaint (`--box --thr`) |
| `finish_e5b.py` | Deterministic badge finish (connectivity/thickness/color rules, navy surround, circular mask; scale-aware flags for HD) |
| `finish_badge.py` | Ring-detect badge finish (Hough circle + vector-drawn gold border) |
| `finish_v2.py` / `finish_v3.py` | Badge finish alternates (radial annulus / elliptical keep) |
| `crop_circle.py` | Circular crop with transparent outside (`--cx --cy --r --feather`) |
| `pop_ears.py` | Badge with ears popping out (circle crop + upper light components pasted back) |
| `rectify.py` | Rectangular full-bleed: navy beyond disc + recenter emblem (`--inn --out [--ecx --ecy --r-fill --navy]`) |
| `atten.py` | Edge attenuation of near-white halo (`atten.py IN OUT [thr sat alph]`) |
| `magenta.py` | Verification: stats + magenta composite (`magenta.py IN OUT`) |
| `svgprobe.py` | Vector audit: fill-color census of VTracer SVG (`svgprobe.py [FILE]`) |
| `finish_upscale.py` | Fixed mapping: staging dir → 2048 webp assets (`--src-dir` defaults to `ART_SRC_DIR` env, `--assets-dir` defaults to the consuming repo's `assets/` dir) |
| `start-comfyui.ps1` | Portable ComfyUI launcher (`COMFY_DIR` + `COMFY_PYTHON` env, port from `COMFY_URL`) |
| `opencode-media-tools.index.ts` | Reference copy of the global opencode plugin (env-based: `ART_COMFY_URL`, `ART_VENV_PY`, `ART_PIPELINE_DIR`) |
| `WORKFLOW.orig.md` | Superseded origin doc from `C:\AI\media\` (provenance only) |

Not vendored (one-off debug, hardcoded single-file paths): `dbg.py`,
`dbg3.py`, `dbg4.py` (ComfyUI node probes), `makepal.py` (palette dump),
`rmsig.py` (superseded by parameterized `rmsig2.py`).

## Vectorizing illustrated art (VTracer recipe, proven 2026-10-13)

Defaults (`stacked` + color-cluster) posterize gradients and fuse
white-on-white. For flat anime/sticker art use
`--hierarchical cutout --clustering watershed` with a curated `--palette`
(+ chroma-key trick for transparency: composite the cutout onto pure
green, trace, drop green-dominant fills — stacked mode paints a
full-canvas underpaint slab, cutout does not). Finish with
`--simplify 1.5` and verify by rendering the SVG (Edge headless
screenshot), never by path counts alone. Small features the regions eat
(fangs, shines) get rebuilt from measured source pixels and spliced in.

## App recipes (live in the apps, not here)

App-specific recipes (cast lists, prompt templates per cast, per-asset
ledgers) live in consuming projects, which point AT this repo
(submodule pin + `image-gen` skill). They reference upstream versions;
they never fork shared logic here. Governance (binding): ALL image work
runs through this repo — amend here, never invent a parallel pipeline.

**Model rule (binding, 2026-12-11): `gen_z.py` / `z_image_turbo_int8_convrot`
for everything.** Characters, sprites, sheets, scenes, backgrounds, cards,
props, and drafts all start on Z-Image. `animagine-xl-4.0-opt` via `gen.py`
is a backup for a subject Z-Image provably cannot render, with the failed
attempts recorded in the ledger. A consumer doc claiming animagine is the
"default for anime character work" is stale — fix it there, not here.

- noveldream `docs/art-pipeline.md`: VN cast recipe, prompt templates,
  per-asset ledgers (`assets/cast/*.json`, `assets/bg/backgrounds.json`,
  `assets/cg/cgs.json`, `assets/cover.json`).
- emberpact `docs/art-pipeline.md`: unit-token / arena / icon recipes
  (UNPROVEN until run on the box), ledgers beside shipped assets.

**Painted backgrounds that sit behind UI** (gacha reveals, menus, results,
loading) are a different asset class from splash art and fail differently:
pack four structures into one frame and an 8-step turbo graph smears every
one of them. Rules, prompt shape, negatives and the scrim test:
`docs/BACKDROP-PLATES.md`.

**Character sprites are assembled from a frozen contract**, not written per
shot: canon block + pose + tail + the full negative, seed-locked. Dropping
clauses from that negative produces a different class of image on the same
seed. `docs/SPRITE-PROMPTS.md`.

## Places (disambiguation — read before generating)

| Place | What it is | Rule |
|---|---|---|
| This repo | Versioned workflow: scripts, recipes, `skills/image-gen/SKILL.md`, `reference/` | Single source of truth; semver tags; apps pin via submodule |
| `output/` (here, git-ignored) | Staging for fresh generations | Generate here, curate here, **copy good results into projects** — never work in place, never commit this dir |
| `reference/` (here, committed) | Recovered/proven workflows + notes | Small JSONs + READMEs only, never binaries |
| `C:\AI`, `C:\comfyui-rocm` | Machine-local server, models, venvs | NOT versioned; setup documented in README Prerequisites, never committed |
| `C:\my\projects\hf` (+ `HF_HOME`) | Personal scratch: HF token/cache, recovery dumps | NOT versioned; volatile by design |
| `%TEMP%`, ComfyUI `output/` | Ephemeral raw generations | Harvest promptly (`tools/extract-workflow.py`); assume loss |

## Agent skill

`skills/image-gen/SKILL.md` is the canonical generation workflow (setup,
recipes, negatives, detailer, turnaround, ledger rule). Installed globally
from here — re-install after skill edits:
`Copy-Item skills/image-gen/SKILL.md ~/.config/opencode/skills/image-gen/`.
