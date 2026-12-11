# Sprite prompts

The four-part contract that produced the good heroine sprites in `project-FATHER`, and the failure it prevents. This is not a style opinion — it is a frozen string set with a measured before/after.

## The contract

Every character sprite prompt is assembled from four parts, in this order:

1. **FROZEN CANON** — identity. Hair, eyes, skin, garment, silhouette features. Copied verbatim into every prompt for that character.
2. **POSE / AFFECT** — the only part that changes between shots. Stance, expression, prop.
3. **TAIL** — framing and finish. Copied verbatim.
4. **FROZEN NEGATIVE** — copied verbatim. Not paraphrased, not shortened.

Plus **seed-lock**: one seed per character, reused on every sprite of that character. A single re-roll may move the seed; a new shot may not.

## The frozen negative

```
lowres, bad anatomy, bad hands, missing finger, extra digits, fewer digits,
cropped, worst quality, deformed face, deformed eyes, asymmetrical eyes,
crossed eyes, ugly face, watermark, text, duplicate limbs, ghost limbs,
extra arms, fused fingers, photorealistic, 3d render, monochrome,
legs cut off, feet out of frame, gray background, speckles, noise,
gradient background
```

Treat it as a constant. If you need to add something, append; never drop a clause because it looks redundant.

## The tail

```
full body head to feet, feet planted on the ground, facing viewer,
centered with generous margins on all sides, plain solid white background,
Genshin splash quality, clean cel shading
```

## What each clause buys you

| Clause | Failure it removes |
| --- | --- |
| `ghost limbs, extra arms, duplicate limbs` | the anti-ghost block — limbs that fuse or double at low step counts |
| `fused fingers, missing finger, extra digits, fewer digits` | hands merging into props or each other |
| `crossed eyes, asymmetrical eyes, deformed eyes` | the blank or misaligned face that reads as "no face" at card scale |
| `legs cut off, feet out of frame` | sprites trimmed at the shin — useless for a full-body cutout |
| `gray background, speckles, noise, gradient background` | keying noise: a white-bg sprite that is not actually white produces fringe and speckle in the cutout |
| `photorealistic, 3d render, monochrome` | style drift toward render or grey |
| `full body head to feet`, `feet planted on the ground` | floating, knee-cropped or cropped-at-the-ankle framing |
| `centered with generous margins` | content touching the frame edge, which breaks trimming |
| `plain solid white background` | busy backgrounds that survive the key as junk |

## Evidence

`starlace/hero_04` (duelist). Same model, same 1024², same 8 steps, **same seed 550813**, same positive prompt body. Only the negative changed from a hand-written subset to the frozen block above:

- with the subset: pale faceless mask, sword fused through the torso, speckled off-white ground, fuzzy lineart — rejected twice.
- with the frozen block: resolved face, clean cel lineart, sword clear of the silhouette, pure white field.

Two lessons, in order of impact:

1. **A missing negative clause is a visible artifact.** The subset was not "mostly the same" — it produced a different class of image. `gray background, speckles, noise` alone accounts for the speckled field; `crossed eyes, deformed eyes` accounts for the face.
2. **Props outside the silhouette.** A weapon held across the body's centerline fuses with it at 8 steps. `point-down greatsword` failed; `rapier down at her side` worked. Generate the character clean and add centerline props as a separate card ornament if the design needs them.

## Checklist before submitting a sprite job

- [ ] canon block identical to the character's previous shots
- [ ] seed = the character's locked seed
- [ ] frozen negative pasted verbatim, nothing removed
- [ ] tail present verbatim
- [ ] no prop crossing the body's centerline
- [ ] output at 1024², cropped in post (720×1280 is banned — see SKILL §1.1)
