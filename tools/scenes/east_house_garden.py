"""Planting of east houses 8 / 9 (east_house_lot.py): beds, hedges, clipped shrubs, trees, boulders and garden lights from the config
(east_house_cfg.py). House space, metres."""
import villa_lot_garden as lg
from villa_lot_garden import Lot, blob
from villa2_lot_kit import gen, hedge_line
from villa2_garden import bed, counts, H_BLUE, H_WHITE, H_PINK, ROSE, LAV, YEL, TULR, TULY, PET


class PolyLot(Lot):
    """A lot whose street fence is a polyline (houses 12-17: bowed or skewed); the other three sides are lines."""

    def __init__(self, front, left, right, back):
        super().__init__((front[0][1], 0.0), left, right, back)
        self.pts = front

    def yF(self, x):
        P = self.pts
        for (a, ya), (b, yb) in zip(P, P[1:]):
            if x <= b:
                return ya + (yb - ya) * (x - a) / (b - a)
        return P[-1][1]


def lot_of(C):
    if C.get("lot"):
        L = C["lot"]
        return PolyLot(L["front"], L["left"], L["right"], L["back"])
    o = C["out"]
    a, b = C.get("right_idx", (-3, -2))
    return Lot((C["front"], 0.0), (o[0], o[-1]), (o[a], o[b]), (o[-1], o[-2]))


def beds(C, LOT):
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    avoid = [(x, y, c * .12) for _s, x, y, _h, c, _k in C["trees"]] + [(x, y, s * .5) for x, y, s, _k in C["boulders"]]
    YF, xd, sy, hx = LOT.yF(0), C["xd"], C["sy"], C.get("hx")
    y0, y1 = C["bed_left"]
    bed("left", LOT.strip("L", y0, y1, 0.7, 1.9), [ROSE, H_WHITE, LAV, H_PINK, YEL, LAV], 11, avoid)
    y0, y1 = C["bed_right"]
    bed("right", LOT.strip("R", y0, y1, 0.7, 1.7), [LAV, YEL, ROSE, LAV, H_PINK], 17, avoid)
    g0, g1 = C["gate"]
    ds = C.get("door_side", 1)
    xb = min(xd, C["xf"]) if ds < 0 else max(xd, C["xf"])                       # (the walk jogs where the doors are not in line)
    x0, x1 = sorted((xb + ds * 1.5, xb + ds * 3.9))                           # clear of the walk and its steps (beds swell ~0.3 m when smoothed)
    yd0 = -sy - (3.5 if C.get("auto") else 3.9)
    bed("front-door", [(x0, yd0), (x1, yd0), (x1, -sy - .8), (x0, -sy - .8)], [H_BLUE, H_BLUE, PET, LAV], 23, avoid, n=2)
    w0, w1 = C.get("wall_bed", (xd - 5.0, xd - 1.5))
    bed("front-wall", [(w0, -sy - .75), (w1, -sy - .75), (w1, -sy - .1), (w0, -sy - .1)], [LAV, ROSE, LAV], 24, avoid, n=1)
    if C.get("auto"):
        front_beds(C, LOT, avoid)
    else:
        xr = LOT.xR(YF)
        r0, r1 = C.get("front_right", (xd + 4.2, xr - 1.0))
        bed("front-right", [(r0, YF + .8), (r1, YF + .8), (r1, YF + 2.0), (r0, YF + 2.0)], [LAV, YEL, LAV, H_PINK], 27, avoid, n=2)
        l0, l1 = C.get("front_left", (g1 + 1.0, C["xf"] - 1.4))
        bed("front-left", [(l0, YF + .8), (l1, YF + .8), (l1, YF + 2.0), (l0, YF + 2.0)], [LAV, YEL, TULR, TULY], 21, avoid, n=2)
    gx, gy = C["gazebo"]
    bed("gazebo", blob(gx + 2.9, gy + 1.2, 1.1, 1.0), [LAV, H_BLUE, YEL, ROSE, H_WHITE], 12, avoid)
    px, py = C["pool"]
    bed("pool-back", [(px - 2.0, py + 3.3), (px, py + 3.5), (px + 2.0, py + 3.3), (px + 2.0, py + 2.9), (px, py + 3.0), (px - 2.0, py + 2.9)],
        [H_PINK, LAV, YEL, ROSE], 15, avoid, n=1)


def street_gaps(C, LOT, clear_open, clear_end):
    """The runs of the street fence between its openings (gate, door) and the lot's corners: [(x0, x1)], kept clear_open / clear_end from them."""
    xf = C["xf"]
    ops = sorted([tuple(C["gate"]), (xf - .7, xf + .7)])
    edges = [LOT.pts[0][0] + clear_end]
    for a, b in ops:
        edges += [a - clear_open, b + clear_open]
    edges.append(LOT.pts[-1][0] - clear_end)
    return [(edges[k], edges[k + 1]) for k in range(0, len(edges), 2) if edges[k + 1] - edges[k] > 1.5]


