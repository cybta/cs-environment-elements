"""Villa 5's garden (villa-mediterranean-2; user, 2026-12-02: "less exotic, more green trees focused than flowers", references in
Desktop/ref/villas yards: big trees round the edge, hedge borders, lawns, curving stone paths, clipped shrubs, a cypress row,
an orchard): trees, hedges, cypresses and clipped shrubs (nature/shrubs.py) instead of flower beds; three small beds only.
Called by east_villa5_lot.py. Villa space, metres.
"""
import math
import random

from mathutils import Vector

import villa_lot_garden as lg
from villa_lot_garden import Lot
from villa2_lot_kit import gen, hedge_line
from villa2_garden import bed, counts, H_WHITE, LAV, ROSE

# the lot: front y -22.65, left (-15.2, -22.4) -> (-20, 26.3), right (14.2, -21) -> (22.8, 25.4), back (-20, 26.3) -> (22.8, 25.4)
LOT = Lot((-22.65, 0.0), ((-15.2, -22.4), (-20.0, 26.3)), ((14.2, -21.0), (22.8, 25.4)), ((-20.0, 26.3), (22.8, 25.4)))
YF = -22.65

# paths (their middle lines), for the shrubs to keep off them and for the lights
PATHS = {
    "entrance": [(-2.94, -22.0), (-2.7, -19.8), (-1.6, -18.2), (-0.2, -17.2)],
    "left": [(-3.6, -19.0), (-7.5, -17.0), (-10.5, -13.5), (-12.6, -9.0), (-13.2, -3.0), (-13.0, 3.0), (-12.6, 9.0), (-11.9, 12.6)],
    "right": [(11.0, -13.2), (11.9, -8.0), (12.2, -2.0), (12.4, 4.0), (12.0, 9.0), (12.0, 13.0), (11.4, 17.0), (11.6, 21.5)],
}
# rectangles (x0, y0, x1, y1) and circles (x, y, r) where nothing grows: house + patio, pool + decks, drive, play, kitchen garden
BLOCK = [(-12.0, -12.2, 12.0, 14.2), (-9.4, 13.8, 9.4, 20.8), (4.4, -22.9, 11.0, -12.8), (12.6, -9.0, 18.0, 1.4),
         (13.0, 2.5, 19.0, 13.8), (-3.4, 22.0, 3.4, 26.5)]
ROUND_BLOCK = [(-12.6, 20.6, 3.6)]

# the trees: species, x, y, height, canopy, seed
BIG = [("OAK", -13.0, -18.5, 6.5, 5.5, 5), ("PINE", -14.2, -8.5, 7.5, 4.5, 6), ("OAK", -14.8, 3.0, 6.5, 5.5, 7),
       ("PINE", -15.6, 14.5, 7.5, 4.5, 8), ("PINE", -17.0, 23.2, 7.5, 4.5, 9), ("OAK", -4.0, 24.2, 6.5, 5.0, 10),
       ("PINE", 4.0, 24.2, 7.0, 4.5, 11), ("OAK", 19.5, 22.5, 6.5, 5.5, 12), ("OAK", 14.2, -17.0, 7.0, 5.8, 13),
       ("OAK", -9.2, -19.6, 6.0, 5.0, 14), ("OAK", 2.2, -19.6, 4.5, 3.8, 15), ("PINE", 17.0, -9.5, 7.0, 4.2, 16),
       ("OAK", 19.0, 15.5, 6.5, 5.5, 17)]
ORCHARD = [(x, y) for y in (16.0, 19.8, 23.6) for x in (14.0, 17.6)]


def blocked(x, y, r=0.0):
    if any(a - r < x < c + r and b - r < y < d + r for a, b, c, d in BLOCK):
        return True
    if any(math.hypot(x - cx, y - cy) < cr + r for cx, cy, cr in ROUND_BLOCK):
        return True
    for _s, tx, ty, _h, cw, _sd in BIG:
        if math.hypot(x - tx, y - ty) < cw * 0.28 + r:
            return True
    for tx, ty in ORCHARD:
        if math.hypot(x - tx, y - ty) < 1.1 + r:
            return True
    for pts in PATHS.values():
        for a, b in zip(pts, pts[1:]):
            d = Vector((b[0] - a[0], b[1] - a[1]))
            t = max(0.0, min(1.0, (Vector((x - a[0], y - a[1])).dot(d)) / d.length_squared))
            if math.hypot(x - a[0] - d.x * t, y - a[1] - d.y * t) < 1.2 + r:
                return True
    return False


def shrub(x, y, w, light=False, seed=1, kind="ROUND", h=None):
    h = h or (w * 0.85 if kind == "ROUND" else w * 4.2)
    gen("Shrubs", "shrub", x, y, (seed * 53) % 360, kind=kind, width=round(w, 2), height=round(h, 2), leaf=6.0, light=light, seed=seed)


