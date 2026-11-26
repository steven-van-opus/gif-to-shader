#!/usr/bin/env python3
"""Inspect an effect GIF, render a procedural shader, and compare the frames."""

import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageOps, ImageSequence, ImageStat

DEFAULT_MATTE = "#000000"
DEFAULT_DELAY_MS = 100


def matte_color(value):
    try:
        rgb = ImageColor.getrgb(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"Invalid color: {value}") from error
    if len(rgb) != 3:
        raise argparse.ArgumentTypeError("Use an opaque RGB matte color.")
    return rgb


def composite_rgb(image, matte):
    rgba = image.convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", rgba.size, matte), rgba).convert("RGB")


def gif_frames(path, matte):
    with Image.open(path) as source:
        if source.format != "GIF":
            raise ValueError(f"{path} is not a GIF.")
        for frame in ImageSequence.Iterator(source):
            yield composite_rgb(frame, matte), frame.info.get("duration")


def frame_file(folder, index):
    return folder / f"frame-{index:04}.png"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def motion_centroid(current, previous):
    if previous is None:
        return None
    difference = ImageChops.difference(current, previous).convert("L")
    total = 0
    x_total = 0
    y_total = 0
    for index, weight in enumerate(difference.get_flattened_data()):
        if weight:
            y, x = divmod(index, current.width)
            total += weight
            x_total += (x + 0.5) * weight
            y_total += (y + 0.5) * weight
    if total == 0:
        return None
    return [round(x_total / total, 3), round(y_total / total, 3)]


def save_contact_sheet(folder, frames):
    count = min(len(frames), 16)
    indices = [index * (len(frames) - 1) // max(1, count - 1) for index in range(count)]
    columns = min(4, count)
    card_width, card_height = 176, 158
    rows = (count + columns - 1) // columns
    sheet = Image.new("RGB", (columns * card_width, rows * card_height), "#0b1220")
    draw = ImageDraw.Draw(sheet)
    for cell, index in enumerate(indices):
        x = cell % columns * card_width
        y = cell // columns * card_height
        with Image.open(frame_file(folder / "reference", index)) as full:
            thumb = ImageOps.contain(full, (160, 124), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x + (card_width - thumb.width) // 2, y + 8 + (124 - thumb.height) // 2))
        frame = frames[index]
        draw.text((x + 9, y + 137), f"#{index:02}   {frame['sample_seconds']:.3f}s   {frame['duration_ms']}ms", fill="#eff4ff")
    sheet.save(folder / "contact.png")


def inspect(source, output, matte):
    reference = output / "reference"
    reference.mkdir(parents=True, exist_ok=True)
    frames = []
    previous = None
    elapsed = 0
    for index, (image, source_delay) in enumerate(gif_frames(source, matte)):
        delay = source_delay or DEFAULT_DELAY_MS
        colors = Counter(image.get_flattened_data()).most_common(5)
        image.save(frame_file(reference, index))
        frames.append({
            "index": index,
            "source_duration_ms": source_delay,
            "duration_ms": delay,
            "start_ms": elapsed,
            "sample_seconds": (elapsed + delay / 2) / 1000,
            "mean_luma": round(ImageStat.Stat(image.convert("L")).mean[0], 4),
            "dominant_colors": [
                {"hex": "#{:02x}{:02x}{:02x}".format(*rgb), "pixels": count}
                for rgb, count in colors
            ],
            "motion_centroid_xy": motion_centroid(image, previous),
        })
        elapsed += delay
        previous = image

    save_contact_sheet(output, frames)
    write_json(output / "measurements.json", {
        "width": image.width,
        "height": image.height,
        "frame_count": len(frames),
        "loop_ms": elapsed,
        "matte_rgb": matte,
        "frames": frames,
    })
    print(f"{len(frames)} frames, {image.width}x{image.height}, {elapsed} ms. See {output / 'measurements.json'}.")


def render(shader, measurements, target, chromium):
    from render_webgl import render_pngs

    data = json.loads(measurements.read_text(encoding="utf-8"))
    width, height = data["width"], data["height"]
    samples = [frame["sample_seconds"] for frame in data["frames"]]
    shader_source = shader.read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as path:
        scratch = Path(path)
        for index, png in enumerate(render_pngs(shader_source, width, height, samples, chromium)):
            frame_file(scratch, index).write_bytes(png)
        target.mkdir(exist_ok=True)
        for frame in scratch.iterdir():
            frame.replace(target / frame.name)
    print(f"Rendered {len(samples)} frames to {target}.")


def rgb_mae(image_difference):
    return sum(ImageStat.Stat(image_difference).mean) / 3


def compare(source, renders, output, matte, region):
    frames = []
    elapsed = 0
    weighted_error = 0
    weighted_region_error = 0
    for index, (reference, source_delay) in enumerate(gif_frames(source, matte)):
        delay = source_delay or DEFAULT_DELAY_MS
        with Image.open(frame_file(renders, index)) as frame:
            if frame.format != "PNG" or frame.size != reference.size:
                raise ValueError(f"{frame_file(renders, index)} must be a PNG at {reference.width}x{reference.height}.")
            actual = composite_rgb(frame, matte)

        difference = ImageChops.difference(reference, actual)
        error = rgb_mae(difference)
        weighted_error += error * delay
        row = {"index": index, "sample_seconds": (elapsed + delay / 2) / 1000, "rgb_mae_255": round(error, 4)}
        if region:
            left, top, right, bottom = region
            if not (0 <= left < right <= reference.width and 0 <= top < bottom <= reference.height):
                raise ValueError("--region must be a rectangle within the source frame.")
            region_error = rgb_mae(difference.crop(region))
            weighted_region_error += region_error * delay
            row["region_rgb_mae_255"] = round(region_error, 4)
        frames.append(row)
        elapsed += delay

    report = {
        "duration_weighted_rgb_mae_255": round(weighted_error / elapsed, 4),
        "worst_frame_index": max(frames, key=lambda frame: frame["rgb_mae_255"])["index"],
        "matte_rgb": matte,
        "frames": frames,
    }
    if region:
        report["region_xyxy"] = region
        report["duration_weighted_region_rgb_mae_255"] = round(weighted_region_error / elapsed, 4)
    write_json(output, report)
    print(f"Duration-weighted RGB error: {report['duration_weighted_rgb_mae_255']:.4f}/255. See {output}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspection = commands.add_parser("inspect", help="Extract a GIF's timing, colors, motion and contact sheet.")
    inspection.add_argument("gif", type=Path)
    inspection.add_argument("output", type=Path)
    inspection.add_argument("--matte", type=matte_color, default=DEFAULT_MATTE)
    renderer = commands.add_parser("render", help="Render a Shadertoy-style GLSL file at the measured sample times.")
    renderer.add_argument("shader", type=Path)
    renderer.add_argument("measurements", type=Path)
    renderer.add_argument("output", type=Path)
    renderer.add_argument("--chromium", type=Path, help="Use an installed Chromium executable.")
    comparison = commands.add_parser("compare", help="Compare index-matched PNGs against the GIF frames.")
    comparison.add_argument("gif", type=Path)
    comparison.add_argument("rendered_frames", type=Path)
    comparison.add_argument("report", type=Path)
    comparison.add_argument("--matte", type=matte_color, default=DEFAULT_MATTE)
    comparison.add_argument("--region", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    args = parser.parse_args()

    try:
        if args.command == "inspect":
            inspect(args.gif, args.output, args.matte)
        elif args.command == "render":
            render(args.shader, args.measurements, args.output, args.chromium)
        else:
            compare(args.gif, args.rendered_frames, args.report, args.matte, args.region)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
