"""CPU smoke test: wait for ComfyUI, run one Z-Image-Turbo int8 render, save result.

Runs gen_z.py (proven 8-step finals graph, 1024x1024) — replaces the old
SDXL-Turbo 512px probe (sd_xl_turbo removed from the machine 2026-10-20)."""
import json, os, subprocess, sys, time, urllib.request

COMFY = os.environ.get('COMFY_URL', 'http://127.0.0.1:8188')
REPO = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get('ART_OUTPUT_DIR', os.path.join(REPO, 'output'))
os.makedirs(OUTDIR, exist_ok=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUTDIR, 'smoke.png')

for _ in range(60):
    try:
        urllib.request.urlopen(f'{COMFY}/system_stats', timeout=5)
        break
    except Exception:
        time.sleep(5)
else:
    sys.exit('server not up')

cmd = [sys.executable, os.path.join(REPO, 'gen_z.py'),
       '--prompt', 'a cute robot mascot head, flat vector badge style',
       '--out', OUT, '--seed', '42', '--prefix', 'smoke']
print('smoke via gen_z.py ...', flush=True)
try:
    subprocess.run(cmd, timeout=900, check=True)
    print(f'smoke OK -> {OUT}', flush=True)
except subprocess.TimeoutExpired:
    sys.exit('generation timed out')
except subprocess.CalledProcessError as e:
    sys.exit(f'gen_z failed: {e.returncode}')
