"""Villa 6's garden (villa-gable-2-001): Villa 2's (villa2_garden.py) fitted to its narrower lot. Called by east_villa6_lot.py."""
import villa_lot_garden as lg
import villa2_garden as g2
from villa_lot_garden import Lot, blob
from villa2_garden import bed, counts, H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL, TULR, TULY, PET, HIB

LOT = Lot((-12.2, 0.02), ((-20.0, -11.7), (-25.4, 35.2)), ((9.3, -11.8), (12.2, 32.6)), ((-25.4, 35.2), (12.2, 32.6)))
yF = LOT.yF

TREES = [(-17.2, -6.2, .6), (8.2, -8.6, .5), (-17.5, 21.5, .7), (-1.8, 21.0, .45), (7.9, 11.5, .5), (8.4, 3.6, .4)]
BOULDERS = [(-.2, 18.5, .75, 2), (-1.0, 18.2, .5, 5), (-22.0, 24.2, .8, 7), (-22.2, 23.3, .5, 8), (-22.5, 20.0, .6, 9),
            (7.6, 9.5, .65, 4), (8.8, 22.5, .55, 6), (-3.8, 31.0, .7, 11), (-3.0, 30.6, .5, 12)]
TRELLIS_R = [(LOT.xR(y) - 1.2, y) for y in (25.0, 27.6, 30.2)]


def beds():
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    avoid = TREES + [(x, y, s * .5) for x, y, s, _k in BOULDERS]
    bed("left-front", LOT.strip("L", -9.0, -2.5, 1.6, 3.4), [LAV, ROSE, H_PINK, YEL], 13, avoid, n=3)
    bed("left-back", LOT.strip("L", 14.0, 18.8, 1.9, 4.1), [YEL, LAV, ROSE, YEL, H_WHITE], 19, avoid)
    bed("island", blob(-17.5, 21.5, 3.2, 2.2), [LAV, H_BLUE, YEL, ROSE, H_WHITE, LAV], 12, avoid)
    bed("lavender", [(-13.2, 23.7), (-12.4, 25.2), (-9.2, 25.8), (-6.2, 25.9), (-3.7, 25.6), (-3.5, 24.2), (-6.0, 23.8), (-9.2, 23.6), (-11.4, 23.5)],
        [LAV, LAV, YEL, LAV, ROSE, LAV, H_PINK], 13, avoid)
    bed("firepit-back", [(4.2, 21.3), (4.1, 22.4), (6.5, 22.8), (9.0, 22.7), (9.9, 22.1), (9.8, 21.3), (7.0, 21.1)],
        [H_PINK, LAV, YEL, ROSE], 14, avoid)
    bed("right-front", LOT.strip("R", -9.0, 6.0, 0.9, 2.0), [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    bed("right-back", LOT.strip("R", 24.0, 32.0, 0.6, 1.9), [ROSE, H_PINK, ROSE, LAV], 18,
        avoid + [(x, y + d, .16) for x, y in TRELLIS_R for d in (-.6, -.2, .2, .6)])
    bed("orchard", [(-5.4, 30.4), (-4.6, 31.7), (-2.4, 31.8), (-1.2, 30.6), (-2.2, 29.4), (-4.4, 29.4)], [YEL, ROSE, LAV], 20, avoid)
    bed("street-right", [(1.9, yF(1.9) + 1.35), (5.0, yF(5.0) + 1.35), (8.6, yF(8.6) + 1.35), (8.6, yF(8.6) + 2.1),
                         (5.0, yF(5.0) + 2.1), (1.9, yF(1.9) + 2.1)], [LAV, YEL, LAV, TULR, TULY], 21, avoid, n=2)
    bed("street-middle", [(-4.5, -11.08), (-1.45, -11.2), (-1.45, -9.9), (-4.5, -9.9)], [H_WHITE, LAV, TULY], 22, avoid, n=1)
    bed("street-left", [(-19.0, yF(-19.0) + 1.35), (-16.0, yF(-16.0) + 1.35), (-13.2, yF(-13.2) + 1.35), (-13.3, yF(-13.3) + 2.1),
                        (-16.0, yF(-16.0) + 2.1), (-19.0, yF(-19.0) + 2.1)], [LAV, ROSE, LAV, TULR], 23, avoid, n=2)
    bed("bins", [(-14.6, -8.9), (-13.3, -8.9), (-13.3, -7.2), (-14.6, -7.2)], [H_WHITE, PET], 24, avoid, n=2)
    bed("terrace", [(3.4, 9.3), (4.9, 9.3), (4.9, 10.3), (3.4, 10.3)], [HIB, PET, PET], 25, (), n=1)
    bed("terrace-left", [(.6, 9.3), (1.85, 9.3), (1.85, 10.3), (.6, 10.3)], [HIB, PET, PET], 26, (), n=1)
    g2.front_beds()


def hedges():
    from villa2_lot_kit import hedge_line
    xs = (-24.6, -14.4, -4.2, 6.0, 11.4)                       # inside the back fence
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line("Hedges", (a, LOT.yB(a) - .8), (b - .05, LOT.yB(b) - .8), width=.6, height=1.5, cards=.22, top=1.6, seed=40 + k)


def build():
    lg.gravel([("kitchen-garden", [(0.6, 25.55), (10.8, 25.55), (10.8, 32.0), (0.6, 32.0)]),
               ("arbor", lg.disk(-21.6, 28.5, 2.0))])
    beds()
    lg.arches((-2.2, 26.3), (-21.9, 28.8, 48),
              [(0.2, LOT.yB(0.2) - 1.1, 0), (3.6, LOT.yB(3.6) - 1.1, 0), (8.2, LOT.yB(8.2) - 1.1, 0), *((x, y, -86) for x, y in TRELLIS_R)])
    hedges()
    lg.rocks(BOULDERS)
    lg.lights([(-17.6, 15.3, 0), (-14.2, 16.6, 0), (-6.7, 17.2, 90), (-3.6, 16.75, 180), (1.75, 22.6, 90), (-1.3, 24.0, 0),
               (-3.4, 27.9, 0), (-8.2, 27.9, 0), (-13.0, 27.5, 0), (-17.4, 28.2, 0), (-19.8, 26.6, 90), (4.0, 24.0, 180),
               (5.0, 11.6, 90), (8.4, 9.7, 180), (-1.35, -9.5, 90), (-12.9, -6.6, -90), (LOT.xL(18.5) + 1.3, 18.5, 90)])
    lg.trees([("MAPLE", -17.2, -6.2, 8.5, 6.5, 3), ("MAPLE_RED", 8.2, -8.6, 5.6, 4.0, 7), ("OAK", -17.5, 21.5, 9.0, 8.0, 5),
              ("MAPLE_AUTUMN", 7.9, 11.5, 6.8, 4.8, 4), ("MAPLE_RED", -1.8, 21.0, 4.8, 3.6, 8), ("MAPLE", 8.4, 3.6, 4.6, 3.4, 9)],
             [(-19.9, 31.6), (-15.1, 30.9), (-10.9, 31.0), (-6.1, 30.6)])
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
