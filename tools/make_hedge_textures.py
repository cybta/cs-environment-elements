"""The hedge's textures from the user's picture (tools/sources/hedge/hedge.png, 2026-11-30: a square of leaves cut out on
a transparent background, its edges ragged leaves):

  hedge_leaves_diff.png   1024, RGBA: the outer box. Seamless: the picture laid over itself every PERIOD px, so the
                          ragged leaves of one copy's edge lie on the next copy (no leaf is cut). Gaps stay open.
  hedge_leaves_nor.png    its normal map (OpenGL), from the leaves' own shading: veins, edges
  hedge_solid_diff.jpg    the same tile with the gaps filled dark: the inner box, and the whole hedge far away
  hedge_sprigs_diff.png   1024, RGBA, 2 x 2 sprigs of whole leaves for the cards sticking out (LEAVES: 14 leaves that
                          lie on top in the picture, traced by hand), stem at the bottom of each cell

The white left over from the old background (in the gaps, along leaf edges) is removed, and the colour under the
transparent parts is grown out from the leaves, so neither the clip edge nor the mip maps show white.

    python tools/make_hedge_textures.py      (Pillow only)
-> cs_environment_elements/nature/textures/hedge/
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "sources", "hedge", "hedge.png")
OUT = os.path.join(ROOT, "cs_environment_elements", "nature", "textures", "hedge")
PERIOD = 1330                # px of the source per tile (its solid part is about 1440)
START = 130                  # where the tile starts in the source
SIZE = 1024
DARK = (13, 26, 9)           # between the leaves of the solid tile
# Whole leaves: crop origin in the source, then stem, tip and outline in px of a 2.5 x enlargement of that crop
A, B, C, D = (480, 100), (340, 840), (860, 860), (960, 60)
LEAVES = (
    (A, (680, 368), (893, 28), [(690, 310), (688, 250), (705, 180), (745, 115), (800, 75), (855, 55), (893, 28),
                                (885, 80), (888, 140), (860, 215), (810, 285), (760, 325), (705, 340), (680, 368)]),
    (A, (1148, 465), (938, 133), [(1120, 445), (1060, 395), (1010, 365), (975, 320), (957, 270), (958, 220), (955, 180),
                                  (938, 133), (985, 140), (1040, 160), (1100, 205), (1140, 255), (1150, 310),
                                  (1138, 360), (1118, 405), (1148, 465)]),
    (B, (92, 462), (478, 253), [(110, 440), (115, 380), (140, 320), (190, 265), (260, 232), (340, 230), (430, 240),
                                (478, 253), (430, 310), (370, 380), (300, 430), (220, 460), (150, 462), (92, 462)]),
    (B, (855, 92), (597, 385), [(790, 95), (720, 115), (650, 180), (610, 250), (590, 310), (590, 370), (597, 385),
                                (650, 375), (720, 345), (790, 290), (835, 220), (858, 150), (855, 92)]),
    (B, (393, 405), (615, 195), [(415, 360), (440, 310), (480, 250), (520, 215), (560, 200), (615, 195), (585, 240),
                                 (550, 290), (500, 345), (440, 385), (393, 405)]),
    (B, (955, 310), (1010, -10), [(925, 260), (905, 190), (905, 120), (925, 60), (960, 20), (1000, -12), (1040, 0),
                                  (1070, 60), (1080, 130), (1065, 200), (1030, 250), (985, 290), (955, 310)]),
    (C, (540, 300), (490, 92), [(505, 280), (455, 240), (420, 190), (405, 150), (410, 115), (440, 100), (480, 95),
                                (515, 92), (560, 130), (578, 185), (575, 240), (555, 280), (540, 300)]),
    (C, (108, 187), (490, 308), [(150, 185), (190, 155), (250, 138), (320, 142), (380, 170), (430, 220), (470, 270),
                                 (490, 308), (440, 332), (360, 336), (280, 320), (210, 270), (170, 225), (140, 195)]),
    (C, (133, 425), (245, 705), [(115, 470), (103, 540), (115, 600), (150, 660), (200, 690), (245, 705), (268, 650),
                                 (278, 590), (275, 530), (250, 490), (200, 455), (133, 425)]),
    (D, (365, 145), (360, 590), [(320, 185), (280, 240), (262, 320), (262, 400), (285, 470), (320, 520), (345, 560),
                                 (360, 590), (370, 550), (410, 500), (435, 420), (442, 320), (430, 250), (400, 195),
                                 (365, 145)]),
    (D, (515, 742), (742, 535), [(525, 680), (530, 620), (570, 580), (640, 530), (690, 518), (742, 535), (725, 590),
                                 (680, 640), (620, 670), (550, 700), (515, 742)]),
    (D, (955, 930), (755, 1120), [(900, 935), (840, 960), (790, 1000), (770, 1060), (755, 1120), (810, 1115),
                                  (870, 1095), (925, 1050), (955, 1000), (960, 960), (955, 930)]),
    (D, (795, 525), (845, 165), [(775, 490), (758, 430), (755, 350), (765, 270), (800, 210), (845, 165), (870, 210),
                                 (890, 270), (885, 350), (865, 420), (830, 480), (795, 525)]),
    (D, (365, 915), (550, 1132), [(370, 960), (385, 1010), (420, 1060), (480, 1100), (550, 1132), (560, 1080),
                                  (545, 1030), (520, 980), (470, 950), (410, 925), (365, 915)]),
)
LIGHT = (0, 1, 4, 9, 10, 11)                # the young, light leaves: toward a sprig's tip


def threshold(band, t):
    return band.point(lambda v: 255 if v > t else 0)


def grow(im):
    """The picture's colour carried out over its transparent parts (alpha kept): blurs of the opaque pixels, finer ones
    over coarser ones."""
    alpha = im.getchannel("A")
    base = Image.new("RGBA", im.size, (40, 85, 30, 255))
    for r in (48, 16, 6, 2, 1):
        pre = im.convert("RGBa")
        blur = Image.merge("RGBa", [b.filter(ImageFilter.GaussianBlur(r)) for b in pre.split()])
        a = blur.split()[3]
        blur = blur.convert("RGBA")
        blur.putalpha(a.point(lambda v: 255 if v > 24 else 0))
        base.alpha_composite(blur)
    solid = im.copy()
    solid.putalpha(threshold(alpha, 200))
    base.alpha_composite(solid)
    base.putalpha(alpha)
    return base


def clean(im):
    """Drop the old background's white (gap remains, leaf rims) and close the pin holes in the leaves."""
    r, g, b, a = im.split()
    white = threshold(ImageChops.darker(ImageChops.darker(r, g), b), 138)
    blobs = white.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))
    a = threshold(ImageChops.subtract(a, blobs), 128)
    closed = a.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    colour = ImageChops.subtract(a.filter(ImageFilter.MinFilter(5)), white.filter(ImageFilter.MaxFilter(3)))
    src = Image.merge("RGBA", (r, g, b, colour))            # only sure leaf pixels give colour
    out = grow(src)
    out.putalpha(closed.filter(ImageFilter.GaussianBlur(0.8)))
    return out