def borders():
    """Clipped shrubs along the fences (2.4 m in), in loose groups, and a few round each big tree."""
    rng = random.Random(5)
    n = 0
    lines = [[(LOT.xL(y) + 2.4, y) for y in range(-19, 23, 2)],
             [(LOT.xR(y) - 2.4, y) for y in range(-16, 22, 2)],
             [(x, LOT.yB(x) - 2.6) for x in range(-17, 21, 2)]]
    for pts in lines:
        for x, y in pts:
            if rng.random() < 0.25 or blocked(x, y, 0.5):
                continue
            n += 1
            shrub(x + rng.uniform(-.5, .5), y + rng.uniform(-.5, .5), rng.uniform(.65, 1.2), rng.random() < .35, n)
    for _s, tx, ty, _h, cw, _sd in BIG:                        # a few round the trunks
        for k in range(rng.choice((2, 3))):
            a = rng.uniform(0, math.tau)
            x, y = tx + math.cos(a) * cw * 0.34, ty + math.sin(a) * cw * 0.34
            if not blocked(x, y, 0.4) and LOT.xL(y) + 1.2 < x < LOT.xR(y) - 1.2:
                n += 1
                shrub(x, y, rng.uniform(.6, 1.0), rng.random() < .4, n)
    print("   %d clipped shrubs" % n)


def cypresses():
    z = "Shrubs"
    spots = [(x, LOT.yB(x) - 1.9) for x in (-12.0, -7.0, -2.0, 3.0, 8.0, 13.0, 18.0)]
    spots += [(-4.3, -21.4), (-1.6, -21.4), (4.6, -21.5), (9.8, -21.5)]                  # flanking the door and the gate
    for k, (x, y) in enumerate(spots):
        h = 5.0 + 0.5 * (k % 3) if y > 0 else 4.2
        shrub(x, y, 0.55 * h / 4.2 if y > 0 else 0.9, False, 100 + k, "CYPRESS", h)


def hedges():
    low = dict(width=0.5, height=0.8, cards=0.5, top=2.0)
    for k, (a, b) in enumerate((((-14.0, -21.8), (-5.5, -21.8)), ((0.2, -21.8), (3.8, -21.8)), ((10.6, -21.8), (13.4, -21.3)))):
        hedge_line("Hedges", a, b, seed=3 + k, **low)
    tall = dict(width=0.6, height=1.6, cards=0.25, top=1.6)
    ys = (-18.0, -8.0, 2.0, 12.0, 22.0)
    for k, (a, b) in enumerate(zip(ys, ys[1:])):                # the left and the right fence
        hedge_line("Hedges", (LOT.xL(a) + 0.8, a), (LOT.xL(b) + 0.8, b - 0.05), seed=20 + k, **tall)
        hedge_line("Hedges", (LOT.xR(a) - 0.8, a), (LOT.xR(b) - 0.8, b - 0.05), seed=30 + k, **tall)
    xs = (-19.0, -9.0, 1.0, 11.0, 22.0)
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line("Hedges", (a, LOT.yB(a) - 0.8), (b - 0.05, LOT.yB(b) - 0.8), seed=40 + k, **tall)


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    bed("entrance-right", [(0.9, -20.0), (2.6, -20.4), (2.8, -18.6), (1.2, -18.3)], [LAV, ROSE, LAV], 22, (), n=2)
    bed("pool", [(-9.6, 22.2), (-7.2, 22.8), (-6.0, 21.7), (-7.0, 21.0), (-9.0, 21.2)], [LAV, H_WHITE], 23, (), n=2)


def lights():
    """Garden lights every few metres along the three paths, alternate sides."""
    spots = []
    for name, step in (("entrance", 4.5), ("left", 6.0), ("right", 6.0)):
        pts, walked, k = PATHS[name], 0.0, 0
        for a, b in zip(pts, pts[1:]):
            d = Vector((b[0] - a[0], b[1] - a[1]))
            n = d.normalized()
            while walked < d.length:
                p = Vector(a) + n * walked
                side = 1 if k % 2 == 0 else -1
                spots.append((p.x - n.y * 1.05 * side, p.y + n.x * 1.05 * side, math.degrees(math.atan2(n.x * side, n.y * side)) % 360))
                walked += step
                k += 1
            walked -= d.length
    lg.lights(spots)


def build():
    lg.gravel([("drive", [(5.2, -22.3), (9.2, -22.3), (10.8, -19.0), (10.8, -13.0), (4.6, -13.0), (4.6, -19.0)])])
    beds()
    hedges()
    cypresses()
    borders()
    lights()
    lg.trees([(sp, x, y, h, c, sd) for sp, x, y, h, c, sd in BIG], [(x, y) for x, y in ORCHARD])
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
