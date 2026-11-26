# GIF to Shader

Measure a short effect GIF, draw a single-pass GLSL reconstruction, and compare a render at the GIF's own frame timings. [SKILL.md](SKILL.md) walks a coding agent through the process. The shader is handwritten with the measurements as a reference.

## Try Comet Dial

The original example is a gold spark with a cyan wake moving around a static dial. The reference is a [12-frame, 1.1-second GIF](examples/comet-dial/source.gif) drawn with Pillow. The [fragment shader](examples/comet-dial/shader.glsl) draws the dial and spark from coordinates and time.

![Three samples from Comet Dial, with the reference on top and the WebGL2 shader render below](examples/comet-dial/comparison.png)

Set up a Python 3.10 or newer environment from the repo root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Extract the GIF, render the shader and compare the pixels.

```sh
python gif_shader.py inspect examples/comet-dial/source.gif work/comet
python gif_shader.py render examples/comet-dial/shader.glsl work/comet/measurements.json work/comet/rendered
python gif_shader.py compare examples/comet-dial/source.gif work/comet/rendered work/comet/comparison.json --region 28 32 164 160
```

- **Inspect** saves composited reference PNGs, a contact sheet and JSON with frame delays, prevalent colors, mean luma and the center of luma change since the previous frame. Coordinates in the JSON use a top-left origin.
- **Render** captures PNGs at the midpoint of each GIF frame's display interval. The fragment shader uses Shadertoy's `mainImage` entry point. The offline WebGL2 renderer supplies `iResolution`, `iTime` and zero-based `iFrame` for each sample.
- **Compare** pairs equal-size PNGs named `frame-0000.png`, `frame-0001.png` and so on with the GIF. It reports mean absolute RGB error on a 0 to 255 scale per frame, plus a duration-weighted mean. The optional crop uses pixel bounds in left, top, right, bottom order.

On a local Chromium run, the example scored 3.4086 out of 255 across the full frame and 4.3354 inside the orbit crop. Inspect the tail and halo alongside the scores because the dark background occupies much of the frame. The GIF palette also creates visible color bands in the background. The shader draws a smooth vignette.

## Use another clip

Choose a short GIF you have permission to use and start with [starter.glsl](starter.glsl). Set the loop duration from `loop_ms` and build the static scene before you add motion. Keep all geometry and color inside the Image pass.

Use the same `--matte` color in both `inspect` and `compare` for a transparent reference. The inspector uses 100 ms for an absent or zero delay and preserves the encoded value in the measurement report. Use `render --chromium /path/to/executable` with an existing Chromium installation, or compare PNGs exported elsewhere at the listed sample times.

Recreate the reference with `python examples/comet-dial/make_source.py`. Run the CLI checks with `python -m unittest`.

## Credit

Inspired by [AnyVFX](https://github.com/gokayfem/anyvfx) by gokayfem. The CLI, example artwork, shader and workflow in this repo are original. Released under the [MIT License](LICENSE).
