"""The old wooden bridge's far deck texture (LOD2 / LOD3), from the fence's plank sheet.

Up close the deck is separate boards cut from core/assets/old-fence/fence.png. Far away (bridge_wood's
deck proxy) it is one slab, so it needs a picture of the whole deck: the sheet's 12 planks, cropped to the
stretch where every plank is solid, with the transparent gaps between them filled in dark (the shadow
under the boards). Opaque JPEG, no alpha: glTF / Godot show it as it is.

    python tools/make_bridge_textures.py
-> core/assets/neighborhood/bridge_deck_wood_diff.jpg  (1024 x 1024; U across the deck, V = 12 boards)
"""

import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "old-fence", "fence.png")
OUT = os.path.join(ROOT, "cs_environment_elements", "core", "assets", "neighborhood", "bridge_deck_wood_diff.jpg")

ROWS = (2, 1969)            # the 12 planks (fence_geom._STRIPS_PX: rows 2-1949) + one gap below the last,
                            # so the picture tiles along the deck (rows past the sheet are transparent -> gap)
COLS = (250, 2330)          # every plank is solid between these columns
GAP = (38, 31, 25)          # the dark under the boards (sRGB)
SIZE = 1024


def main():
    im = Image.open(SRC).convert("RGBA").crop((COLS[0], ROWS[0], COLS[1], ROWS[1] + 1))
    back = Image.new("RGBA", im.size, GAP + (255,))
    back.alpha_composite(im)
    back.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS).save(OUT, quality=90)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