def tile(im):
    """One PERIOD square of the picture repeated over itself, wrapping: each copy lies over the one before."""
    n = PERIOD
    shade = Image.new("RGBA", im.size, (6, 14, 4, 0))       # a soft contact shadow under a copy's edge leaves
    shade.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.45)))
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            at = (dx * n - START, dy * n - START)
            lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            lay.paste(shade, at)
            lay.putalpha(ImageChops.multiply(lay.getchannel("A"), out.getchannel("A")))     # on leaves only
            out.alpha_composite(lay)
            lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            lay.paste(im, at)
            out.alpha_composite(lay)
    return out


def wrapped(im, fn, pad=32):
    """fn(picture) as if the picture went on all round."""
    w, h = im.size
    big = Image.new(im.mode, (w + 2 * pad, h + 2 * pad))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            big.paste(im, (pad + dx * w, pad + dy * h))
    return fn(big).crop((pad, pad, pad + w, pad + h))


def normal(rgba):
    """OpenGL normal map (+Y up): slopes of the leaves' shading."""
    flat = Image.new("RGBA", rgba.size, (*DARK, 255))
    flat.alpha_composite(rgba)
    grey = flat.convert("L")

    def go(g):
        g = g.filter(ImageFilter.GaussianBlur(1.2))
        dx = g.filter(ImageFilter.Kernel((3, 3), [1, 0, -1, 2, 0, -2, 1, 0, -1], 3.0, 128))
        dy = g.filter(ImageFilter.Kernel((3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], 3.0, 128))
        return Image.merge("RGB", (dx, dy, Image.new("L", g.size, 235)))
    return wrapped(grey, go)


# --------------------------------------------------------------------------
# Sprigs
# --------------------------------------------------------------------------

def leaf(im, spec, length=300):
    """A traced leaf on its own, stem at the bottom middle, tip up -> RGBA `length` px tall."""
    (ox, oy), stem, tip, outline = spec
    q = 4                                                  # traced and cut at 4 x the source
    to = lambda p: (ox + p[0] / 2.5, oy + p[1] / 2.5)      # noqa: E731
    s, t = to(stem), to(tip)
    pts = [to(p) for p in outline]
    x0, y0 = int(min(p[0] for p in pts)) - 8, int(min(p[1] for p in pts)) - 8
    x1, y1 = int(max(p[0] for p in pts)) + 8, int(max(p[1] for p in pts)) + 8
    crop = im.crop((x0, y0, x1, y1)).convert("RGB").resize(((x1 - x0) * q, (y1 - y0) * q), Image.LANCZOS)
    n, sm = len(pts), []
    for i in range(n):                                     # a smooth curve through the traced points
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for k in range(8):
            u = k / 8
            sm.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * u + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * u * u
                                   + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * u ** 3) for c in (0, 1)))
    mask = Image.new("L", crop.size, 0)
    ImageDraw.Draw(mask).polygon([((x - x0) * q, (y - y0) * q) for x, y in sm], fill=255)
    mask = mask.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(2))
    crop.putalpha(mask)
    ang = math.degrees(math.atan2(t[0] - s[0], -(t[1] - s[1])))      # clockwise from straight up
    up = crop.rotate(ang, Image.BICUBIC, expand=True)
    up = up.crop(up.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox())
    return up.resize((max(1, round(up.width * length / up.height)), length), Image.LANCZOS)


