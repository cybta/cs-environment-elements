"""East house 7's planting (called by east_house7_lot.py): beds along the fences and the paths, clipped shrubs, hedges, trees,
boulders, garden lights. House space, metres, front to -Y; the lot is the house's fence outline (Fence Outline.House7) in it:
front y about -10.4, left (-11.8, -10.57) -> (-9.45, 17.88), right (17.34, -11.63) -> (21.57, 16.56), back (-9.45, 17.88) -> (21.57, 16.56).
"""
import villa_lot_garden as lg
from villa_lot_garden import Lot, blob
from villa2_lot_kit import gen, hedge_line
from villa2_garden import bed, counts, H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL, TULR, TULY, PET

LOT = Lot((-10.6, -0.035), ((-11.8, -10.57), (-9.45, 17.88)), ((17.34, -11.63), (21.57, 16.56)), ((-9.45, 17.88), (21.57, 16.56)))
YF = LOT.yF(0)
XL, XR, YB = LOT.xL, LOT.xR, LOT.yB

# (species, x, y, height, canopy, seed); the bed code keeps clear of them
TREES = [("MAPLE", -9.4, -7.2, 7.5, 5.5, 3), ("MAPLE_RED", 15.2, -7.8, 5.6, 4.0, 7), ("OAK", -9.2, 5.5, 8.5, 7.0, 5),
         ("OAK", 18.6, 9.0, 8.0, 6.5, 9), ("PINE", -8.6, 14.0, 8.0, 4.0, 4), ("MAPLE", 6.2, 15.0, 5.5, 4.2, 8),
         ("MAPLE_AUTUMN", 8.4, -8.0, 4.8, 3.6, 6)]
