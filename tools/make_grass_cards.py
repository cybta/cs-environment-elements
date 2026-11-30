"""Pictures for the grass cards (nature/grass_cards.py; user, 2026-11-30: "add this crosscard to the bushes"): a clump
of grass blades fanning out from one base, composed from the single blades of the grass atlas (the output of
tools/make_grass_textures.py: grass_blades_diff.png + grass_blades.json), two cells side by side:

  cell 0  green blades only
  cell 1  the same with about a third dry (yellow / brown) blades

Each cell 512 x 512: 22 blades, each scaled to 55-100 % of the cell's height, standing along the bottom edge's middle
half and leaning out the further they stand from the middle (a fan; every tip kept inside the cell), drawn back to
front. Then the colour outside the
blades is filled with the blades' own colour (blurred outwards), so the alpha clip and the mip maps show no fringe.

    python tools/make_grass_cards.py      (Pillow only)
-> cs_environment_elements/nature/textures/grass/grass_cards_diff.png (1024 x 512 RGBA)
"""

import json
import math
import os
import random

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cs_environment_elements", "nature", "textures", "grass")
CELL = 512
BLADES = 22
MARGIN = 24              # px: blade tips stay this far inside the cell
BASE = CELL - 6              # px: where the blades stand


def blade_images():
    atlas = Image.open(os.path.join(DIR, "grass_blades_diff.png")).convert("RGBA")
    w, h = atlas.size
    out = []
    with open(os.path.join(DIR, "grass_blades.json")) as f:
        for b in json.load(f)["blades"]:
            box = (int(b["u0"] * w), int((1 - b["v1"]) * h), int(b["u1"] * w), int((1 - b["v0"]) * h))
            out.append((atlas.crop(box), b["kind"]))
    return out


def paste(cell, im, x, y):
    """Alpha-composite `im` with its top left at (x, y), clipped to the cell."""
    sx, sy = max(0, -x), max(0, -y)
    dx, dy = max(0, x), max(0, y)
    w, h = min(im.width - sx, cell.width - dx), min(im.height - sy, cell.height - dy)
    if w > 0 and h > 0:
        cell.alpha_composite(im.crop((sx, sy, sx + w, sy + h)), (dx, dy))


def clump(rng, blades, dry_share):
    green = [im for im, k in blades if k == "green"]
    dry = [im for im, k in blades if k == "dry"] or green
    cell = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    picks = sorted((rng.random(), CELL * (0.22 + 0.56 * (k + rng.uniform(0.1, 0.9)) / BLADES)) for k in range(BLADES))
    for _depth, x in picks:                                  # back to front
        im = rng.choice(dry if rng.random() < dry_share else green)
        s = (CELL - 20) * rng.uniform(0.55, 1.0) / im.height
        im = im.resize((max(2, int(im.width * s * 1.1)), max(2, int(im.height * s))), Image.LANCZOS)
        lean = (x - CELL / 2) / (CELL / 2) * 30 + rng.uniform(-6, 6)    # degrees, outward from the middle
        tip = x + math.sin(math.radians(lean)) * (im.height + im.width)
        if not MARGIN <= tip <= CELL - MARGIN:                           # lean less: the tip stays in the cell
            room = (min(max(tip, MARGIN), CELL - MARGIN) - x) / (im.height + im.width)
            lean = math.degrees(math.asin(max(-1.0, min(1.0, room))))
        c = im.height                                        # a square pad, the blade's base at its centre
        pad = Image.new("RGBA", (2 * c, 2 * c), (0, 0, 0, 0))
        pad.paste(im, (c - im.width // 2, c - im.height))
        pad = pad.rotate(-lean, resample=Image.BICUBIC, center=(c, c))
        paste(cell, pad, int(x) - c, BASE - c)
    return cell


def fill(im):
    """The colour of the empty pixels: the blades' colour blurred outwards (premultiplied, so empty space adds
    nothing), the nearest blur that reaches a pixel wins; the blades and the alpha untouched."""
    solid = im.getchannel("A").point(lambda a: 255 if a > 160 else 0)
    blurs = [im.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA") for r in (3, 8, 24, 64)]
    mean = im.convert("RGBa").resize((1, 1), Image.BOX).convert("RGBA").getpixel((0, 0))[:3]
    rgb = Image.new("RGB", im.size, mean)                    # far from every blade: their average colour
    for b in reversed(blurs):
        rgb = Image.composite(b.convert("RGB"), rgb, b.getchannel("A").point(lambda a: 255 if a > 8 else 0))
    rgb = Image.composite(im.convert("RGB"), rgb, solid)
    out = rgb.convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def main():
    rng = random.Random(5)
    blades = blade_images()
    sheet = Image.new("RGBA", (CELL * 2, CELL), (0, 0, 0, 0))
    sheet.alpha_composite(clump(rng, blades, 0.0), (0, 0))
    sheet.alpha_composite(clump(rng, blades, 0.35), (CELL, 0))
    fill(sheet).save(os.path.join(DIR, "grass_cards_diff.png"))
    print("wrote", os.path.join(DIR, "grass_cards_diff.png"))


if __name__ == "__main__":
    main()
