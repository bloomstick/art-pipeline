# Backdrop plates

A **backdrop plate** is a painted background that sits *behind interface* — gacha reveals, result screens, roster/menu shells, loading screens. It is not a splash illustration and not a key visual. Judging one by the splash standard produces the exact failure this document exists to prevent.

## The failure, measured

Two plates from the same model, same resolution, same step count, 30 minutes apart.

**Bad** (`starlace/gacha_01.png`, seed 771204, 130 s). Prompt asked for: circular altar + astral ring + broken arch + starflowers + god rays + "painterly, rich detail".

At 100%: the ring is a smeared band, the altar is noise, foliage dissolves into confetti, and every structure junction is mush. It reads as "painterly" at thumbnail size and falls apart the moment a player holds a phone up to it.

**Good** (`starlace/gacha_03.png`, seed 640188, 180 s). Prompt asked for: two broken arches at the edges + one golden light shaft + moss + dust. Palette, mood, composition all stated as *large simple things*.

At 100%: flat gradients, readable stone courses, clean edges. Nothing to squint at.

Same model. The difference is entirely **how many structures got packed into one 1024² frame**.

## Why it happens

An 8-step turbo graph spends a fixed detail budget across the latent. Detail words (`rich detail`, `ornate`, `intricate`, `painterly`) do not create detail — they spread it thinner. Four focal structures in one frame means each gets a quarter, and a quarter of "detail" is a smear.

Interface work makes this worse than splash art, for three reasons:

1. UI covers most of the plate, so only fragments are ever seen — and fragments of a smear are still a smear.
2. Text sits on the plate, so any texture under it becomes a legibility problem.
3. A player stares at these screens hundreds of times. Splash art is looked at once.

## The rules

**1. One structure, one light, one third.**
Name a single architectural or landscape element and place it at an edge. Everything else is atmosphere. If the prompt has "and" twice about scenery, cut one.

**2. Reserve the centre explicitly.**
Say `empty centre`, `flat quiet area`, `reserved for interface`. If the plate is for a card reveal, the card is the subject; the plate's job is to be a stage.

**3. Ban detail words in backdrop prompts.**
`rich detail`, `ornate`, `intricate`, `highly detailed`, `busy`, `cluttered`, `machinery` — all of these cost you resolution exactly where the UI will sit. Ask instead for `simple large shapes`, `soft focus`, `low contrast`, `muted palette`, `flat areas of colour`.

**4. Keep the brightest pixel away from the text.**
A plate can be as bright as it likes behind a character or a card. Under a headline it destroys the contrast the type needs. State where the light goes: `dark upper corners`, `shaft through the centre`.

**5. Pass the scrim test before you approve.**
View the plate under the scrim it will ship with — typically a 40–60% dark overlay, or a left-to-right gradient over the copy column. If the composition dies under the scrim, it was too busy. The plate must survive losing half its contrast.

**6. Check at 100% on the text zone, not at fit.**
Crop the region that will carry copy, scale 2× with no smoothing, and look. If you cannot name what a blob is, it is an artifact. An approving eye at 25% zoom has approved nothing.

## Prompt shape

```
<medium>, <one structure> framing <edge>, <one light source and where it lands>,
<one or two atmosphere elements>, <palette in three words>,
simple large shapes, soft focus, low contrast, flat quiet areas reserved for interface, no figures
```

**Negative** (minimum set for backdrops):

```
people, characters, face, text, watermark, signature, intricate detail, ornate,
busy, clutter, machinery, dense foliage, texture noise, high contrast, oversharpened
```

Add domain-specific noise to the negative when it appears: `cold grey, blue cast` when the palette drifts, `dense foliage, sharp leaves` when vegetation turns to confetti.

## Verification checklist

- [ ] 100% crop of the text zone, 2× — no unnameable blobs
- [ ] scrim test at the shipped overlay strength
- [ ] brightest region identified; it is not under the copy
- [ ] three or fewer named structures in the prompt
- [ ] palette matches the world the plate belongs to, not the previous world in the queue

## Evidence log

| Plate | Structures | Result |
| --- | --- | --- |
| `gacha_01` | altar, ring, arch, starflowers, rays | rejected — smeared junctions at 100% |
| `gacha_02` | two arches, light column | clean but too cold/grey for the world |
| `gacha_03` | two arches, light shaft, moss | accepted — clean, on-palette, survives scrim |
