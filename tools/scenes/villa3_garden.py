"""Villa 3's garden (villa-modern-2), the same kind of garden as Villa 2's (villa2_garden.py): planting beds with stone edges
filled with the Flowers generator's plants (each bed in chunks with LODs), gravel areas, arches, trellises, the back
hedge, boulders, trees. Called by east_villa3_lot.py. Positions in the villa's space (see there for the lot).
"""
import math

import bpy
from mathutils import Vector

import villa2_lot_kit as kit
from villa2_lot_kit import hedge_line, place, tree
import villa2_garden as g2
from villa2_garden import bed, ground_patch, counts, H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL, TULR, TULY, PET, MULCH

# the lot's fences: left from (-13.9, -12.9) to (-21.4, 31.0), back from (-21.4, 31.0) to (19.5, 34.6)
XR, YF = 19.45, -12.85


def xL(y):
    return -13.9 - 0.1709 * (y + 12.9)


def yB(x):
    return 31.0 + 0.0880 * (x + 21.4)


def left_strip(y0, y1, a, b, wob=0.25, step=3.6):
    """A bed along the left fence, a..b metres in from it (y0..y1), as the ring of a wavy band."""
    n = max(2, int((y1 - y0) / step) + 1)
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    out = [(xL(y) + a + wob * math.sin(y * 0.8), y) for y in ys]
    inn = [(xL(y) + b + wob * math.sin(y * 0.6 + 1.0), y) for y in ys]
    return out + inn[::-1]


def right_strip(y0, y1, a, b, wob=0.15, step=3.6):
    n = max(2, int((y1 - y0) / step) + 1)
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    out = [(XR - a + wob * math.sin(y * 0.8), y) for y in ys]
    inn = [(XR - b + wob * math.sin(y * 0.6 + 1.0), y) for y in ys]
    return out + inn[::-1]


def blob(cx, cy, rx, ry, k=10, wob=0.15):
    return [(cx + rx * math.cos(t) * (1 + wob * math.sin(3 * t)), cy + ry * math.sin(t) * (1 + wob * math.cos(2 * t)))
            for t in (i * math.tau / k for i in range(k))]


# trees: (x, y, canopy radius) for the beds to keep clear; the trees themselves are made in trees()
TREES = [(-14.0, -5.0, .6), (16.0, -9.2, .5), (-14.5, 22.5, .7), (13.8, 11.5, .5), (2.0, 23.2, .45), (10.4, 7.6, .4)]
BOULDERS = [(3.6, 22.0, .75, 2), (2.8, 21.6, .5, 5), (xL(6) + .5, 6.0, .6, 3), (-19.5, 24.8, .8, 7), (-18.8, 25.5, .5, 8),
            (15.4, 8.2, .65, 4), (15.0, 23.4, .55, 6), (-2.2, 29.2, .7, 11), (-1.4, 28.9, .5, 12), (-16.0, 11.8, .6, 9)]
