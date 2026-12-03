"""Villa 4's garden (villa-modern-1): the pool sits beside the house, so the garden is in the back yard. Called by
east_villa4_lot.py."""
import math

from mathutils import Vector

import villa_lot_garden as lg
from villa_lot_garden import Lot, blob
from villa2_lot_kit import hedge_line
from villa2_garden import bed, counts, H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL, TULR, TULY, PET

# the lot: front y -12.58, left (-10.4, -12) -> (-17, 34.9), right (18.6, -12) -> (20.8, 37), back (-17, 34.9) -> (20.8, 37)
LOT = Lot((-12.58, 0.0), ((-10.4, -12.0), (-17.0, 34.9)), ((18.6, -12.0), (20.8, 37.0)), ((-17.0, 34.9), (20.8, 37.0)))
YF = LOT.yF(0)
XR = LOT.xR

TREES = [(-8.9, -8.6, .6), (16.0, -9.5, .5), (-11.0, 8.0, .6), (16.0, 9.0, .5), (3.8, 17.0, .45), (-3.6, 18.5, .4)]
BOULDERS = [(4.0, 22.5, .75, 2), (3.2, 22.1, .5, 5), (-12.6, 12.0, .6, 3), (-14.4, 25.6, .8, 7), (-14.0, 26.4, .5, 8),
            (17.0, 20.5, .6, 9), (12.6, 23.6, .55, 6), (-1.0, 31.0, .7, 11), (-0.2, 30.6, .5, 12)]
TRELLIS_R = [(XR(y) - 1.3, y) for y in (26.0, 28.6, 31.0)]


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    avoid = TREES + [(x, y, s * .5) for x, y, s, _k in BOULDERS]
    bed("left-front", LOT.strip("L", -9.5, -1.5, 0.9, 2.3), [LAV, ROSE, H_PINK, YEL], 13, avoid, n=3)
    bed("left", LOT.strip("L", 7.0, 17.0, 1.2, 3.2), [ROSE, H_WHITE, LAV, H_PINK, YEL, ROSE, LAV], 11, avoid)
    bed("island", blob(-12.8, 24.0, 1.8, 1.8), [LAV, H_BLUE, YEL, ROSE, H_WHITE, LAV], 12, avoid)
    bed("pool-back", [(7.8, 9.3), (9.5, 9.9), (11.5, 10.1), (13.5, 9.8), (14.2, 9.1), (13.0, 8.7), (10.5, 8.6), (8.6, 8.7)],
        [H_PINK, LAV, YEL, ROSE, H_WHITE], 14, avoid)
    bed("firepit-back", [(6.3, 24.6), (6.2, 25.5), (9.0, 25.9), (11.7, 25.6), (12.1, 24.8), (9.0, 24.4)], [H_PINK, LAV, YEL, ROSE], 15, avoid)
    bed("right-mid", LOT.strip("R", 11.0, 20.0, 0.9, 2.0), [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    bed("right-back", LOT.strip("R", 24.0, 32.6, 0.6, 1.9), [ROSE, H_PINK, ROSE, LAV], 18,
        avoid + [(x, y + d, .16) for x, y in TRELLIS_R for d in (-.6, -.2, .2, .6)])
    bed("orchard", [(-10.4, 30.4), (-9.6, 31.7), (-6.4, 31.9), (-3.6, 31.9), (-2.6, 30.7), (-4.4, 29.6), (-8.0, 29.5)],
        [YEL, ROSE, LAV], 20, avoid)
    bed("street-right", [(7.9, YF + 1.35), (13.0, YF + 1.35), (18.0, YF + 1.35), (18.0, YF + 2.1), (13.0, YF + 2.1), (7.9, YF + 2.1)],
        [LAV, YEL, LAV, TULR, TULY], 21, avoid, n=2)
    bed("street-left", [(-9.7, YF + 1.35), (-8.2, YF + 1.35), (-8.2, YF + 2.1), (-9.7, YF + 2.1)], [LAV, ROSE, TULR], 23, avoid, n=1)
    bed("bins", [(8.1, -11.0), (9.0, -11.0), (9.0, -8.4), (8.1, -8.4)], [H_WHITE, PET], 24, avoid, n=2)


def hedges():
    xs = (-16.4, -6.4, 3.6, 13.6, 20.2)                        # inside the back fence
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line("Hedges", (a, LOT.yB(a) - .8), (b - .05, LOT.yB(b) - .8), width=.6, height=1.5, cards=.22, top=1.6, seed=40 + k)


def build():
    lg.gravel([("kitchen-garden", [(1.0, 26.2), (16.0, 26.2), (16.0, 33.0), (1.0, 33.0)]),
               ("arbor", lg.disk(-13.0, 28.4, 2.0))])
    beds()
    lg.arches((0.0, 26.2), (-13.2, 28.4, 48),
              [(-2.0, LOT.yB(-2.0) - 1.1, 0), (8.0, LOT.yB(8.0) - 1.1, 0), (14.5, LOT.yB(14.5) - 1.1, 0), *((x, y, -86) for x, y in TRELLIS_R)])
    hedges()
    lg.rocks(BOULDERS)
    lg.lights([(-7.85, -9.4, 90), (-7.85, -5.2, 90), (-7.85, 1.2, 90), (-7.85, 6.2, 90), (-7.85, 11.5, 90), (-7.85, 14.5, 90),
               (-7.85, 18.4, 90), (-5.6, 20.3, 90), (-9.0, 20.3, -90), (0.85, 12.0, -90), (0.85, 17.0, -90), (-0.85, 19.0, 90),
               (0.85, 23.0, -90), (17.6, -3.0, -90), (17.6, 2.0, -90), (17.6, 6.0, -90), (8.5, 6.6, 180), (13.0, 6.6, 180),
               (12.0, 11.5, 0), (7.0, 19.0, 90), (11.0, 25.0, 180), (-2.2, 27.8, 0), (-6.0, 27.8, 0), (-10.0, 28.0, 0),
               (-12.5, 25.0, 90), (3.2, 28.2, 180), (-3.0, -10.0, 90), (6.6, -12.0, 0)])
    lg.trees([("MAPLE", -8.9, -8.6, 8.5, 6.5, 3), ("MAPLE_RED", 16.0, -9.5, 5.6, 4.0, 7), ("MAPLE", -11.0, 8.0, 7.5, 5.5, 5),
              ("MAPLE_AUTUMN", 16.0, 9.0, 6.8, 4.8, 4), ("MAPLE_RED", 3.8, 17.0, 4.8, 3.6, 8), ("MAPLE", -3.6, 18.5, 4.6, 3.4, 9)],
             [(-9.8, 31.6), (-7.2, 31.9), (-4.6, 32.0), (-2.0, 32.2)])
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
