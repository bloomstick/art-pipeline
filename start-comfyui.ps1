# ComfyUI launcher (portable: all machine paths via env, fail loudly).
#
# Required env (see docs/MACHINE-SETUP.md):
#   COMFY_DIR     ComfyUI install dir (contains main.py)
#   COMFY_PYTHON  Python that runs it ( ROCm/fork venv python)
# Optional env:
#   COMFY_URL     default http://127.0.0.1:8188 (port parsed from it)
#
# stdio guard (proven 2026-10-20): a server that inherits console pipes dies
# the moment its parent shell/session exits — stderr handle becomes invalid
# and EVERY sampling job fails at the first tqdm progress write
# (OSError [Errno 22], GPU idles, pollers time out). Therefore the server is
# started DETACHED via Start-Process with output redirected to files under
# COMFY_DIR\user\logs\ — it outlives any parent and the log is discoverable.
#
# encoding guard (proven 2026-10-20): non-UTF console codepages mangle
# ComfyUI-Manager's prestartup ('charmap' codec errors) — force UTF-8.
#
# TQDM_DISABLE=1 stays as belt-and-suspenders for tqdm versions that honor it.
param(
  [string]$ComfyDir = $env:COMFY_DIR,
  [string]$ComfyPython = $env:COMFY_PYTHON
)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($ComfyDir)) { throw 'COMFY_DIR is not set (ComfyUI install dir; see docs/MACHINE-SETUP.md)' }
if ([string]::IsNullOrWhiteSpace($ComfyPython)) { throw 'COMFY_PYTHON is not set (fork venv python; see docs/MACHINE-SETUP.md)' }
$Port = 8188
if ($env:COMFY_URL -match ':(\d+)(/|$)') { $Port = [int]$Matches[1] }

$env:TQDM_DISABLE = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
# unbuffered: file-redirected stdout is block-buffered by default, which
# makes the log file lag behind reality (readiness greps read stale text)
$env:PYTHONUNBUFFERED = '1'

$LogDir = Join-Path $ComfyDir 'user\logs'
New-Item -ItemType Directory -Force $LogDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$OutLog = Join-Path $LogDir "comfyui_$Stamp.out.log"
$ErrLog = Join-Path $LogDir "comfyui_$Stamp.err.log"

$MainPy = Join-Path $ComfyDir 'main.py'
$ArgList = "`"$MainPy`" --listen 127.0.0.1 --port $Port --lowvram --disable-pinned-memory --preview-method auto --disable-auto-launch"
Start-Process -FilePath $ComfyPython -ArgumentList $ArgList `
  -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog -WindowStyle Hidden
Write-Output "server launched detached on port $Port"
Write-Output "logs: $OutLog / $ErrLog"
