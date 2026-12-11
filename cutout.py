"""General sprite cutout: one command, no per-image tuning.

Generated sprites fail background removal in three distinct ways:

  1. enclosed background (between legs, inside a ring halo) - a border
     flood-fill cannot reach it, a learned mask can;
  2. baked glow / bloom around a light source - a learned mask keeps it,
     a neutral-white test rejects it;
  3. white fringe left by the matte - needs an unblend against white.

No single matte wins all three. This tool builds both candidates (plain and
alpha-matted), scores them on the two artefacts that actually show up on
screen, and keeps the better one. Scoring:

  boundary_white  near-white pixels within a few px of the alpha edge
                  (the halo you see against a dark background)
  stray_white     opaque near-white pixels not connected to the main body
                  (white islands, leftover card, glow scraps)

  score = boundary_white + 2 * stray_white      (lower wins)

Matting must beat the plain mask by 15% to be chosen: it is slower and clips
small interior details, so a near-tie goes to the plain mask.

A white costume is safe by construction: it is large, contiguous with the
body, and interior, so it scores on neither term.

Usage:
  cutout.py --inn IN.png --out OUT.png [--model birefnet-general] [--trim]
            [--fringe 8] [--thr 205] [--chroma 26] [--passes 3] [--json]
            [--force-am | --no-am]

Prints one JSON line with both candidates' scores and the winner.
Exit 0 on success, 2 if the chosen matte is effectively empty.
"""
import argparse
import json
import sys
from io import BytesIO

import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove

p = argparse.ArgumentParser()
p.add_argument('--inn', required=True)
p.add_argument('--out', required=True)
p.add_argument('--model', default='birefnet-general')
p.add_argument('--fringe', type=int, default=8)
p.add_argument('--thr', type=int, default=205)
p.add_argument('--chroma', type=int, default=26)
p.add_argument('--passes', type=int, default=3)
p.add_argument('--trim', action='store_true')
p.add_argument('--json', action='store_true')
g = p.add_mutually_exclusive_group()
g.add_argument('--force-am', action='store_true', help='only run alpha matting')
g.add_argument('--no-am', action='store_true', help='only run the plain mask')
a = p.parse_args()


def near_white(rgb, thr, chroma):
    c = rgb.astype(np.int16)
    return (c.min(axis=2) >= thr) & ((c.max(axis=2) - c.min(axis=2)) <= chroma)


def finish(rgb, alpha, thr, chroma, fringe, passes):
    """Erode neutral-white fringe, then unblend the surviving edge band."""
    rgb = rgb.astype(np.float32)
    alpha = alpha.astype(np.float32)
    white = near_white(rgb.astype(np.uint8), thr, chroma)
    removed = 0
    for _ in range(passes):
        transparent = (alpha < 16).astype(np.uint8)
        rim = cv2.dilate(transparent, np.ones((fringe * 2 + 1, fringe * 2 + 1), np.uint8)) > 0
        kill = rim & (alpha >= 16) & white
        n = int(kill.sum())
        if n == 0:
            break
        alpha[kill] = 0.0
        removed += n

    a01 = np.clip(alpha / 255.0, 0.0, 1.0)
    band = (a01 > 0.02) & (a01 < 0.995)
    if band.any():
        ab = a01[band][:, None]
        c = rgb[band]
        rgb[band] = np.clip((c - (1.0 - ab) * 255.0) / np.maximum(ab, 1e-3), 0, 255)
    return rgb.astype(np.uint8), np.clip(alpha, 0, 255).astype(np.uint8), removed


def score(rgb, alpha, thr, chroma):
    opaque = alpha >= 8
    if not opaque.any():
        return float('inf'), 0, 0
    white = near_white(rgb, thr, chroma) & opaque

    op = opaque.astype(np.uint8)
    edge = (cv2.dilate(op, np.ones((5, 5), np.uint8)) > 0) & \
           ~(cv2.erode(op, np.ones((5, 5), np.uint8)) > 0)
    boundary = int((white & edge).sum())

    n, lab, stats, _ = cv2.connectedComponentsWithStats(op, 8)
    if n > 1:
        body = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        stray = int((white & (lab != body)).sum())
    else:
        stray = 0
    return boundary + 2 * stray, boundary, stray


with open(a.inn, 'rb') as f:
    raw = f.read()

session = new_session(a.model)
modes = [True, False]
if a.force_am:
    modes = [True]
elif a.no_am:
    modes = [False]

candidates = []
for use_am in modes:
    res = remove(raw, session=session, alpha_matting=use_am,
                 decontaminate=not use_am, post_process_mask=False)
    arr = np.array(Image.open(BytesIO(res)).convert('RGBA'))
    rgb, alpha, removed = finish(arr[:, :, :3], arr[:, :, 3],
                                 a.thr, a.chroma, a.fringe, a.passes)
    s, boundary, stray = score(rgb, alpha, a.thr, a.chroma)
    candidates.append({
        'alpha_matting': use_am,
        'score': s,
        'boundary_white_px': boundary,
        'stray_white_px': stray,
        'fringe_removed_px': removed,
        'rgb': rgb,
        'alpha': alpha,
    })

best = min(candidates, key=lambda c: c['score'])

# Tie-break toward the plain mask: matting is slower and tends to clip small
# interior details (a lantern pole crossing a skirt), so it must win clearly
# to be worth taking.
if len(candidates) == 2:
    plain = next(c for c in candidates if not c['alpha_matting'])
    matte = next(c for c in candidates if c['alpha_matting'])
    best = matte if matte['score'] < plain['score'] * 0.85 else plain
out = Image.fromarray(np.dstack([best['rgb'], best['alpha']]), 'RGBA')

if a.trim:
    bbox = out.getchannel('A').getbbox()
    if bbox:
        out = out.crop(bbox)
out.save(a.out)

flat = np.array(out)
transparent_pct = float((flat[:, :, 3] < 8).mean() * 100)
opaque = flat[:, :, 3] >= 8
nw = near_white(flat[:, :, :3], a.thr, a.chroma) & opaque
report = {
    'size': list(out.size),
    'transparent_pct': round(transparent_pct, 3),
    'near_white_pct_of_body': round(float(nw.sum() / max(opaque.sum(), 1) * 100), 3),
    'chosen_alpha_matting': bool(best['alpha_matting']),
    'candidates': [{k: v for k, v in c.items() if k not in ('rgb', 'alpha')}
                   for c in candidates],
    'model': a.model,
}
print(json.dumps(report))
if transparent_pct < 1.0:
    sys.exit(2)
