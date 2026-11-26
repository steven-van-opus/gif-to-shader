---
name: gif-to-shader
description: Rebuild a short effect GIF as a procedural GLSL Image pass and score the rendered frames. Use with Python, Pillow and optionally the local Chromium renderer.
---

# GIF to Shader

## Establish the timing

Run `python gif_shader.py inspect input.gif work/clip`. Check `contact.png` and `measurements.json` before drawing. Convert `loop_ms` to seconds and record the points where the clip changes speed, direction or brightness. Choose three sample frames spanning the loop. Use the JSON sample seconds when you compare them.

Read locations from the composited reference PNGs. The motion centroid summarizes all pixel changes weighted by their brightness. Mark the moving object's position separately when you need a path.

## Draw the fixed features

Copy `starter.glsl` into the work folder. Sketch the backdrop and any stationary shapes first. Express coordinates relative to frame height so circles retain their shape at different aspect ratios. Account for GLSL's bottom-left origin when you use measurements from PNGs.

Capture the static shader once at the intended output size. Check a recognizable anchor or a grid intersection against the reference before adding the effect.

## Build the motion

Fit a cycle to the sample times. Start with the moving silhouette and path, then add its tail and glow. Use `iTime` and a wrapped phase. If the measured path needs keyframes, interpolate between the neighboring points and include the transition through the wrap. Keep the Image pass texture-free for a self-contained shader.

## Check the result

Render at the exact measured sample times.

```sh
python gif_shader.py render work/clip/shader.glsl work/clip/measurements.json work/clip/rendered
python gif_shader.py compare input.gif work/clip/rendered work/clip/comparison.json
```

Add `--region LEFT TOP RIGHT BOTTOM` to measure a fixed area around the effect. Compare the full loop visually and review the highest-error frame. Check whether the observed difference comes from placement, timing or color. Change one of those at a time and rerun the same render and comparison to see what improved.

Attach the shader and report, record the matte and sample size, and describe any visible differences left in the loop. The controlled Comet Dial example includes a reference, a matching shader and sample renders.
