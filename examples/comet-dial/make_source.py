"""Draw the original Comet Dial reference with Pillow."""

import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 192
SCALE = 2
CENTER = 96
DELAYS = [70, 70, 80, 110, 140, 110, 80, 70, 70, 90, 110, 100]
ORBIT = (57, 40)


def disk(draw, x, y, radius, color):
    draw.ellipse(
        tuple(round(value * SCALE) for value in (x - radius, y - radius, x + radius, y + radius)),
        fill=color,
    )


def oval(draw, rx, ry, color):
    draw.ellipse(
        tuple(round(value * SCALE) for value in (CENTER - rx, CENTER - ry, CENTER + rx, CENTER + ry)),
        outline=color,
        width=SCALE,
    )


def orbit(theta):
    return CENTER + ORBIT[0] * math.cos(theta), CENTER + ORBIT[1] * math.sin(theta)


def backdrop():
    edge = SIZE * SCALE
    pixels = []
    for y in range(edge):
        for x in range(edge):
            distance = math.hypot(x / SCALE - CENTER, y / SCALE - CENTER) / CENTER
            glow = max(0, 1 - distance) ** 1.4
            pixels.append((round(6 + 9 * glow), round(12 + 14 * glow), round(26 + 19 * glow)))
    image = Image.new("RGB", (edge, edge))
    image.putdata(pixels)
    draw = ImageDraw.Draw(image, "RGBA")
    for y in range(12, SIZE, 12):
        for x in range(12, SIZE, 12):
            disk(draw, x, y, 0.48, (111, 150, 208, 50))
    oval(draw, 75, 75, (91, 132, 194, 100))
    oval(draw, 69, 69, (45, 88, 153, 140))
    oval(draw, *ORBIT, (64, 184, 206, 115))
    for tick in range(32):
        angle = math.tau * tick / 32
        inside = 76 if tick % 4 == 0 else 78
        points = [
            ((CENTER + r * math.cos(angle)) * SCALE, (CENTER + r * math.sin(angle)) * SCALE)
            for r in (inside, 81)
        ]
        draw.line(points, fill=(110, 175, 241, 130), width=SCALE)
    draw.line((89 * SCALE, 96 * SCALE, 103 * SCALE, 96 * SCALE), fill=(97, 152, 214, 125), width=SCALE)
    draw.line((96 * SCALE, 89 * SCALE, 96 * SCALE, 103 * SCALE), fill=(97, 152, 214, 125), width=SCALE)
    return image


def draw_frame(base, phase):
    theta = math.tau * (phase - 0.25)
    image = base.copy()
    draw = ImageDraw.Draw(image, "RGBA")
    for index in range(18, 0, -1):
        strength = 1 - index / 19
        x, y = orbit(theta - index * 0.064)
        disk(draw, x, y, 2 + 3 * strength, (26, 199, 209, round(46 * strength)))
        disk(draw, x, y, 0.6 + 1.5 * strength, (126, 247, 225, round(180 * strength)))
    x, y = orbit(theta)
    for radius, alpha in [(18, 9), (14, 15), (11, 23), (8, 38), (5, 80)]:
        disk(draw, x, y, radius, (255, 134, 64, alpha))
    disk(draw, x, y, 3.8, (255, 190, 105, 255))
    disk(draw, x, y, 1.7, (255, 248, 210, 255))
    draw.line((x * SCALE, (y - 7) * SCALE, x * SCALE, (y + 7) * SCALE), fill=(255, 203, 136, 140), width=1)
    draw.line(((x - 7) * SCALE, y * SCALE, (x + 7) * SCALE, y * SCALE), fill=(255, 203, 136, 140), width=1)
    return image.resize((SIZE, SIZE), Image.Resampling.LANCZOS).quantize(colors=128, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)


def main():
    elapsed = 0
    base = backdrop()
    frames = []
    for delay in DELAYS:
        frames.append(draw_frame(base, (elapsed + delay / 2) / sum(DELAYS)))
        elapsed += delay
    output = Path(__file__).with_name("source.gif")
    frames[0].save(output, save_all=True, append_images=frames[1:], loop=0, duration=DELAYS, disposal=1)


if __name__ == "__main__":
    main()
