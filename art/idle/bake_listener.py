"""Bake the relaxed listener's poses into the PNG sheet used by Qt."""

from math import cos, sin, tau
from pathlib import Path

import numpy as np
from PIL import Image


COLUMNS, ROWS = 12, 6
WIDTH, HEIGHT = 176, 192
PADDING = 6
ART = Path(__file__).resolve().parent
OUTPUT = ART.parent.parent / "src/webmanager/ui/assets/headphone-dog-sprites.png"


def eased_fraction(values, start, end):
    fraction = np.clip((values - start) / (end - start), 0, 1)
    return fraction * fraction * (3 - 2 * fraction)


def main():
    with Image.open(ART / "listener-neutral.png") as sprite:
        height = HEIGHT - 2 * PADDING
        width = round(sprite.width * height / sprite.height)
        pixels = np.asarray(sprite.convert("RGBA").resize((width, height), Image.Resampling.NEAREST))
    y, x = np.indices((HEIGHT, WIDTH), dtype=np.float64)
    x -= PADDING
    y -= PADDING

    # Let the headphones follow the snout and the shoulders trail the head.
    head = 1 - eased_fraction(y, 69, 105)
    shoulder = eased_fraction(y, 62, 82) * (1 - eased_fraction(y, 84, 112))
    snout = eased_fraction(x, 36, 125)
    # Weight the motion below the knees. The seat and cassette stay anchored.
    near_foot = eased_fraction(y, 149, 177) * (1 - eased_fraction(x, 103, 122))
    far_foot = eased_fraction(y, 147, 171) * eased_fraction(x, 116, 128)

    sheet = Image.new("RGBA", (COLUMNS * WIDTH, ROWS * HEIGHT))
    for index in range(COLUMNS * ROWS):
        phase = index * tau / (COLUMNS * ROWS)
        beat = (1 - cos(2 * phase)) / 2
        nod = beat * (0.85 + 0.15 * sin(phase))
        sway = sin(phase)
        tap = (1 - cos(2 * phase - 0.8)) / 2
        dx = head * (2.9 * sway + 1.3 * nod) + shoulder * (1.1 * sin(phase - 0.45))
        dx += near_foot * (1.8 * sin(2 * phase - 1.1)) + far_foot * (4.5 * tap)
        dy = head * (nod * (1.1 + 3.1 * snout)) + shoulder * (0.85 * sin(2 * phase - 0.6))
        dy -= far_foot * (3.2 * tap)

        sample_x = np.rint(x - dx).astype(int)
        sample_y = np.rint(y - dy).astype(int)
        inside = (0 <= sample_x) & (sample_x < width) & (0 <= sample_y) & (sample_y < height)
        frame = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
        frame[inside] = pixels[sample_y[inside], sample_x[inside]]
        sheet.paste(Image.fromarray(frame), (index % COLUMNS * WIDTH, index // COLUMNS * HEIGHT))

    sheet.save(OUTPUT, optimize=True)


if __name__ == "__main__":
    main()
