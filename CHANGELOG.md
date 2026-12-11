# Changelog — art-pipeline

Shared image-gen workflow. Semver tags (`vMAJOR.MINOR.PATCH`); apps pin
`tools/art` to a tag via submodule. Pipeline fixes bump PATCH, new
scripts/recipes bump MINOR, breaking flag/model changes bump MAJOR.

## [2.0.0] - 2026-10-16 (BREAKING: portable env contract, no local paths)

- Env contract replaces every machine default: `COMFY_URL` (default
  127.0.0.1:8188), `COMFY_INPUT` (REQUIRED), `ART_OUTPUT_DIR` (default
  repo `output/`), `ART_ESRGAN_MODEL` (REQUIRED), `COMFY_DIR` +
  `COMFY_PYTHON` (launcher), `ART_VENV_PY` + `ART_PIPELINE_DIR` (plugin).
  Scripts fail loudly naming the missing var. Old `C:\` defaults are gone.
- `output/` staging dir (git-ignored): generate + curate here, copy good
  results into projects, never commit.
- `docs/MACHINE-SETUP.md`: install instructions only (checkpoints table
  with sizes/sources, nodes, env table, verify steps). No models in repo.
- `scripts/Install-ArtPipeline.ps1`: installs `image-gen` skill globally,
  checks env (never sets machine state).
- Canonical `skills/image-gen/SKILL.md` (setup, recipes, layered
  negatives, face-detailer mandate, turnaround, ledger rule).
- `reference/featured-workflows/`: 48 recovered ComfyUI workflows + README.
- `tools/extract-workflow.py`: dump embedded PNG workflows to JSON.
- Places map in README (repo vs machine-local vs scratch vs ephemeral).

## [Unreleased]

### 2026-12-12 - sprite prompts: the frozen negative is load-bearing

- **New doc `docs/SPRITE-PROMPTS.md`.** project-FATHER's heroine quality comes from a four-part contract, not from luck: frozen canon (identity) + pose/affect (the only variable) + tail (framing/finish) + frozen negative, with one seed locked per character.
- **SKILL 3 corrected.** The layered negative blocks were a subset of what actually shipped. The real block also bans `legs cut off, feet out of frame, gray background, speckles, noise, gradient background` - the clauses that guarantee a trimmable cutout and a clean key.
- **Measured:** `starlace/hero_04`, seed 550813, identical positive prompt. Hand-written subset -> blank mask-like face, sword fused through the torso, speckled off-white field. Frozen block -> resolved face, clean cel lineart, pure white field. One variable.
- **Rule:** props stay outside the silhouette. `point-down greatsword` fuses with the body at 8 steps; `rapier down at her side` does not. Centerline props belong on the card, not in the sprite.

### 2026-12-12 — backdrop plates are their own asset class

- **New doc `docs/BACKDROP-PLATES.md`.** Painted backgrounds that sit behind UI fail differently from splash art: an 8-step turbo graph has a fixed detail budget, and four named structures in one 1024² frame gets you a quarter of the detail on each, i.e. smears at every junction. Evidence pair committed in the log: `gacha_01` (altar + ring + arch + starflowers + rays → rejected at 100%) vs `gacha_03` (two arches + one light shaft + moss → accepted).
- **Rules:** one structure, one light, one third; reserve the centre for the interface explicitly; ban `rich detail`/`ornate`/`intricate` in backdrop prompts; keep the brightest pixel away from the copy; pass the 40–60% scrim test; check 100% crops on the text zone, never at fit.
- README app-recipes section points at it. Prompt shape and the minimum negative set are in the doc.

### 2026-12-11 — 720×1280 banned (measured), portrait work comes from crops

- **720×1280 is BANNED on gfx1032.** A real Z-Image job sat past 300 s with GPU at 3%, then failed at `VAEDecode` with `CUDA error: unspecified launch failure` / `hipErrorLaunchFailure`. Same class as the 1536×864 stall. The official resolution table lists it; the machine verdict does not — a table entry is not a verdict.
- **Rule added:** portrait deliverables are rendered at 1024² and cropped in post. Never rotate a proven landscape bucket.
- SKILL 1.1 verdicts + 1 recipe table updated.

### 2026-12-11 — wedged worker after decode crash: signature + recovery documented

- A crashed `VAEDecode` can leave the server **alive and lying**: port open, `/queue` accepts submissions, `running` stays 0, GPU ~2%, `interrupt` and `queue clear` return 200 and change nothing. Diagnosed live on 720x1280.
- `docs/COMFYUI-OPS.md` 3 gained the wedged-worker signature; new **7 Decode-crash recovery** documents the interrupt -> re-probe -> PID stop -> prove-down -> relaunch -> resubmit-same-spec ladder, the batch preflight, and the one-variable-per-retry rule.
- SKILL 7 carries the short form so agents stop treating a live port as a live worker.

### 2026-12-11 — cutout.py: one general background-removal command

- Added `cutout.py`. Rationale, measured on two Z-Image sprites: no single
  matte covers every case. `rmbg --dc` kept a large halo around a lantern
  bloom; `key_white.py` left white islands inside a golem's ring halo and
  between its legs; `rmbg --am` fixed the enclosed regions but clipped thin
  interior detail on the hero.
- The tool builds both candidates (plain + alpha-matted), erodes
  neutral-white fringe, unblends the surviving edge band, scores both on
  `boundary_white + 2 * stray_white`, and keeps the better one; matting must
  win by 15% because it clips interior detail on a near-tie. `--trim` crops
  to the alpha bbox. `--force-am` / `--no-am` exist for a named deviation.
- Nothing is tuned per image, which was the ask: the previous approach
  (`key_white` here, `rmbg --am` there) required knowing each sprite's
  failure mode before running anything.
- SKILL §7 now leads with `cutout.py` and keeps the legacy tools as named
  fallbacks.



- Measured both tools on Z-Image sprites rendered on flat white:
  `key_white.py` produced a clean halo-free hero (76.508% transparent,
  `near_white_pct` 1.794) where `rmbg.py --dc` kept a large soft halo around
  the silhouette. `--dc` fixes edge colour, not mask shape.
- `key_white.py` fails differently: it cannot flood **enclosed** white
  (between legs, inside a ring halo, under an arm). The golem test measured
  `near_white_pct` 5.588 with visible white islands; `rmbg.py --am` resolved
  the same sprite to 0.063 with correct interior transparency.
- SKILL §7 now carries the five-step ladder (key_white → why rmbg --dc is
  not a substitute → enclosed-white failure → verify on magenta via
  `verify.py` → trim to alpha bbox) plus the one-line rule of thumb.
- Reinforces the existing rule: transparency renders as the viewer's own
  background, so cutouts are judged by the magenta composite and the JSON
  census, never by a preview.



- A crashed `VAEDecode` can leave the server **alive and lying**: port open,
  `/queue` accepts submissions, `running` stays 0, GPU ~2%, `interrupt` and
  `queue clear` both return 200 and change nothing. Diagnosed live on
  720×1280.
- `docs/COMFYUI-OPS.md` §3 gained the wedged-worker signature; new **§7
  Decode-crash recovery** documents the interrupt → re-probe → PID stop →
  prove-down → relaunch → resubmit-same-spec ladder, plus the batch
  preflight ("previous run ended `saved`, not `FAILED`") and the
  one-variable-per-retry rule.
- SKILL §7 carries the short form so agents stop treating a live port as a
  live worker.



- **`720×1280` is BANNED on gfx1032.** The 9:16 portrait twin of the proven
  1280×720 bucket is not symmetric on this card: a real Z-Image job sat past
  300 s with GPU at 3%, then failed at `VAEDecode` with
  `CUDA error: unspecified launch failure` / `hipErrorLaunchFailure`. Same
  class as the 1536×864 stall. The official resolution table lists it; the
  machine verdict does not, and a table entry is not a verdict.
- **Rule added:** portrait deliverables are rendered at 1024² or 1280×720
  and cropped/outpainted in post. Never produce a portrait target by
  rotating a proven landscape bucket.
- SKILL §1.1 verdicts + §1 recipe table updated; the "everything final" row
  now names the only two probed sizes.

### 2026-12-11 — Z-Image is the model for everything (ruling + doc correction)

- **Audit finding:** 68 of 68 shipped asset workflows in
  `project-FATHER/characters/heroine_2d` (`*.workflow.json`, every character
  pose, scene, and corridor plate) load `z_image_turbo_int8_convrot` through
  `UNETLoader` — zero used `CheckpointLoaderSimple` (animagine/SDXL). The
  practice was already "Z-Image for everything"; the documentation said
  otherwise and was wrong.
- **Ruling (binding):** `gen_z.py` / `z_image_turbo_int8_convrot` is the
  primary and default for **all** final work — characters, sprites,
  character sheets, scenes, backgrounds, cards, props, and drafts.
  `animagine-xl-4.0-opt` via `gen.py` is **backup only**, permitted for a
  subject Z-Image provably fails, with the failed attempts in the ledger.
  `sd_xl_base_1.0` stays for logos/marks.
- **Docs corrected:** README checkpoints + script table + a binding model
  rule in the app-recipes section; SKILL §0 checkpoint block, §1 recipe
  table (animagine demoted to a "backup only" row with an explicit
  pipeline-violation note), §2 gained the Z-Image tag-grammar note,
  frontmatter description rewritten.
- **No script change:** `gen.py` already requires explicit
  `--ckpt/--steps`; nothing silently defaults to a checkpoint model.

- **`sd_xl_turbo_1.0_fp16` removed from the machine; banned in all guidance
  (2026-10-20).** Root cause of the banner-rebuild failure chain:
  `media_generate` hard-coded a 4-step Turbo recipe (draft quality on any
  checkpoint), so "finals" were silently drafts. Z-Image-Turbo int8
  (`gen_z.py`, proven 8-step graph) becomes the DEFAULT for scene/photoreal
  finals AND quick drafts. Changes: live plugin + vendored copy submit via
  `gen_z.py` (ckpt knob removed); `gen.py` requires explicit `--ckpt/--steps`
  (no silent defaults); `smoke.py` probes via a Z-Image render; SKILL recipe
  table re-pointed; MACHINE-SETUP table marks turbo REMOVED.
- **Launcher convention hardened (2026-10-20): ComfyUI must never inherit
  console pipes.** A server launched in the background whose parent
  shell/session exited kept a dead stderr handle: every KSampler job failed
  at the first tqdm progress write (`OSError [Errno 22]`), and pollers saw
  only silence. `start-comfyui.ps1` now starts the server DETACHED via
  `Start-Process` with output redirected to
  `COMFY_DIR\user\logs\comfyui_<stamp>.{out,err}.log`, and forces
  `PYTHONUTF8=1` + `PYTHONIOENCODING=utf-8` (fixes 'charmap' codec failures
  in ComfyUI-Manager prestartup on non-UTF consoles) alongside the existing
  `TQDM_DISABLE=1`. Machine copy (`C:\AI\start-comfyui.ps1`) mirrors this.
- `verify.py`: cutout verification (magenta composite + JSON pixel audit:
  `w,h,has_alpha,transparent_pct,magenta_visible_pct,near_white_pct`),
  ported from the last FATHER-side image tool with own logic
  (`tools/comfy/verify.py`, retired in the single-pipeline
  consolidation). `magenta.py` kept as-is (quick-look composite).

## [2.0.1] - 2026-10-16

- Governance (binding): ALL image work in every project runs through
  this repo; amendments land here, no parallel pipelines. WORKFLOWS.md
  trimmed to image-only (cross-domain entries removed — those live with
  their own repos).

(nothing pending)

## [1.1.0]

- Opt checkpoint guidance: `animagine-xl-4.0-opt` is the default for
  all character/scene work (card-documented stability/anatomy; clean
  faces three runs straight, Aniplace 2026-10-13). Base 4.0 stays only
  for single VN sprites (noveldream 2026-10-11 A/B stands) and
  `sd_xl_base_1.0` stays the mark tool.
  > **SUPERSEDED 2026-12-11** — this entry was wrong about practice and is
  > now wrong about policy. Z-Image (`gen_z.py`) is the model for
  > everything; animagine is backup only. See [Unreleased] above.
- VTracer recipe for illustrated art: watershed + cutout + curated
  palette, chroma-key transparency handling, `--simplify 1.5`, and
  render-based (not path-count) verification.

## [1.0.0] - 2026-10-11

### Added

- Initial extraction from noveldream `tools/art/` at noveldream@`4ecb3b2`
  (25 scripts: `gen`, `ipa`, `refine`, `patch`, `smoke`, `cupscale`,
  `esrgan`, `upscale`, `rmbg` default `birefnet-general`, `whiten`,
  `key_white`, `unwhite`, `dematte`, `rmsig2`, `finish_e5b/badge/v2/v3`,
  `crop_circle`, `pop_ears`, parameterized `rectify`, `atten`,
  `magenta`, `svgprobe`, parameterized `finish_upscale`) plus launcher,
  opencode-plugin, and `WORKFLOW.orig.md` provenance copies.
