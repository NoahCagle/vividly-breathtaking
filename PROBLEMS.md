# Known problems

Problems found while playing, what is known about each, and its state. The README's "Known issues" lists upstream's.

## 1. The player casts no shadow

**State:** fixed and play-tested.

**Seen:** no shadow from the player in first or third person, but a shadow under water.

**Cause:** upstream traces the sun's shadow with rays against terrain only (`RAY_SOLID | RAY_TRANSLUCENT` in
`shadow.wgsl`). Entities are in a separate ray layer, `RAY_ENTITY`, that the pack never used. Under water the
pack lights from the shadow map instead, which has entities in it.

**Fix:** `entity_light` in `post.wgsl`, applied after the shadow pass's history so moving shadows don't smear:

- Four rays side by side against `RAY_ENTITY` for every lit pixel: mobs, armour stands, and the player in third
  person, with a soft edge 0.2 blocks wide.
- `RAY_ENTITY` leaves out the camera's own body in first person. The shadow map has it, so the pass reads the map
  with 17 filtered samples over the same width. A sample counts only when its occluder lies in a body-sized column
  around the camera. A sample whose terrain ray stops before that occluder is left out of the average: grass is
  in the map too, and counting blades as the body speckled grass near the player.

**Left:** entity shadows don't fall on water, which the material stage draws. The cost of the extra rays and
samples is not measured yet.

## 2. Foliage flickers while the player moves

**State:** fixed and play-tested (test pack 3).

**Seen:** leaves, grass and bushes flicker as the player moves, in the sun-shadow debug view too. At rest the
shading fades to the right value over about 2 seconds. After the first fix, grass, tall grass and ferns still
flickered where a shadow fell on them; dandelions looked right.

**Cause:** the shadow pass aims two rays a hair to either side of the sun, in a new direction every frame, and
averages them over time. Through foliage's cut-outs one ray passes where its neighbour stops, so each frame gave a
new pattern. The average hid it at rest; moving drops the average on many foliage pixels.

**Fix**, in three parts:

1. Foliage's shadow rays aim straight at the sun (`shadow.wgsl`). With history off, the pixels that change from one
   frame to the next fell from 2 to 4 % of the frame to 0.1 %.
2. Foliage keeps no shadow history. Grass and ferns are lit with an up normal (the `plant` tag), so every blade and
   the ground under it count as one face: a moving camera handed each blade another blade's history, which took
   seconds to fade. Dandelions keep their own normal, which is why they looked right.
3. Foliage's rays step 0.03 blocks off the surface toward where they go (shadow, indirect light and entity rays).
   Lifted only along the up normal, a ray started on its own upright blade and hit it or not as the rounding fell:
   large blocks of false self-shadow on grass, which changed as the camera moved.

**Left:** ground under leaves still gets the side rays, so the edges of its dappled shadows can still sparkle a
little while moving. Grass and bushes in the sun are brighter than before, as their false self-shadow is gone.

## 3. Bright orange pixels near lava while moving

**State:** open.

**Seen:** at night, next to a lava pool, random bright orange pixels on the nearby blocks while the player moves.
They fade after about 2 seconds at rest.

**Likely cause, not confirmed:** the indirect-light pass (`gi.wgsl`) finds lava only when one of a pixel's few
random rays happens to hit it, so one frame's answer near lava is a few very bright pixels among dark ones. The
pass holds a bright sample to a multiple of the pixel's history (`FIREFLY`), but only once the pixel's history is
over 4 frames old. Moving resets that age, so a fresh pixel shows its raw sample until the history averages it
out, about 2 seconds.

**Next:** confirm with the indirect debug view at night by a lava pool. Then try: a cap that also holds young
pixels, to their neighbours' light (the a-trous filter's neighbourhood); or sampling the lava as a light (the
manifest's `[[lights]]`) instead of finding it by chance.

## 4. The seabed is cut off within the render distance

**State:** open.

**Seen:** from high up, the seabed shows only inside a square around the player. Past its straight edges the water
is opaque blue, though the terrain there is loaded and the land beyond still shows.

![Seabed cut off in a square around the player](screenshots/problems/water-cutoff.jpg)

**Likely cause, not confirmed:** with ray tracing on, the water traces a ray to find the seabed
(`material.wgsl`, `translucent`). The ray scene reaches only `frame.ray_distance` from the camera along x and z, a
square, so past it the ray misses and the water draws opaque. The pack already has a fallback for a game without
ray tracing, `water_no_rays`, which reads the floor from the world's picture behind the water.

**Next:** confirm the square matches `frame.ray_distance`. Then use the fallback past the scene's reach, fading
between the two near the edge so no line shows.
