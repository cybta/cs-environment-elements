"""The second flower sheet, from the user's photographs (2026-12-01, Desktop/ref/flowers/new, copied to
tools/sources/flowers/new; the first one was painted): hydrangea heads, the pink flower, coreopsis, lavender,
bougainvillea, leaf bunches and climbers put together from the single leaves; marigold from the coreopsis's petals;
geranium from the kids house's cutouts. 2048 x 2048 RGBA, alpha clip 0.5, for nature/flower_shrubs.py, flower_climbers.py
and the garden arches. Cells are in 1024ths (flower_shrubs.CELLS). The whole plants of the far LODs come from
tools/bake_flower_far.py: run this, that, then this again.

    python tools/make_flower_shrub_textures.py      (Pillow only)
-> cs_environment_elements/nature/textures/flowers/flower_shrubs_diff.png
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

from make_grass_cards import fill

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "sources", "flowers")
NEW = os.path.join(SRC, "new")
PKG = os.path.join(ROOT, "cs_environment_elements")
OUT = os.path.join(PKG, "nature", "textures", "flowers", "flower_shrubs_diff.png")
S = 2                                     # px per unit of the 1024 layout
BOUGAINVILLEA = "16877042-31e7-473c-b4a6-5d03b6d47480.jpg"
# leaves.png: name -> (its box, degrees that stand it upright, stem down)
LEAVES = {"ovate": (605, 79, 684, 183, -37), "ribbed": (29, 60, 186, 244, 40), "long": (789, 90, 992, 172, 90),
          "serrate": (778, 280, 1011, 386, 90), "compound": (570, 485, 720, 737, -8), "sprig": (1070, 298, 1251, 510, 14),
          "sprig2": (1068, 75, 1229, 285, 28)}
# a far LOD's picture: name, where (168 x 168)
FAR = [("hydrangea_blue", 0, 768), ("hydrangea_white", 170, 768), ("hydrangea_pink", 340, 768), ("rose", 510, 768),
       ("lavender", 680, 768), ("coreopsis", 850, 768), ("geranium", 0, 578), ("marigold", 768, 578)]


def rim_off(im, n=3):
    """The pale rim of a cutout goes."""
    im.putalpha(im.getchannel("A").filter(ImageFilter.MinFilter(n)).filter(ImageFilter.GaussianBlur(.6)))
    return im


def load(name, box, n=3):
    return rim_off(Image.open(os.path.join(NEW, name)).convert("RGBA").crop(box), n)


def lit(im, k):
    out = ImageEnhance.Brightness(im.convert("RGB")).enhance(k).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def sized(im, w, h):
    return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")


def biggest(im):
    """Only the piece with the most pixels: a neighbour's corner in the box goes."""
    m = im.getchannel("A").point(lambda v: 255 if v > 90 else 0)
    best, n = None, 0
    for y in range(0, m.height, 6):
        for x in range(0, m.width, 6):
            if m.getpixel((x, y)) == 255:
                ImageDraw.floodfill(m, (x, y), 128)
                part = m.point(lambda v: 255 if v == 128 else 0)
                size = part.histogram()[255]
                if size > n:
                    best, n = part, size
                m = m.point(lambda v: 0 if v == 128 else v)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), best.filter(ImageFilter.MaxFilter(3))))
    return im


