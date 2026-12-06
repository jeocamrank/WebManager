"""Bake the relaxed listener's poses into the PNG sheet used by Qt."""

from math import cos, sin, tau
from pathlib import Path

from PIL import Image


COLUMNS, ROWS = 12, 6
WIDTH, HEIGHT = 176, 192
RESOLUTION = 2
PADDING = 6
CELL_WIDTH, CELL_HEIGHT = WIDTH * RESOLUTION, HEIGHT * RESOLUTION
ART = Path(__file__).resolve().parent
OUTPUT = ART.parent.parent / "src/webmanager/ui/assets/headphone-dog-sprites.png"


def eased_fraction(value, start, end):
    fraction = min(1, max(0, (value - start) / (end - start)))
    return fraction * fraction * (3 - 2 * fraction)


def frame_mesh(phase):
    sway = sin(phase)
    nod = (1 - cos(2 * phase)) / 2 * (0.85 + 0.15 * sway)
    shoulder_shift = 0.9 * sin(phase - 0.45)
    near_kick = 1.4 * sin(2 * phase - 1.1)
    far_kick = (1 - cos(2 * phase - 0.8)) / 2

    def sample(px, py):
        x, y = px / RESOLUTION - PADDING, py / RESOLUTION - PADDING
        # Keep the face and headphones rigid. Blend into the torso below the jaw.
        neck = 111 - 17 * eased_fraction(x, 65, 91)
        head = 1 - eased_fraction(y, 82, neck)
        shoulder = eased_fraction(y, 78, 93) * (1 - eased_fraction(y, 96, 118))
        shoulder *= 1 - eased_fraction(x, 60, 85)
        near_foot = eased_fraction(y, 149, 177) * (1 - eased_fraction(x, 103, 122))
        far_foot = eased_fraction(y, 147, 171) * eased_fraction(x, 116, 128)
        dx = head * (2.4 * sway + nod) + shoulder * shoulder_shift
        dx += near_foot * near_kick + far_foot * (3.5 * far_kick)
        dy = head * (3.7 * nod) - far_foot * (2.8 * far_kick)
        return px - dx * RESOLUTION, py - dy * RESOLUTION

    mesh = []
    step = 8 * RESOLUTION
    for top in range(0, CELL_HEIGHT, step):
        bottom = min(top + step, CELL_HEIGHT)
        for left in range(0, CELL_WIDTH, step):
            right = min(left + step, CELL_WIDTH)
            quad = sample(left, top) + sample(left, bottom) + sample(right, bottom) + sample(right, top)
            mesh.append(((left, top, right, bottom), quad))
    return mesh


def main():
    cell = Image.new("RGBA", (CELL_WIDTH, CELL_HEIGHT))
    with Image.open(ART / "listener-neutral.png") as sprite:
        height = (HEIGHT - 2 * PADDING) * RESOLUTION
        width = round(sprite.width * height / sprite.height)
        source = sprite.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)
    cell.paste(source, (PADDING * RESOLUTION, PADDING * RESOLUTION))

    sheet = Image.new("RGBA", (COLUMNS * CELL_WIDTH, ROWS * CELL_HEIGHT))
    for index in range(COLUMNS * ROWS):
        phase = index * tau / (COLUMNS * ROWS)
        frame = cell.transform(cell.size, Image.Transform.MESH, frame_mesh(phase), Image.Resampling.BILINEAR)
        sheet.paste(frame, (index % COLUMNS * CELL_WIDTH, index // COLUMNS * CELL_HEIGHT))
    sheet.save(OUTPUT, optimize=True)


if __name__ == "__main__":
    main()
