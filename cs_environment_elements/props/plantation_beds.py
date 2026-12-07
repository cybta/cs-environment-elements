"""Raised garden beds, after the user's picture of 2026-11-29 (plantation-boxes.jpg): open boxes of warm oak boards
stacked on edge, butt-jointed at the corners round square corner posts, filled with dark soil to 4 cm under the top
and planted in rows: lettuce, chard and kale, marigolds, onions, or a mix (each bed its own crop).

One bed or a kitchen garden: rows x columns of beds with paths between them, and stepping stones down the middle of
each path between columns (as in the picture). Origin: the ground, the middle of the layout; beds run along X.

Also builds the beds inside the gable greenhouse (greenhouse_build).
"""

import random

from mathutils import Vector

from . import plantation_mats as pm
from . import plantation_plants as pp

BOARD_T = 0.04               # board thickness
BOARD_H = 0.15               # boards stacked on edge, about this high each
POST = 0.07                  # square corner posts inside the box
SOIL_DOWN = 0.04             # the soil this far under the top
STONE, STONE_T, STONE_GAP = 0.42, 0.04, 0.22     # stepping stones: square side, thickness, gap between


def bed(K, cx, cy, L, W, H, crop, along_y=False):
    """One bed centred at (cx, cy), L along X (along Y if along_y), W across, H high, planted with `crop`
    ("EMPTY": soil only)."""
    t = BOARD_T
    n = max(1, round(H / BOARD_H))
    bh = H / n
    up = Vector((0, 0, 1))
    u, v = (Vector((0, 1, 0)), Vector((-1, 0, 0))) if along_y else (Vector((1, 0, 0)), Vector((0, 1, 0)))
    c = Vector((cx, cy, 0.0))

    def at(a, b, z=0.0):
        return c + u * a + v * b + up * z

    for k in range(n):
        z = bh * (k + 0.5)
        for s in (-1, 1):                                  # the long sides run the whole length
            K.beam(at(-L / 2, s * (W / 2 - t / 2), z), at(L / 2, s * (W / 2 - t / 2), z), bh - 0.004, t, up)
            K.beam(at(s * (L / 2 - t / 2), -W / 2 + t, z), at(s * (L / 2 - t / 2), W / 2 - t, z), bh - 0.004, t, up)
    for sx in (-1, 1):                                     # corner posts inside
        for sy in (-1, 1):
            p = at(sx * (L / 2 - t - POST / 2), sy * (W / 2 - t - POST / 2))
            K.beam(p, p + up * (H - 0.01), POST, POST, u)
    z = H - SOIL_DOWN
    soil = [at(-L / 2 + t, -W / 2 + t, z), at(L / 2 - t, -W / 2 + t, z), at(L / 2 - t, W / 2 - t, z),
            at(-L / 2 + t, W / 2 - t, z)]
    K.frame.poly(soil, pm.SOIL)
    x0, x1 = min(p.x for p in soil), max(p.x for p in soil)
    y0, y1 = min(p.y for p in soil), max(p.y for p in soil)
    if crop == "EMPTY":
        return
    m = 0.06
    h = pp.plant_bed(K.plants, K.prng, x0 + m, y0 + m, x1 - m, y1 - m, z, crop)
    leaf = {"LETTUCE": pm.LEAF_LIGHT, "GREENS": pm.LEAF, "FLOWERS": pm.LEAF_DARK, "ONIONS": pm.LEAF}[crop]
    pp.canopy(K.far, K.prng, x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, z, h * 0.8, leaf)


def crops_for(crop, count, seed):
    """One crop per bed: the chosen one, or for "MIXED" a different one from the bed before."""
    if crop != "MIXED":
        return [crop] * count
    rng = random.Random(seed * 101 + 3)
    out = []
    for _ in range(count):
        out.append(rng.choice([c for c in pp.CROPS if not out or c != out[-1]]))
    return out


def stones(K, x, y0, y1, rng):
    """Square stepping stones down a path along Y at x, from y0 to y1, each turned a little."""
    pitch = STONE + STONE_GAP
    n = max(1, int((y1 - y0 + STONE_GAP) / pitch))
    start = (y0 + y1) / 2 - (n - 1) * pitch / 2
    for k in range(n):
        a = rng.uniform(-0.08, 0.08)
        K.box((x, start + k * pitch, STONE_T / 2 - 0.01), Vector((1, a, 0)), Vector((-a, 1, 0)), STONE, STONE,
              STONE_T, pm.STONE)


def build(g):
    """Raised beds from the panel's settings (props/plantation.py) -> (Kit, summary)."""
    from .plantation_frame import Kit
    K = Kit(seed=g.seed)
    K.old_wood = g.bed_wood == "OLD"
    L, W, H = g.bed_length, g.bed_width, g.bed_height
    rows, cols = g.bed_rows, g.bed_cols
    pitch_x, pitch_y = L + g.bed_gap_cols, W + g.bed_gap_rows
    crops = crops_for(g.crop, rows * cols, g.seed)
    k = 0
    for c in range(cols):
        for r in range(rows):
            cx = (c - (cols - 1) / 2) * pitch_x
            cy = ((rows - 1) / 2 - r) * pitch_y            # the first row at the back (+Y)
            bed(K, cx, cy, L, W, H, crops[k])
            k += 1
    if g.bed_stones and cols > 1 and g.bed_gap_cols >= STONE + 0.1:
        rng = random.Random(g.seed + 17)
        span = rows * W + (rows - 1) * g.bed_gap_rows
        for c in range(cols - 1):
            stones(K, (c + 0.5 - (cols - 1) / 2) * pitch_x, -span / 2, span / 2, rng)
    total_x, total_y = cols * L + (cols - 1) * g.bed_gap_cols, rows * W + (rows - 1) * g.bed_gap_rows
    n = rows * cols
    what = f"{n} beds" if n > 1 else "1 bed"
    return K, f"{what} of {L:.2f} x {W:.2f} m, {H * 100:.0f} cm high, {total_x:.2f} x {total_y:.2f} m in all"