def leaves():
    out = {}
    for name, (x0, y0, x1, y1, deg) in LEAVES.items():
        im = biggest(load("leaves.png", (x0 - 2, y0 - 2, x1 + 2, y1 + 2)))
        big = Image.new("RGBA", (im.width * 3, im.height * 3))
        big.paste(im, (im.width, im.height))
        big = big.rotate(deg, Image.BICUBIC)
        out[name] = big.crop(big.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    return out


class Cell:
    def __init__(self, box, seed):
        self.w, self.h = (box[2] - box[0]) * S, (box[3] - box[1]) * S
        self.im, self.r = Image.new("RGBA", (self.w, self.h)), random.Random(seed)

    def stamp(self, im, x, y, deg, h, anchor=.5, k=1.0, flip=None):
        """`im` scaled to height h px, its point `anchor` of the way up at (x, y), turned deg clockwise."""
        if flip if flip is not None else self.r.random() < .5:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = lit(sized(im, im.width * h / im.height, h), k)
        n = int(2 * math.hypot(im.width, im.height)) + 4
        pad = Image.new("RGBA", (n, n))
        pad.paste(im, (n // 2 - im.width // 2, int(n / 2 - im.height * (1 - anchor))))
        pad = pad.rotate(-deg, Image.BICUBIC)
        px, py = int(x - n / 2), int(y - n / 2)
        sx, sy = max(0, -px), max(0, -py)
        ex, ey = min(n, self.w - px), min(n, self.h - py)
        if ex > sx and ey > sy:
            self.im.alpha_composite(pad.crop((sx, sy, ex, ey)), (max(0, px), max(0, py)))


def whole(c, im, share=.92):
    """One bloom filling the cell."""
    k = share * min(c.w / im.width, c.h / im.height)
    im = sized(im, im.width * k, im.height * k)
    c.im.alpha_composite(im, ((c.w - im.width) // 2, (c.h - im.height) // 2))


def bunch(c, kinds, n, size):
    """Leaves growing up and outward from the bottom middle, dark ones behind."""
    for k in range(n):
        q, t = math.sqrt(c.r.random()), c.r.uniform(0, math.tau)
        x, y = c.w * (.5 + .34 * q * math.cos(t)), c.h * (.55 + .34 * q * math.sin(t))
        a = math.degrees(math.atan2(x - c.w / 2, c.h * 1.15 - y)) * 1.5 + c.r.uniform(-28, 28)
        c.stamp(c.r.choice(kinds), x, y, a, c.h * size * c.r.uniform(.85, 1.15), .5, (.62 + .48 * k / n) * c.r.uniform(.94, 1.06))


def lavender(c, im):
    n = 17
    for k in sorted(range(n), key=lambda i: c.r.random()):
        t = (k + .5) / n
        h = c.h * c.r.uniform(.72, .95) * (1 - .14 * abs(2 * t - 1))
        c.stamp(im, c.w * (.43 + .14 * t), c.h * .99, (t - .5) * 50 + c.r.uniform(-3, 3), h, .0, c.r.uniform(.84, 1.06))


def vine(c, kinds, bloom, flowers):
    """A thick mat of leaves, ragged all round, with blooms."""
    n = 150 if c.h == c.w else 210
    for k in range(n):
        x, y = c.w * c.r.uniform(.15, .85), c.h * c.r.uniform(.11, .89)
        c.stamp(c.r.choice(kinds), x, y, c.r.gauss(180, 75), c.w * c.r.uniform(.15, .23), .5, (.5 + .55 * k / n) * c.r.uniform(.9, 1.1))
    for _ in range(flowers):
        c.stamp(bloom, c.w * c.r.uniform(.16, .84), c.h * c.r.uniform(.11, .89), c.r.uniform(0, 360), c.w * c.r.uniform(.17, .23), .5,
                c.r.uniform(.85, 1.05))


def bougainvillea():
    """The JPEG's painted checkerboard (bright, no colour) keyed out."""
    im = Image.open(os.path.join(NEW, BOUGAINVILLEA)).convert("RGB")
    _h, sat, val = im.convert("HSV").split()
    bg = ImageChops.multiply(sat.point(lambda v: 255 if v < 22 else 0), val.point(lambda v: 255 if v > 205 else 0))
    im = im.convert("RGBA")
    im.putalpha(ImageChops.invert(bg).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1)))
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox())


def marigold(c, flower):
    """A pompom: the coreopsis in orange, again and again smaller on top."""
    r, g, b, a = flower.split()
    ring = Image.merge("RGBA", (r, g.point(lambda v: int(v * .66)), b.point(lambda v: int(v * .4)), a))
    for k in range(6):
        c.stamp(ring, c.w / 2, c.h / 2, k * 11, c.h * (.94 - .15 * k), .5, .74 + .07 * k, False)


def main():
    sheet = Image.new("RGBA", (1024 * S, 1024 * S))
    sheet.paste((92, 72, 56, 255), tuple(v * S for v in (960, 0, 1024, 64)))             # bark
    L = leaves()
    pink = load("pink-flower.png", (77, 92, 594, 592), 5)
    yellow = load("coreopsis.png", (66, 36, 699, 670), 5)
    decal = Image.open(os.path.join(PKG, "props", "assets", "garden", "textures", "kids-house_decal.png")).convert("RGBA")

    def kid(x0, y0, x1, y1):
        return decal.crop((x0, decal.height - y1, x1, decal.height - y0))

    def put(box, seed, fn, *a):
        c = Cell(box, seed)
        fn(c, *a)
        sheet.paste(fill(c.im), (box[0] * S, box[1] * S))
    put((0, 0, 192, 192), 1, whole, load("hydrangea.png", (510, 143, 899, 566)))
    put((192, 0, 384, 192), 2, whole, load("hydrangea.png", (48, 141, 450, 562)))
    put((384, 0, 576, 192), 3, whole, load("hydrangea.png", (928, 148, 1335, 562)))
    put((576, 0, 768, 192), 4, whole, pink)
    put((768, 0, 960, 192), 5, whole, yellow)
    put((0, 192, 256, 576), 6, lavender, load("lavendar.png", (345, 94, 657, 959)))
    put((256, 192, 512, 448), 7, bunch, [L["ribbed"], L["serrate"], L["ribbed"], L["long"]], 34, .42)
    put((512, 192, 768, 448), 8, bunch, [L["compound"], L["sprig"], L["sprig2"], L["compound"]], 60, .42)
    put((768, 192, 1024, 576), 9, vine, [L["ovate"], L["long"], L["ovate"], L["serrate"]], pink, 24)
    put((512, 448, 768, 704), 11, vine, [L["ovate"], L["long"], L["ovate"], L["sprig"]], pink, 0)
    b = bougainvillea()
    put((256, 448, 384, 768), 10, lambda c: c.im.alpha_composite(sized(b, c.w * .96, c.h * .97), (int(c.w * .02), int(c.h * .01))))
    put((384, 448, 512, 576), 12, whole, kid(512, 320, 680, 488))
    put((384, 576, 512, 704), 13, marigold, yellow)
    for name, x, y in FAR:
        path = os.path.join(SRC, f"far_{name}.png")
        if os.path.exists(path):
            im = sized(Image.open(path).convert("RGBA"), 168 * S, 168 * S)
            im.putalpha(im.getchannel("A").point(lambda v: min(255, int(v * 1.4))))
            sheet.paste(fill(im), (x * S, y * S))
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