ORCHARD = [(-1.5, 15.0), (1.3, 15.2), (4.0, 15.3)]
BOULDERS = [(-8.8, 9.2, .7, 2), (-8.1, 9.6, .5, 5), (17.2, 15.0, .7, 3), (19.0, 1.8, .6, 7), (9.8, 15.2, .55, 8)]


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    avoid = [(x, y, c * .12) for _s, x, y, _h, c, _k in TREES] + [(x, y, s * .5) for x, y, s, _k in BOULDERS]
    bed("left-front", LOT.strip("L", -9.5, -4.5, 0.8, 2.4), [LAV, ROSE, H_PINK, YEL], 13, avoid, n=3)
    bed("left", LOT.strip("L", 0.0, 12.0, 0.8, 2.6), [ROSE, H_WHITE, LAV, H_PINK, YEL, LAV], 11, avoid)
    bed("right", LOT.strip("R", -2.0, 8.0, 0.8, 2.0), [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    bed("right-back", LOT.strip("R", 9.0, 14.6, 0.8, 2.0), [ROSE, H_PINK, ROSE, LAV], 18, avoid)
    bed("island", blob(-3.0, 10.6, 1.9, 1.5), [LAV, H_BLUE, YEL, ROSE, H_WHITE, LAV], 12, avoid)
    bed("firepit-back", [(-.6, 15.1), (-.5, 16.2), (3.2, 16.4), (7.0, 16.1), (7.2, 15.3), (3.0, 14.9)], [H_PINK, LAV, YEL, ROSE], 15, avoid)
    bed("front-left", [(-8.0, -9.4), (-4.2, -9.4), (-4.2, -8.0), (-8.0, -8.0)], [LAV, YEL, LAV, TULR, TULY], 21, avoid, n=2)
    bed("front-right", [(4.2, -9.6), (7.4, -9.6), (7.4, -8.4), (4.2, -8.4)], [H_WHITE, LAV, TULY, PET], 22, avoid, n=2)
    bed("front-door", [(3.4, -8.4), (5.9, -8.4), (5.9, -5.6), (3.4, -5.6)], [H_BLUE, H_BLUE, PET, LAV], 23, avoid, n=2)
    bed("front-wall", [(-5.6, -5.2), (-3.4, -5.2), (-3.4, -4.6), (-5.6, -4.6)], [LAV, ROSE, LAV], 24, avoid, n=1)
    bed("terrace-edge", [(9.2, 3.8), (10.0, 3.8), (10.0, 9.2), (9.2, 9.2)], [LAV, YEL, ROSE], 25, avoid, n=1)
    bed("bins", [(-9.6, -9.6), (-9.0, -9.6), (-9.0, -8.4), (-9.6, -8.4)], [PET, H_WHITE], 26, avoid, n=1)
    bed("front-right-far", [(10.0, -9.6), (15.0, -9.6), (15.0, -8.5), (10.0, -8.5)], [LAV, YEL, LAV, H_PINK], 27, avoid, n=2)


def hedges():
    low = dict(width=.5, height=.75, cards=.5, top=2.0)
    hedge_line("Hedges", (-11.0, YF + .95), (-2.7, YF + .95), seed=3, **low)       # inside the street fence, either side of the gates
    hedge_line("Hedges", (3.6, YF + .95), (8.2, YF + .95), seed=4, **low)
    hedge_line("Hedges", (9.2, YF + .95), (16.6, YF + .95), seed=5, **low)
    tall = dict(width=.6, height=1.5, cards=.22, top=1.6)                           # inside the back fence
    xs = (-8.6, 0.0, 8.0, 14.0, 20.0)
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line("Hedges", (a, YB(a) - .8), (b - .05, YB(b) - .8), seed=40 + k, **tall)


def shrubs():
    """Clipped balls and cypresses in loose groups (Nature > Bushes > Shrub), the way Villas 3 and 5 have them."""
    z = "Shrubs"
    for k, (x, y, w, h) in enumerate(((-7.6, -6.2, .9, .8), (-6.3, -6.5, .7, .65), (-5.2, -6.0, .8, .7), (6.9, -6.3, .9, .8),
                                      (-10.0, 2.4, 1.0, .9), (-10.3, 8.0, .9, .8), (18.4, 3.6, 1.0, .9), (18.9, -3.0, .9, .8))):
        gen(z, "shrub", x, y, k * 47 % 360, kind="ROUND", width=w, height=h, leaf=6.0, light=k % 3 == 0, seed=10 + k)
    for k, (x, y) in enumerate(((-4.6, -8.8), (-3.2, -8.9), (4.0, -4.9), (5.0, -6.6))):          # flanking the gate and the walk
        gen(z, "shrub", x, y, k * 61 % 360, kind="CYPRESS", width=.55, height=1.6, leaf=6.0, seed=30 + k)
    for k, x in enumerate((-8.0, -5.8, -3.6, -1.4)):                                         # a cypress row in front of the back hedge
        gen(z, "shrub", x, YB(x) - 1.7, k * 61 % 360, kind="CYPRESS", width=.8, height=2.4, leaf=6.0, seed=40 + k)


def build():
    lg.gravel([("kitchen-garden", [(9.0, 12.1), (19.0, 12.1), (19.0, 15.6), (9.0, 15.6)]),
               ])
    beds()
    hedges()
    shrubs()
    lg.rocks(BOULDERS)
    lg.lights([(-8.0, -9.8, 0), (-3.0, -4.9, 0), (3.5, -9.0, 90), (-2.9, -9.0, 90), (-6.3, -4.0, 90), (-6.3, 1.0, 90),
               (-6.3, 6.0, 90), (-6.3, 10.0, 90), (-4.0, 8.6, 180), (2.4, 8.2, 180), (7.4, 8.2, 180), (9.7, 2.0, -90), (9.7, 6.0, -90),
               (11.6, 9.8, -90), (16.4, 9.8, 90), (10.4, 12.2, 0), (-2.0, 9.2, 0), (3.5, 13.8, 180), (12.0, -6.0, 0), (6.2, -6.2, 0)])
    lg.trees([(sp, x, y, h, c, seed) for sp, x, y, h, c, seed in TREES], ORCHARD)
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
