# Vividly Breathtaking

A fork of [Vivid Horizon Raytracing](https://github.com/Evan-lhm/vivid-horizon-raytracing) by Evan-lhm, a ray-traced
shader pack for [Horizon](https://github.com/horizon-rust/horizon) (shader API 0.2, WGSL). All of the pack's ray
tracing, water, sky, clouds and filtering is Evan-lhm's work. This fork changes the lighting balance and makes some
of the pack's constants into options. Upstream's credits are in `CREDITS.md`.

**This fork is vibe-coded.** An AI agent (Claude Code) wrote the changes, the capture tools and this README. I
chose the look by comparing the screenshots below.

The pack folder keeps upstream's name, id and version (`vivid_horizon_raytracing`, 0.9.1). Installed, it takes the
place of stock Vivid Horizon Raytracing.

## What changed

- **Sun and sky balance:** the sun is twice as strong and the sky half as strong. Light now comes mostly from the
  sun, so colour bounces off lit surfaces: a red wall puts about six times more red on the white wall beside it.
  The blue cast in shade drops to about a third.
- **Ambient floor:** the least open-sky light a traced surface keeps drops from 0.55 to 0.2, so the traced light
  decides how dark shade is.
- **No light through leaves:** upstream lets sunlight through leaves onto their shaded side, at about half
  strength and without a shadow check. Leaves in shade glowed green; this fork turns it off.
- **Entity shadows:** mobs, armour stands and the player cast soft shadows. Upstream's shadow rays saw only terrain.
- **Steadier foliage:** grass, ferns and leaves no longer flicker while the player moves (see `PROBLEMS.md`).

Only the entity shadows cost frame time; the other changes replace constants with options and add no passes. The
entity shadows trace only where the shadow map shows something toward the sun. The player's own shadow is read
from the map only where the ray to the sun crosses the player. Time of the "Ray-traced light" pass, in ms (median
of three 30 s windows, 1920×1080, RTX 4060 Laptop GPU):

| Scene | Without entity shadows | With entity shadows |
| --- | --- | --- |
| Forest, noon | 1.06 | 1.37 |
| Cave with a torch and a window | 1.19 | 1.53 |
| Red wall beside a white wall | 1.03 | 1.43 |
| Lake with a pillar | 0.65 | 0.78 |
| First person, looking down at the player's own shadow on grass, low sun | 1.17 | 2.25 |

The last scene is the worst case: its 95th-percentile frame time goes from 9.8 to 11.2 ms.

## Comparison

Left: Vivid Horizon Raytracing 0.9.1. Right: this fork. Same world, same frame, 1920×1080, ray tracing on.

| Vivid Horizon Raytracing 0.9.1 | Vividly Breathtaking |
| --- | --- |
| ![Forest, low sun, upstream](screenshots/comparison/forest-low-vivid.jpg) | ![Forest, low sun, this fork](screenshots/comparison/forest-low-fork.jpg) |
| ![Forest, noon, upstream](screenshots/comparison/forest-noon-vivid.jpg) | ![Forest, noon, this fork](screenshots/comparison/forest-noon-fork.jpg) |
| ![Red wall beside a white wall, upstream](screenshots/comparison/bounce-red-vivid.jpg) | ![Red wall beside a white wall, this fork](screenshots/comparison/bounce-red-fork.jpg) |
| ![Gray wall beside a white wall, upstream](screenshots/comparison/bounce-gray-vivid.jpg) | ![Gray wall beside a white wall, this fork](screenshots/comparison/bounce-gray-fork.jpg) |
| ![Cave with a torch and a window, upstream](screenshots/comparison/cave-open-vivid.jpg) | ![Cave with a torch and a window, this fork](screenshots/comparison/cave-open-fork.jpg) |
| ![Lake with a pillar, upstream](screenshots/comparison/lake-vivid.jpg) | ![Lake with a pillar, this fork](screenshots/comparison/lake-fork.jpg) |

Measured on the full-size frames:

| | Upstream | This fork |
| --- | --- | --- |
| Red on the white wall, red wall minus gray wall | +1.1 | +6.9 |
| Blue cast on the white wall (blue minus red) | 40.7 | 14.3 |

## Options

The shader menu shows these. The defaults are this fork's look; the third column gives upstream's values.

| Option | Default | Upstream | Effect |
| --- | --- | --- | --- |
| `sun_scale`, `sky_scale` | 2, 0.5 | 1, 1 | Multiply the sun and the sky in the lighting and indirect-light passes. |
| `ambient_floor` | 0.2 | 0.55 | Least share of the open-sky light that a traced surface keeps. |
| `leaf_transmission` | 0 | 1 | Sunlight through leaves on their shaded side. |
| `sky_tint_share` | 0.5 | 0.5 | Share of the sky's blue in the ambient light. |
| `saturation`, `vibrance` | 1.2, 0.22 | 1.2, 0.22 | Colour grade. |
| `vignette`, `glare` | 0.6, 0.06 | 0.6, 0.06 | Corner darkening and halo share. |
| `debug_view` | off | | Shows the indirect light, the ambient light, the albedo or the sun's shadow instead of the picture. |

## Install

Download the `.hshader` file from the newest [release](https://github.com/NoahCagle/vividly-breathtaking/releases),
or take the `vivid_horizon_raytracing` folder, and put it in the game's `shaderpacks` folder. Then pick **Vivid
Horizon Raytracing** in the shader menu. The pack needs ray tracing turned on (opt-in), a float HDR frame, and a
GPU with hardware ray queries.

Every push to `main` checks the pack and publishes it as a new release (`.github/workflows/release.yml`).

## Check and pack

```sh
horizon-shader check vivid_horizon_raytracing
horizon-shader pack vivid_horizon_raytracing --out vivid_horizon_raytracing.hshader
```

## Capture tools

`tools/` makes the comparison above. It needs a built Horizon checkout (`cargo build --profile fast -p horizon-game`)
and the game resources. By default it looks for `../horizon` and `../rtx-runs`; set `HORIZON_CHECKOUT`, `RTX_RUNS`,
`HORIZON_RESOURCES` or `STOCK_PACK` to change that (`tools/paths.sh`). Each game it starts gets new scratch folders,
so it does not touch your saves or settings.

1. Build the fixture world (seed 2026, with the test scenes): `tools/make_fixture.sh`
2. Capture all shots with option values: `tools/variant.sh NAME all sun_scale=1 sky_scale=1`
3. Compare runs side by side: `python3 tools/sheet.py compare.png NAME1 NAME2`

`tools/baseline.sh PREFIX` captures stills and timings with no pack, with stock Vivid and tracing off, and with stock
Vivid and tracing on (stock Vivid is `$STOCK_PACK`). `tools/perf_summary.py` summarises the timings.
`tools/repro_device_lost.py` repeats the teleports that trigger the GPU fault below.

## Known issues

Problems found in this fork, and their state, are in [PROBLEMS.md](PROBLEMS.md).

- Upstream's: some flicker in caves and on block edges; caustics stop on sharp block edges; the cubic clouds use
  rather small cubes; particles and lamps do not get the pack's full lighting yet.
- Shade is darker than upstream's; exposure is not tuned for the new balance yet.
- On an NVIDIA laptop GPU, long teleports followed by screenshot sequences can lose the GPU device (Xid 13). Stock
  Vivid does the same; the cause is not found yet.

## Licence

MIT, as upstream: see `LICENSE`. The changes in this fork are under the same licence.