def sprig(leaves, seed, size=1024, pairs=5):
    """Leaves up both sides of a thin stem, the light ones toward the tip. Drawn at `size`, stem foot at the bottom."""
    rng = random.Random(seed)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bend = rng.uniform(-0.10, 0.10) * size
    foot, top = (size * 0.5, size * 0.995), (size * 0.5 + bend, size * 0.36)

    def at(u):
        mid = (foot[0] - bend * 0.5, (foot[1] + top[1]) / 2)
        return tuple((1 - u) ** 2 * foot[c] + 2 * u * (1 - u) * mid[c] + u * u * top[c] for c in (0, 1))

    def put(lf, p, deg, length):
        length *= min(1.0, 0.52 * lf.height / lf.width)       # a broad leaf drawn smaller
        k = length / lf.height
        lf = lf.resize((max(1, round(lf.width * k)), max(1, round(length))), Image.LANCZOS)
        if rng.random() < 0.5:
            lf = lf.transpose(Image.FLIP_LEFT_RIGHT)
        pad = Image.new("RGBA", (2 * lf.height + 8, 2 * lf.height + 8), (0, 0, 0, 0))       # stem at its middle
        pad.paste(lf, (pad.width // 2 - lf.width // 2, pad.height // 2 - lf.height))
        pad = pad.rotate(-deg, Image.BICUBIC)
        xy = (round(p[0] - pad.width / 2), round(p[1] - pad.height / 2))
        lay = Image.new("RGBA", out.size, (0, 0, 0, 0))
        lay.paste(pad, xy)
        sh = Image.new("RGBA", out.size, (4, 10, 3, 0))     # its shadow on the leaves below it
        sh.putalpha(ImageChops.multiply(ImageChops.offset(lay.getchannel("A"), 5, 10).filter(
            ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.5)), out.getchannel("A")))
        out.alpha_composite(sh)
        out.alpha_composite(lay)

    d = ImageDraw.Draw(out)
    for i in range(500):
        u = i / 500
        (x, y), w = at(u), 7 - 4 * u
        d.ellipse((x - w, y - w, x + w, y + w), fill=(84, 92, 38, 255))
    dark = [k for k in range(len(LEAVES)) if k not in LIGHT]
    for i in range(pairs):
        u = 0.20 + 0.70 * i / (pairs - 1)
        for side in (1, -1) if rng.random() < 0.5 else (-1, 1):
            pick = rng.choice(LIGHT if rng.random() < 0.15 + 0.6 * u else dark)
            put(leaves[pick], at(u + rng.uniform(-0.04, 0.04)), side * (80 - 38 * u + rng.uniform(-11, 11)),
                size * rng.uniform(0.38, 0.45) * (1.0 - 0.22 * u))
    put(leaves[rng.choice(LIGHT)], at(0.97), rng.uniform(-10, 10), size * 0.33)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    src = Image.open(SRC).convert("RGBA")
    im = clean(src)
    t = tile(im)
    t = wrapped(t, grow).resize((SIZE, SIZE), Image.LANCZOS)
    a = t.getchannel("A")
    hist = a.histogram()
    print(f"tile: {100 * sum(hist[:128]) / (SIZE * SIZE):.1f} % open")
    t.save(os.path.join(OUT, "hedge_leaves_diff.png"), optimize=True)
    normal(t).save(os.path.join(OUT, "hedge_leaves_nor.png"), optimize=True)
    solid = Image.new("RGBA", t.size, (*DARK, 255))
    solid.alpha_composite(t)
    solid.convert("RGB").save(os.path.join(OUT, "hedge_solid_diff.jpg"), quality=90)

    leaves = [leaf(im, s) for s in LEAVES]
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for k in range(4):
        sp = sprig(leaves, 11 + k * 7).resize((508, 508), Image.LANCZOS)
        atlas.paste(sp, ((k % 2) * 512 + 2, (k // 2) * 512 + 2))
    grow(atlas).save(os.path.join(OUT, "hedge_sprigs_diff.png"), optimize=True)


if __name__ == "__main__":
    main()