def front_beds(C, LOT, avoid):
    """Beds along the street fence in the gaps between the openings, following the bowed fence (houses 12-17)."""
    k = 0
    for a, b in street_gaps(C, LOT, 1.6, 1.0):
        if b - a < 3.0:
            continue
        n = max(1, int((b - a) / 8.0 + .999))
        for j in range(n):
            u0, u1 = a + (b - a) * j / n, a + (b - a) * (j + 1) / n - (.5 if j < n - 1 else 0)
            xs = [u0 + (u1 - u0) * t / max(2, int((u1 - u0) / 2.0)) for t in range(max(2, int((u1 - u0) / 2.0)) + 1)]
            ring = [(x, LOT.yF(x) + .8) for x in xs] + [(x, LOT.yF(x) + 2.0) for x in reversed(xs)]
            k += 1
            bed("front-%d" % k, ring, [[LAV, YEL, LAV, H_PINK], [H_WHITE, LAV, TULY, PET], [LAV, YEL, TULR, TULY]][k % 3], 30 + k, avoid, n=2)


def hedges(C, LOT):
    xf = C["xf"]
    low = dict(width=.5, height=.75, cards=.5, top=2.0)
    if C.get("auto"):
        P = [p[0] for p in LOT.pts]
        for k, (a, b) in enumerate(street_gaps(C, LOT, .4, .5)):                # in runs, cut where the bowed fence bends
            cuts = [a] + [x for x in P if a + .3 < x < b - .3] + [b]
            for j, (u, v) in enumerate(zip(cuts, cuts[1:])):
                hedge_line("Hedges", (u, LOT.yF(u) + .95), (v, LOT.yF(v) + .95), seed=3 + k * 7 + j, **low)
    else:
        YF = LOT.yF(0)
        ops = sorted([tuple(C["gate"]), (xf - .7, xf + .7)])                   # the gate and the door (its landing is 1.8 m wide) in the street fence
        edges = [LOT.xL(YF) + .5]
        for a, b in ops:
            edges += [a - .4, b + .5]
        edges.append(LOT.xR(YF) - .5)
        for k in range(0, len(edges), 2):
            if edges[k + 1] - edges[k] > 1.5:
                hedge_line("Hedges", (edges[k], YF + .95), (edges[k + 1], YF + .95), seed=3 + k, **low)
    tall = dict(width=.6, height=1.5, cards=.22, top=1.6)
    n, hy = 4, C.get("hy", 17.0)
    xa, xb = LOT.xL(hy) + .7, LOT.xR(hy) - .7
    xs = [xa + (xb - xa) * i / n for i in range(n + 1)]
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        hedge_line("Hedges", (a, LOT.yB(a) - .8), (b - .05, LOT.yB(b) - .8), seed=40 + k, **tall)


def shrubs(C, LOT):
    z, xd, xf, sy = "Shrubs", C["xd"], C["xf"], C["sy"]
    YF = LOT.yF(xf)
    g0, g1 = C["gate"]
    spots = C.get("balls") or [(xd + C.get("door_side", 1) * 2.4, -sy - 1.4), (LOT.xL(3.0) + 1.3, 3.0), (LOT.xL(6.0) + 1.3, 6.0),
                               (LOT.xR(-3.0) - 1.3, -3.0), (LOT.xR(0.0) - 1.3, 0.0), (C["fire"][0] + 3.0, C["fire"][1] + 3.2),
                               (C["pool"][0] - 3.1, C["pool"][1] + 2.8)]
    for k, (x, y) in enumerate(spots):
        gen(z, "shrub", x, y, k * 47 % 360, kind="ROUND", width=.9, height=.8, leaf=6.0, light=k % 3 == 0, seed=10 + k)
    cyp = C.get("cyp") or [(xf - 1.5, YF + 1.5), (xf + 1.5, YF + 1.5)]
    flank = [(x, y) for x, y in ((xd - 2.0, -sy - .4), (xd + 2.0, -sy - .4)) if not g0 - .5 < x < g1 + .5]      # not on the car platform
    for k, (x, y) in enumerate(cyp + flank):                                                   # flanking the gate / the walk and the door
        gen(z, "shrub", x, y, k * 61 % 360, kind="CYPRESS", width=.55, height=1.6, leaf=6.0, seed=30 + k)
    hy = C.get("hy", 17.0)
    xa, xb = LOT.xL(hy) + 1.5, LOT.xR(hy) - 1.5
    for k in range(0 if C.get("no_cyp") else 4):                              # a cypress row in front of the back hedge
        x = xa + (xb - xa) * k / 3
        gen(z, "shrub", x, LOT.yB(x) - 1.7, k * 61 % 360, kind="CYPRESS", width=.8, height=2.4, leaf=6.0, seed=40 + k)


def lights(C, segs):
    """A garden light every 4.5 m beside each straight path, 0.9 m off its line."""
    out = []
    for (x0, y0), (x1, y1) in segs:
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5
        if L < 2.0:
            continue
        for i in range(max(1, int(L / 4.5))):
            t = (i + .5) / max(1, int(L / 4.5))
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if abs(x1 - x0) < abs(y1 - y0):
                out.append((x + .9, y, 90))
            else:
                out.append((x, y + .9, 0))
    lg.lights(out)


def build(C, segs):
    LOT = lot_of(C)
    g = C["green"]
    bx, by = C["beds"]
    x0, x1 = min(bx - 3.1, g[0] - 2.2), max(bx + 3.1, g[0] + 2.2)
    lg.gravel([("kitchen-garden", [(x0, by - 1.9), (x1, by - 1.9), (x1, by + 1.9), (x0, by + 1.9)])])
    beds(C, LOT)
    hedges(C, LOT)
    shrubs(C, LOT)
    lg.rocks(C["boulders"])
    lights(C, segs)
    lg.trees(list(C["trees"]), [])
    print("GARDEN %(beds)d beds, %(plants)d plants, %(tris)d flower triangles" % counts)