TRELLIS_R = [(XR - 1.3, 26.0), (XR - 1.3, 28.6), (XR - 1.3, 31.0)]        # on the right fence's bed


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    avoid = TREES + [(x, y, s * .5) for x, y, s, _k in BOULDERS]
    bed("left", left_strip(-2.0, 14.0, 1.9, 4.5), [ROSE, H_WHITE, LAV, H_PINK, YEL, ROSE, LAV], 11, avoid)
    bed("left-back", left_strip(16.5, 19.8, 1.9, 4.1), [YEL, LAV, ROSE, YEL, H_WHITE], 19, avoid)
    bed("island", blob(-14.5, 22.5, 3.5, 2.3), [LAV, H_BLUE, YEL, ROSE, H_WHITE, LAV], 12, avoid)
    bed("left-front", left_strip(-10.5, -4.0, 1.5, 3.2), [LAV, ROSE, H_PINK, YEL], 13, avoid, n=3)
    bed("lavender", [(-5.0, 29.8), (-4.0, 31.2), (-0.5, 31.55), (3.0, 31.7), (5.5, 31.4), (5.5, 30.0), (3.0, 29.8), (-1.0, 29.7)],
        [LAV, LAV, YEL, LAV, ROSE, LAV, H_PINK], 14, avoid)
    bed("maple", blob(13.8, 11.5, 3.3, 2.1), [H_WHITE, LAV, ROSE, YEL, LAV, H_PINK], 16, avoid)
    bed("firepit-back", [(8.6, 24.9), (8.5, 25.9), (11.0, 26.3), (14.0, 26.2), (15.2, 25.5), (15.1, 24.7), (11.5, 24.6)],
        [H_PINK, LAV, YEL, ROSE], 15, avoid)
    bed("right-front", right_strip(-9.0, 7.0, 1.0, 2.1), [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    bed("right-back", right_strip(24.0, 32.4, 0.6, 2.0), [ROSE, H_PINK, ROSE, LAV], 18,
        avoid + [(x, y + d, .16) for x, y in TRELLIS_R for d in (-.6, -.2, .2, .6)])
    bed("orchard", [(-14.8, 29.3), (-14.0, 30.6), (-11.0, 31.0), (-8.2, 30.9), (-7.4, 29.7), (-9.5, 28.7), (-12.5, 28.6)],
        [YEL, ROSE, LAV], 20, avoid)
    # along the street, behind the hedges
    bed("street-right", [(7.9, YF + 1.35), (13.0, YF + 1.35), (18.4, YF + 1.35), (18.4, YF + 2.1), (13.0, YF + 2.1), (7.9, YF + 2.1)],
        [LAV, YEL, LAV, TULR, TULY], 21, avoid, n=2)
    bed("street-left", [(-13.1, YF + 1.35), (-9.0, YF + 1.35), (-8.5, YF + 2.1), (-13.0, YF + 2.1)], [LAV, ROSE, LAV, TULR], 23,
        avoid, n=2)
    bed("bins", [(-9.0, -10.3), (-8.1, -10.3), (-8.1, -8.3), (-9.0, -8.3)], [H_WHITE, PET], 24, avoid, n=2)
    bed("side-left", [(-8.7, -3.0), (-8.0, -3.0), (-8.0, 9.0), (-8.7, 9.0)], [PET, LAV, PET, YEL], 25, (), n=2)


def gravel():
    """Farm soil since 2026-12-06 (user: like the plantations'), names kept (villa_lot_garden.SOIL)."""
    ground_patch("Beds", "gravel-kitchen-garden", [Vector(p) for p in ((8.1, 25.55), (17.2, 25.55), (17.2, 31.9), (8.1, 31.9))],
                 "C_bed_soil", .012, rise=.03)
    ring = [Vector((-17.4 + 2.0 * math.cos(a), 28.2 + 2.0 * math.sin(a))) for a in (k * math.tau / 28 for k in range(28))]
    ground_patch("Beds", "gravel-arbor", ring, "C_bed_soil", .012, rise=.03)


def arches():
    z = "Arches"
    arch = place(z, "GARDEN", "rose_arch", 7.0, 26.2, 0)
    for o in arch.children_recursive:
        if "Gate" in o.name:
            o.rotation_euler.z = math.radians(96)                  # stands open
    place(z, "GARDEN", "wisteria_arbor", -17.4, 28.2, 48, kit.GROUND + .012)
    place(z, "YARD", "bench_modern", -17.5, 28.3, 48, kit.GROUND + .012)
    for x, y, rot in ((-2.0, yB(-2.0) - 1.1, 0), (2.4, yB(2.4) - 1.1, 0), (14.0, yB(14.0) - 1.1, 0),
                      *((x, y, -86) for x, y in TRELLIS_R)):
        place(z, "GARDEN", "rose_trellis", x, y, rot)


def hedges():
    z = "Hedges"
    xs = (-20.6, -10.4, -0.2, 10.0, 18.6)                     # inside the back fence
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line(z, (a, yB(a) - .8), (b - .05, yB(b) - .8), width=.6, height=1.5, cards=.22, top=1.6, seed=40 + k)
    ys = (-3.0, 7.0, 17.0, 27.0)                            # a low hedge along the right fence behind the garden
    for k, (a, b) in enumerate(zip(ys[1:], ys[2:])):
        hedge_line(z, (XR - .9, a + .05), (XR - .9, b - .05), width=.6, height=1.5, cards=.22, top=1.6, seed=60 + k)


def rocks():
    """The exporter leaves rock- out (stood in Godot, as the trees): the spots."""
    from cs_environment_elements.nature import rocks as R
    kit._into("Rocks (placed in Godot)")
    s = kit.ctx.scene.treegen_rock
    base = dict(rock_type="BOULDER", elongation=1.3, flatness=s.flatness, roughness=s.roughness, facets=s.facets, strata=s.strata,
                surface=s.surface, moss=s.moss, detail=2)
    for x, y, size, seed in BOULDERS:
        R.create_rock(kit.ctx, dict(base, size=size, seed=seed), Vector((x, y, kit.GROUND + MULCH * .5)))


def lights():
    for x, y, r in ((xL(2.0) + 4.6, 2.2, -90), (xL(6.0) + 4.6, 6.4, -90), (xL(10.0) + 4.6, 10.6, -90),               # the left bed
                    (-16.0, 17.0, 0), (-12.0, 18.4, 0), (-8.9, 22.5, 90), (-5.6, 22.5, 90),                         # island, pergola
                    (6.0, 19.9, -90), (1.4, 20.3, 90), (5.2, 29.0, 0),                                              # fire pit, beds
                    (9.0, 24.4, 180), (15.5, 24.4, 180), (16.0, 14.0, -90), (16.0, 4.0, -90), (16.0, -6.0, -90),    # kitchen garden, right bed
                    (-12.0, 28.0, 0), (-15.0, 26.0, 0), (6.2, 28.6, 90), (10.0, 28.9, 180), (-4.4, -10.0, 90)):
        place("Lights", "YARD", "garden_light", x, y, r)


def trees():
    """Left out of the game export (the user stands trees in Godot): here for the picture and the spots."""
    z = "Trees (placed in Godot)"
    tree(z, "MAPLE", -14.0, -5.0, 8.5, 6.5, 3)
    tree(z, "MAPLE_RED", 16.0, -9.2, 5.6, 4.0, 7)
    tree(z, "OAK", -14.5, 22.5, 9.0, 8.0, 5)
    tree(z, "MAPLE_AUTUMN", 13.8, 11.5, 6.8, 4.8, 4)
    tree(z, "MAPLE_RED", 2.0, 23.2, 4.8, 3.6, 8)
    tree(z, "MAPLE", 10.4, 7.6, 4.6, 3.4, 9)
    for k, (x, y) in enumerate(((-13.6, 29.8), (-11.4, 30.2), (-9.2, 30.0), (-7.8, 29.6))):      # the orchard
        tree(z, "MAPLE", x, y, 4.2 + .3 * (k % 2), 3.2, 12 + k)


def build():
    for fn in (gravel, beds, arches, hedges, rocks, lights, trees):
        print("garden:", fn.__name__)
        fn()
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
