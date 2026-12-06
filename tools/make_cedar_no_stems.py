"""Make the cedar foliage card without its woody stem and twigs:
cs_environment_elements/nature/textures/Lebanese-Cedar.png  ->  Lebanese-Cedar-no-stems.png

The photo is a whole sprig, wood included, so every foliage card used to draw a brown
stem and side twigs over the 3D branches. The wood is brown (hue under ~50 deg) and the
needles are green, so the wood is keyed out by hue:
  - an opening (erode, then grow back) drops the brown specks inside the needle pads,
    which read as needle detail, and keeps the stem and twigs,
  - the mask then grows into the olive-brown anti-aliased edge so no brown outline is left,
  - near the removed wood, tiny islands of needles left floating are removed too,
  - removed pixels get alpha 0 and a needle-green colour, so mipmaps do not bleed brown.

Headless:  blender -b --factory-startup --python make_cedar_no_stems.py
"""

import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(os.path.dirname(HERE), "cs_environment_elements", "nature", "textures")
SOURCE = os.path.join(FOLDER, "Lebanese-Cedar.png")
TARGET = os.path.join(FOLDER, "Lebanese-Cedar-no-stems.png")

WOOD_HUE = 50.0         # below this hue (degrees) a visible pixel is wood
EDGE_HUE = 62.0         # the grown edge may take pixels up to this hue
SPECK_RADIUS = 2        # wood thinner than about 2 * radius + 1 px is left alone
EDGE_GROW = 2           # px the mask grows into the brownish edge
CHIP_ZONE = 10          # px around the wood where floating chips are looked for
CHIP_WINDOW = 15        # px square; a pixel with less than CHIP_FILL of it opaque is a chip
CHIP_FILL = 0.12


def _shifts(mask, radius, combine):
    out = mask.copy()
    padded = np.pad(mask, radius, constant_values=combine is np.logical_and)
    h, w = mask.shape
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy <= radius * radius:
                out = combine(out, padded[radius + dy:radius + dy + h, radius + dx:radius + dx + w])
    return out


def erode(mask, radius):
    return _shifts(mask, radius, np.logical_and)


def dilate(mask, radius):
    return _shifts(mask, radius, np.logical_or)


def box_mean(mask, size):
    """Share of each pixel's size x size neighbourhood that is set."""
    half = size // 2
    padded = np.pad(mask.astype(np.float32), half + 1)
    total = padded.cumsum(0).cumsum(1)
    h, w = mask.shape
    s = size
    window = (total[s:s + h, s:s + w] - total[:h, s:s + w] - total[s:s + h, :w] + total[:h, :w])
    return window / (s * s)


def hue(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    high, low = rgb.max(-1), rgb.min(-1)
    spread = high - low + 1e-6
    h = np.where(high == r, ((g - b) / spread) % 6,
                 np.where(high == g, (b - r) / spread + 2, (r - g) / spread + 4))
    return h * 60.0


def main():
    image = bpy.data.images.load(SOURCE)
    width, height = image.size
    px = np.empty(width * height * 4, np.float32)
    image.pixels.foreach_get(px)
    px = px.reshape(height, width, 4)
    rgb, alpha = px[..., :3], px[..., 3]
    visible = alpha > 0.5
    h = hue(rgb)

    wood = visible & (h < WOOD_HUE)
    wood = dilate(erode(wood, SPECK_RADIUS), SPECK_RADIUS) & wood
    wood |= dilate(wood, EDGE_GROW) & visible & (h < EDGE_HUE)

    kept = visible & ~wood
    wood |= kept & dilate(wood, CHIP_ZONE) & (box_mean(kept, CHIP_WINDOW) < CHIP_FILL)

    needles = visible & ~wood & (h >= 65.0) & (h < 120.0)
    px[wood, :3] = np.median(rgb[needles], axis=0)
    px[wood, 3] = 0.0
    print("removed %d of %d visible pixels" % (wood.sum(), visible.sum()))

    out = bpy.data.images.new("cedar_no_stems", width, height, alpha=True)
    out.pixels.foreach_set(px.ravel())
    out.filepath_raw = TARGET
    out.file_format = "PNG"
    out.save()
    print("wrote", TARGET)


main()
