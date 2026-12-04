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

**Cost:** measured on December 3 with `capture.py perf`, plus a scene of the player's own shadow on grass in low
sun (`rtx-pack/tools/probes/self_shadow_perf.py` and `perf_short.py`). "Ray-traced light" pass, ms, median of
three 30 s windows; runs `P1`, `P2`, `P3` in `rtx-runs/`:

| Scene | `6c6c57f` (none) | `13c8d78` (first version) | Gated |
| --- | --- | --- | --- |
| forest-noon | 1.06 | 1.55 | 1.37 |
| cave-open | 1.19 | 1.48 | 1.53 |
| bounce-red | 1.03 | 2.21 | 1.43 |
| lake | 0.65 | 0.90 | 0.78 |
| own shadow on grass | 1.17 | 2.97 | 2.25 |

The first version did all its work on every lit pixel. Taking parts out (runs `Q2`, `Q3`) showed the 17 map
samples cost more than the four entity rays: 0.74 against 0.53 ms in bounce-red, 1.39 against 0.59 ms on grass. Two gates now skip that work:

- `map_may_occlude`: one look at the 2×2 map texels under the point. Entities are in the map, so where it shows
  nothing further toward the sun than the surface's own depth, the rays are skipped. A look at each ray's own
  start point cost as much as the rays (`Q5`). Only the outer half of a soft edge can be lost; the armour stand
  and third-person stills (`S1`, `S2`) show no difference.
- `may_cross_body`: the map samples for the camera's body run only where the ray to the sun crosses the body's
  column.

Two entity rays instead of four saved less than the gates (`Q7`). The worst case left is the player's own shadow
in view, where both gates pass: the 17 map samples, each with a terrain ray, still run there. Nine samples (the
outer ring only) cut that scene from 2.38 to 1.95 ms (runs `T2` and `T4` against `T3`), but the shadow's edge shows small steps in
a still. Not adopted; it needs a look in play.

**Left:** entity shadows don't fall on water, which the material stage draws.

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

**State:** reduced, not gone. Needs a play-test.

**Seen:** at night, next to a lava pool, random bright orange pixels on the nearby blocks while the player moves.
They fade after about 2 seconds at rest.

**Reproduced:** `rtx-pack/tools/probes/lava.py RUN cave` puts a 2×2 lava pool in the cave's east room at midnight
and looks at it from the west room through the opening, then takes stills at rest, one second into a turn and one
second into a sideways walk (`screenshot` during `turn --over` or `move`). The dots show only in the motion stills,
along the edge of the pillar beside the opening. A pool in the open (`lava.py RUN room`) shows none: there most
rays near the pool find the lava, so no single sample stands out.

**Cause:** the indirect-light pass (`gi.wgsl`) finds lava only when one of a pixel's few random rays hits it, so
one frame's answer there is a few very bright pixels. Two paths let such a frame through unchecked:

- The pass looked for the pixel's history at one reprojected texel. At a face's edge that texel often fell on the
  other face, the history was dropped and the raw sample shown. A debug pack that painted such pixels blue
  (`rtx-runs/packs/D1-gi-reasons`, run `L4`) lit every edge in blue while the view moved. The a-trous filter
  doesn't smooth across an edge, so the dots stayed.
- The cap (`FIREFLY`) held a bright sample only in pixels with over 4 frames of history, and none in a pixel
  without history. That first frame becomes the history the next frames average with, which is why a dot fades
  slowly.

**Fix:** the history search tries the reprojected texel's four neighbours too, as the shadow pass already does,
and every pixel's sample is capped, a pixel without history as if it had gathered nothing (at `FIREFLY_FLOOR`).
Orange outlier pixels (brighter than 1.4 times their 7×7 median, and orange), before (`L3`) and after (`L9`, `L10`):

| Still | Before | After |
| --- | --- | --- |
| At rest | 24 | 24, 26 |
| Turning | 37 | 5, 5 |
| Walking sideways | 47 | 26, 23 |

The nine standard stills at rest don't change (runs `V0`, `V1`).

**Left:** walking sideways still leaves dots along the edge it uncovers, where every pixel is new each frame.
Letting new pixels take their neighbours' light in the a-trous filter (`F6-atrous-young`, runs `L12`, `L13`) gave
29 and 14: too scattered to tell. Next options: that, checked on more runs; or sampling the lava as a light (the
manifest's `[[lights]]`) instead of finding it by chance.

## 4. The seabed is cut off within the render distance

**State:** fixed. Needs a play-test.

**Seen:** from high up, the seabed shows only inside a square around the player. Past its straight edges the water
is opaque blue, though the terrain there is loaded and the land beyond still shows.

![Seabed cut off in a square around the player](screenshots/problems/water-cutoff.jpg)

**Cause:** with ray tracing on, the water traces a ray to find the seabed (`material.wgsl`, `translucent`). The ray
scene reaches only `frame.ray_distance` from the camera along x and z, a square, so past it the ray misses and the
water draws opaque. Confirmed with a debug pack that paints water past `frame.ray_distance` magenta
(`rtx-runs/packs/D3-ray-square`, run `W2`): the magenta matches the opaque water exactly.

**Fix:** past the square the water uses the pack's fallback for a game without ray tracing, `water_no_rays`, which
reads the floor from the world's picture behind the water. Over the 14 blocks before the edge the two are mixed,
so no line shows. Stills from 170 blocks over the fixture world's sea (`rtx-pack/tools/probes/water.py`), before
(`W1`) and after (`W3`):

![The seabed cut off, then continuing past the ray scene](screenshots/problems/water-cutoff-fixed.jpg)

**Left:** past the square the water has no traced reflections of terrain (only the sky) and no caustics, as
without ray tracing. Shallows there take the fallback's lighter colour.

## 5. Freezes of about a second while moving, seen once

**State:** seen once, cause unknown; not known to be the pack's.

**Seen:** on December 4 with test pack 5 (the problem 3 fix), walking near lava with sound on: the game froze for
about a second roughly every 2 seconds. Later, the same pack with sound on ran without freezes. Something else
running on the computer at the time may have caused it.

**Checked:** with test pack 5, the two perf flights and 10 s of walking (`rtx-pack/tools/probes/spikes.py`, runs
`K1`, `K2` in `rtx-runs/`) have no frame over 21 ms, the same as test pack 4. Those runs have no sound
(`HORIZON_NO_AUDIO=1`). The game's log for the session shows no GPU or pipeline warnings. It shows a sound
decoder starting a stream about every 2 seconds while the player was at the lava, on the same rhythm as the
freezes.

**Next:** if it comes back, note what else was running, and try the same spot with the volume at 0 and with
test pack 4 to tell the sound, the pack and the computer apart.
