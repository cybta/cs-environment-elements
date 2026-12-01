"""The flowers' one shared picture (nature/flowers.py; user, 2026-12-01: Desktop/ref/flowers, copied to
tools/sources/flowers): every bloom, petal and leaf of the petunia, the hibiscus and the tulips cut out of the user's
pictures, 1024 x 1024 RGBA, alpha clip 0.5, so all the flowers share one material.

Each cutout loses its pale outer rim (a few pixels of alpha); the colour around it is filled with its own, so the clip
and the mip maps show no fringe. The bottom row holds whole plants for the far LODs, rendered from the LOD0 models by
tools/bake_flower_far.py (tools/sources/flowers/far_*.png): run this, that, then this again after a model change.

    python tools/make_flower_textures.py      (Pillow only)
-> cs_environment_elements/nature/textures/flowers/flowers_diff.png
The cells are listed in nature/flower_plants.py too (CELLS): keep both alike.
"""

import os

from PIL import Image, ImageDraw, ImageFilter

from make_grass_cards import fill

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "sources", "flowers")
OUT = os.path.join(ROOT, "cs_environment_elements", "nature", "textures", "flowers", "flowers_diff.png")
SIZE = 1024
# a bloom: (file, middle, radius of the circle its cell shows) -> cell; the middle is the cell's middle
BLOOMS = [("red-flowe.png", (338, 352), 306, (0, 0, 384, 384), 5),
          ("purple-flower.png", (425, 632), 415, (384, 0, 768, 384), 3)]
# a part: (file, box in the source, cell, erode, brightness or one for red, green and blue); fitted to the cell less 4 px all round
PARTS = [("red-flowe.png", (667, 121, 1212, 549), (0, 384, 384, 704), 3, 0.8),
         ("purple-flower.png", (859, 418, 1536, 881), (384, 384, 768, 704), 3, (0.62, 0.76, 0.5)),
         ("tulipe-red.png", (905, 57, 1042, 637), (768, 0, 896, 512), 3, (0.82, 0.92, 0.6)),
         ("tulipe-red.png", (262, 82, 440, 318), (896, 0, 1024, 192), 3, 1.1),
         ("tulipe-yellow.png", (262, 82, 440, 318), (896, 192, 1024, 384), 3, 1.35)]
# plain colours (stems, the hibiscus's column)
PLAIN = [((86, 122, 52), (896, 384, 960, 448)), ((226, 168, 50), (960, 384, 1024, 448)),
         ((58, 82, 38), (896, 448, 960, 512)), ((150, 22, 24), (960, 448, 1024, 512))]
FAR = ["tulip_red", "tulip_yellow", "hibiscus", "petunia"]


def cut(name, erode):
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    if erode > 1:
        im.putalpha(im.getchannel("A").filter(ImageFilter.MinFilter(erode)).filter(ImageFilter.GaussianBlur(0.7)))
    return im


def only_piece(im, box):
    """The box's largest piece alone: a neighbouring petal's corner in the box goes."""
    im = im.crop(box)
    a = im.getchannel("A").point(lambda v: 255 if v > 100 else 0)
    ImageDraw.floodfill(a, (im.width // 2, im.height // 2), 128)
    a = a.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(3))
    empty = Image.new("L", im.size, 0)
    im.putalpha(Image.composite(im.getchannel("A"), empty, a))
    return im


def put(sheet, im, cell, at):
    """`im` into its cell, the cell's empty pixels filled with its own colours."""
    c = Image.new("RGBA", (cell[2] - cell[0], cell[3] - cell[1]), (0, 0, 0, 0))
    c.paste(im, at)
    sheet.paste(fill(c), cell[:2])


def main():
    sheet = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for name, (cx, cy), r, cell, erode in BLOOMS:
        im = cut(name, erode)
        box = (cx - r, cy - r, cx + r, cy + r)
        x0, y0 = min(0, box[0]), min(0, box[1])                    # room round the source
        big = Image.new("RGBA", (im.width - 2 * x0, im.height - 2 * y0), (0, 0, 0, 0))
        big.paste(im, (-x0, -y0))
        im = big.crop((box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0))
        pieces = im.getchannel("A")
        n = cell[2] - cell[0]
        # only what belongs to the bloom: the leaves stand beside it in the same picture
        mask = pieces.point(lambda v: 255 if v > 100 else 0)
        ImageDraw.floodfill(mask, (r, r), 128)
        keep = mask.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(3))
        im.putalpha(Image.composite(pieces, Image.new("L", im.size, 0), keep))
        put(sheet, im.convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA"), cell, (0, 0))
    for name, box, cell, erode, bright in PARTS:
        im = only_piece(cut(name, erode), box) if name.startswith("tul") else cut(name, erode).crop(box)
        w, h = cell[2] - cell[0] - 8, cell[3] - cell[1] - 8
        alpha = im.getchannel("A")
        k = bright if isinstance(bright, tuple) else (bright,) * 3
        bands = im.convert("RGB").split()
        im = Image.merge("RGB", [b.point(lambda v, m=m: min(255, int(v * m))) for b, m in zip(bands, k)]).convert("RGBA")
        im.putalpha(alpha)
        put(sheet, im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA"), cell, (4, 4))
    for col, cell in PLAIN:
        sheet.paste((*col, 255), cell)
    for k, name in enumerate(FAR):
        path = os.path.join(SRC, f"far_{name}.png")
        if os.path.exists(path):
            im = Image.open(path).convert("RGBA").convert("RGBa").resize((256, 256), Image.BOX).convert("RGBA")
            # thin stems and leaf tips must survive the clip at a distance
            im.putalpha(im.getchannel("A").point(lambda v: min(255, int(v * 1.5))))
            put(sheet, im, (k * 256, 768, k * 256 + 256, 1024), (0, 0))
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
