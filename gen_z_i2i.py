"""Seed-locked Z-Image-Turbo int8 IMG2IMG submitter (refine existing PNGs).

Usage: gen_z_i2i.py --in FILE --prompt TEXT --out FILE [--negative TEXT]
       [--seed N] [--denoise 0.45] [--prefix NAME]

Same frozen graph as gen_z.py (reference/z-image-turbo-int8/workflow.json),
but '68' EmptySD3LatentImage -> LoadImage + VAEEncode on --in, and KSampler
denoise is exposed (default 0.45: structure/identity held, prompt edits land).
Denoise ladder: 0.35 minor texture nudges / 0.45 hair+wardrobe / 0.55+ risks
identity drift. Source must be a native bucket (1024x1024).

The embedded UI workflow reloads as the txt2img base; the exact submitted
graph is also written to <out>.api.json for full provenance.
Portable: COMFY_URL + ART_PIPELINE_DIR (template path) only.
"""
import argparse, copy, json, os, shutil, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.environ.get('ART_PIPELINE_DIR', HERE),
                        'reference', 'z-image-turbo-int8', 'workflow.json')
COMFY = os.environ.get('COMFY_URL', 'http://127.0.0.1:8188')
COMFY_INPUT = os.environ.get('COMFY_INPUT', os.path.join(os.path.dirname(COMFY), 'input'))

NEG_DEFAULT = ("lowres, bad anatomy, bad hands, missing finger, extra digits, "
               "fewer digits, cropped, worst quality, deformed face, deformed eyes, "
               "asymmetrical eyes, crossed eyes, ugly face, watermark, text, "
               "duplicate limbs, ghost limbs, extra arms, fused fingers, "
               "studio lighting, professional retouch, airbrushed, flawless skin, "
               "glossy skin, magazine cover")

p = argparse.ArgumentParser()
p.add_argument('--in', dest='src', required=True)
p.add_argument('--prompt', required=True)
p.add_argument('--out', required=True)
p.add_argument('--negative', default=NEG_DEFAULT)
p.add_argument('--seed', type=int, required=True)
p.add_argument('--denoise', type=float, default=0.45)
p.add_argument('--prefix', default='genzi2i')
a = p.parse_args()

# LoadImage reads from the ComfyUI input dir - stage the source there
os.makedirs(COMFY_INPUT, exist_ok=True)
src_name = os.path.splitext(os.path.basename(a.src))[0] + '_' + \
    str(abs(hash(a.src)) % 100000) + os.path.splitext(a.src)[1]
shutil.copyfile(a.src, os.path.join(COMFY_INPUT, src_name))

with open(TEMPLATE, encoding='utf-8') as f:
    ui = json.load(f)

by_id = {n['id']: n for n in ui['nodes']}


def set_widgets(node_id, values):
    by_id[node_id]['widgets_values'] = values


set_widgets(67, [a.prompt])
set_widgets(71, [a.negative])
ks = list(by_id[70]['widgets_values'])
ks[0] = a.seed
set_widgets(70, ks)
set_widgets(9, [a.prefix])

api = {
 '66': {'class_type': 'UNETLoader', 'inputs': {
     'unet_name': by_id[66]['widgets_values'][0],
     'weight_dtype': by_id[66]['widgets_values'][1]}},
 '62': {'class_type': 'CLIPLoader', 'inputs': {
     'clip_name': by_id[62]['widgets_values'][0],
     'type': by_id[62]['widgets_values'][1],
     'device': by_id[62]['widgets_values'][2]}},
 '63': {'class_type': 'VAELoader', 'inputs': {
     'vae_name': by_id[63]['widgets_values'][0]}},
 '67': {'class_type': 'CLIPTextEncode', 'inputs': {'text': a.prompt, 'clip': ['62', 0]}},
 '71': {'class_type': 'CLIPTextEncode', 'inputs': {'text': a.negative, 'clip': ['62', 0]}},
 '11': {'class_type': 'LoadImage', 'inputs': {'image': src_name, 'upload': 'image'}},
 '12': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['11', 0], 'vae': ['63', 0]}},
 '69': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['66', 0], 'shift': 3.0}},
 '70': {'class_type': 'KSampler', 'inputs': {'model': ['69', 0], 'positive': ['67', 0],
      'negative': ['71', 0], 'latent_image': ['12', 0], 'seed': a.seed,
      'steps': 8, 'cfg': 1.0, 'sampler_name': 'res_multistep',
      'scheduler': 'simple', 'denoise': a.denoise}},
 '65': {'class_type': 'VAEDecode', 'inputs': {'samples': ['70', 0], 'vae': ['63', 0]}},
 '9': {'class_type': 'SaveImage', 'inputs': {'images': ['65', 0], 'filename_prefix': a.prefix}},
}
body = {'prompt': api, 'client_id': 'genzi2i',
        'extra_data': {'extra_pnginfo': {'workflow': ui}}}
req = urllib.request.Request(COMFY + '/prompt', data=json.dumps(body).encode(),
                             headers={'content-type': 'application/json'})
pid_ = json.load(urllib.request.urlopen(req, timeout=60))['prompt_id']
print('prompt_id', pid_, flush=True)
sidecar = os.path.splitext(a.out)[0] + '.workflow.json'
with open(sidecar, 'w', encoding='utf-8') as f:
    json.dump(ui, f)
apiside = os.path.splitext(a.out)[0] + '.api.json'
with open(apiside, 'w', encoding='utf-8') as f:
    json.dump(api, f, indent=1)
print('sidecar', sidecar, '/', apiside, flush=True)
t0 = time.time()
while time.time() - t0 < 1500:
    time.sleep(10)
    try:
        hist = json.load(urllib.request.urlopen(COMFY + '/history/' + pid_, timeout=30))
    except Exception as e:
        print('hist-wait', ascii(e), flush=True)
        continue
    e = hist.get(pid_)
    if e and e.get('status', {}).get('completed'):
        imgs = e['outputs']['9']['images']
        q = COMFY + '/view?filename=' + imgs[0]['filename'] + '&subfolder=' + \
            imgs[0].get('subfolder', '') + '&type=' + imgs[0].get('type', 'output')
        urllib.request.urlretrieve(q, a.out)
        print(f'saved {a.out} in {round(time.time() - t0)}s '
              f'(denoise {a.denoise}, seed {a.seed}, workflow embedded)', flush=True)
        sys.exit(0)
    if e and e.get('status', {}).get('status_str') == 'error':
        msgs = e.get('status', {}).get('messages', [])
        err = next((m[1].get('exception_message', '') for m in msgs
                    if m[0] == 'execution_error'), 'unknown error')
        node = next((m[1].get('node_id', '?') for m in msgs if m[0] == 'execution_error'), '?')
        sys.exit(f'generation FAILED at node {node}: {err} '
                 f'(fail-fast: previous behaviour burned the full timeout silently)')
sys.exit('generation timed out')
