# ComfyUI ops runbook (hard-won, read before scripting runs)

Companion to `MACHINE-SETUP.md` (install) and the `image-gen` skill
(recipes). This file is pure operations: how to start, probe, queue, and
stop the server without losing time. Portable env contract holds here —
`COMFY_URL`, `COMFY_DIR`, `COMFY_PYTHON` only, never machine paths.

## 1. Health probe (the bug that ate 7 minutes)

- NEVER probe the root page (`GET /`) with `Invoke-WebRequest` from a
  non-interactive/background shell. It ALWAYS fails there with
  `Windows PowerShell is in NonInteractive mode. Read and Prompt
  functionality is not available` — even when the server is up. A
  wait-loop on `/` therefore waits forever and concludes "server never
  came up" on a healthy server. (Witnessed 2026-10-16.)
- ALWAYS probe the API with `Invoke-RestMethod` instead:

```powershell
# ready when this answers; use it as the wait-loop condition
$q = Invoke-RestMethod -Uri "$env:COMFY_URL/queue" -TimeoutSec 8
"running=$($q.queue_running.Count) pending=$($q.queue_pending.Count)"
```

- `/system_stats` is an equivalent alternative. `/` in a browser is
  fine — the ban is only on `Invoke-WebRequest /` from automation.

## 2. Wait-loop budget

- Cold boot to ready takes MINUTES (model load + node init + registry
  fetch), not seconds. Budget at least 15 min (e.g. 60 × 15 s), polling
  `/queue`, and `echo` every attempt so a stuck waiter is visible in its
  log — an empty log means "still waiting", which must be
  distinguishable from "dead".
- Python submitters (`urllib` to `/prompt`) have no such problem — only
  the PowerShell probe was broken. Prefer: start server, poll `/queue`
  from the SAME Python script, submit when ready. One process, no
  two-shell race.

## 3. One queue, two clients

- Browser UI jobs and API-script jobs share ONE server queue. A browser
  prompt (random `client_id`) and a script prompt (your `client_id`,
  e.g. `rework35`) serialize — the second waits while the first runs
  (~110 s for a 1024² 8-step Z-Turbo gen on RX 6600 XT).
- "Why is my job waiting?" diagnosis order (all read-only, 30 s):
  1. `GET /queue` — `running`/`pending` empty means NOTHING is queued;
     the wait is on YOUR side (waiter/loop), not the server's.
  2. `GET /history` — your `client_id`/`prompt_id` absent means your job
     was never submitted. Present + `completed:false` means genuinely
     running — leave it alone.
  3. Waiter log — no `SERVER-UP` (or equivalent) line means the waiter
     never fired. Check for the §1 probe bug first.
  4. Process list — no submitter `python.exe` besides the server means
     nothing is even trying.
- **The wedged-worker signature (measured 2026-12-11): `pending` grows but
  `running` stays 0, GPU sits at ~2%, and nothing ever completes.** The
  HTTP surface answers, `/queue` accepts submissions, the port is open —
  and no job will ever run. This is what a process looks like AFTER a
  `VAEDecode` crash: the CUDA context is dead, the Python worker loop is
  not. `POST /interrupt` returns 200 and `POST /queue {"clear":true}`
  empties the list, and both are lies — the worker does not come back.
  Only a process restart clears it (§7). Never read "the server responds"
  as "the worker is alive": health for this machine means *a job
  completes*, not that `/queue` answers.

## 4. Single-job discipline (8 GB VRAM)

- Submit ONE gen at a time; the next only after the previous lands.
  Parallel prompts on gfx1032 thrash and slow everything.
- Keep ONE warm server for a whole batch (cold-start once per session,
  fresh process per the BSOD rule). The first gen of a boot pays model
  init (~30 s `Model Initialization`) plus slower early steps; later
  gens on the warm server run at full speed (~110 s per 1024² Z-Turbo
  8-step).

## 5. Stop + prove down
- After the batch: kill the server process, then PROVE the port is
  closed (`/queue` must refuse). A live process + dead port = hung
  teardown — clear it before the next session. Never leave a server
  running idle (BSOD precaution).

## 6. Every output embeds its UI workflow (mandatory since 2026-10-16)

- `SaveImage` embeds a `workflow` chunk ONLY if the `/prompt` request
  includes `extra_data.extra_pnginfo.workflow`. Raw `{prompt,
  client_id}` submissions produce PNGs with a `prompt` chunk alone —
  and "open as workflow" silently does nothing on those (diagnosed
  2026-10-16: script-made `shot3_action_v2_00001_.png -> ['prompt']` vs
  browser-made `ComfyUI_00001_.png -> ['prompt', 'workflow']`).
- Hence: ALL scripted gens go through `gen_z.py` (repo root), which
  patches `reference/z-image-turbo-int8/workflow.json` and ALWAYS sends
  it as `extra_data.extra_pnginfo.workflow`, plus writes a
  `<name>.workflow.json` sidecar next to the staged PNG. Raw API-only
  submissions are banned.
- Backfill tool for pre-rule images: `tools/embed_workflow.py --png ..
  --prompt .. --seed .. --prefix ..` (lossless: pixels verified
  identical, existing chunks preserved). Backfill the SERVER-side
  original in the ComfyUI output dir too — the Assets panel reads those
  files, so staged copies alone don't fix "open as workflow" from the UI.
- Unrelated look-alike: if the button fails even on workflow-carrying
  images, suspect the popup blocker (allow popups for the `COMFY_URL`
  origin) or a stale frontend (hard-refresh).

## 7. Decode-crash recovery (measured 2026-12-11)

A failed `VAEDecode` does not always take the process down. Two outcomes
have both been observed, so handle either:

- **Hard down** (the 1536x864 case): the port stops answering.
- **Wedge** (the 720x1280 case): the process survives, the port answers,
  the worker is dead — see the wedged-worker signature in §3.

Recovery, in order, do not shortcut:

1. `POST /interrupt`, then `POST /queue` with `{"clear":true}`. This is
   cleanup, not recovery: it prevents ghost work from starting later.
2. Re-probe. If `running` stays 0 with a pending item, or a resubmitted job
   produces no progress and GPU stays ~2%, the worker is wedged.
3. Stop the process by PID: locate it with
   `Get-CimInstance Win32_Process -Filter "Name = 'python.exe'"` filtered on
   the ComfyUI `main.py` command line, then `Stop-Process -Id <pid> -Force`.
   Never kill by image name.
4. **Prove it down**: `/queue` must refuse. A live process with a dead port
   is hung teardown, not a clean stop.
5. Relaunch with `start-comfyui.ps1` (detached, UTF-8, logs under
   `COMFY_DIR\user\logs\`). Cold boot takes minutes; poll `/queue` with
   `Invoke-RestMethod` (§1), never `/`.
6. Resubmit the SAME job spec. If it fails again at the same node, the
   problem is the size or the graph, not the process — go back to §1.1
   verdicts and pick a proven bucket.

**Batch preflight.** Before starting a batch, confirm the worker is alive by
checking that the previous run ended `saved ...` (not `FAILED`). A batch
started on a wedged worker costs its whole timeout and returns nothing:
`gen_z.py` now fails fast and names the node (`generation FAILED at node 65:
CUDA error: unspecified launch failure`), which is the signal to run this
section rather than resubmit.

**Never** respond to a decode crash by changing several things at once
(size, prompt, seed). One variable per retry, or the next result teaches
nothing.