"""Layouts for east houses 12-17 (lots of about 30 x 31 m, fences skewed or bowed), made from the lot's geometry (user, 2026-12-02: "furnish the yards for
12-17"): the cfg dict east_house_lot.py / east_house_garden.py read (see east_house_cfg.py), same yard as houses 7-11.

House space, front -Y. T = the terrace's side (+1 right, -1 left), s = -T = the side of the side path and of the drive.
 - promenade across the back at y = sy + 3.1, from the side path to the pool
 - row 1 (centre y1 = promenade + 4): from the terrace side's fence: Intex pool, slatted pergola, fire pit, gazebo, 5.3-5.4 m apart
 - row 2 (y2 = y1 + 4.8): the kitchen garden (raised beds in the middle of the row's connecting walk, greenhouse on the terrace side, wood store opposite)
The front fence is a polyline (the lot's front points): east_house_garden.PolyLot.
"""
from east_entrance_data import DATA

RAW = {
    12: dict(front=[(-13.56, -11.14), (-8.89, -10.69), (-1.93, -10.69), (3.87, -10.62), (12.83, -9.78), (16.87, -9.34)], BL=(-16.99, 21.81), BR=(12.78, 24.12), deck=(4.8, 8.3)),
    13: dict(front=[(-11.88, -10.33), (19.06, -10.33)], BL=(-12.43, 23.38), BR=(18.82, 22.57), deck=(4.0, 7.5)),
    14: dict(front=[(-19.95, -10.33), (13.39, -10.33)], BL=(-15.94, 22.84), BR=(14.85, 21.24), deck=(5.0, 8.5)),
    15: dict(front=[(-13.08, -10.65), (-4.42, -10.65), (9.42, -10.74), (14.85, -10.54)], BL=(-11.84, 20.94), BR=(14.1, 20.31), deck=(-8.4, -4.9)),
    16: dict(front=[(-15.88, -9.37), (-6.46, -10.56), (0.71, -11.16), (6.73, -11.38), (15.48, -11.38)], BL=(-10.83, 21.1), BR=(13.79, 19.19), deck=(4.85, 8.35)),
    17: dict(front=[(-15.26, -9.57), (-9.46, -10.41), (-2.76, -10.92), (2.69, -11.0), (9.57, -10.7), (14.07, -10.22)], BL=(-11.48, 20.83), BR=(9.73, 20.72), deck=(-8.43, -4.93)),
}


def _x(line, y):
    (x0, y0), (x1, y1) = line
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def make(n):
    R, D = RAW[n], DATA[n]
    FL, FR, BL, BR = R["front"][0], R["front"][-1], R["BL"], R["BR"]
    left, right = (FL, BL), (FR, BR)
    xl, xr = (lambda y: _x(left, y)), (lambda y: _x(right, y))
    T = 1 if R["deck"][0] > 0 else -1
    s = -T
    fT = xr if T > 0 else xl                                        # the terrace side's fence
    sx, sy, xd, xf = D["sx"], D["sy"], D["xd"], D["xf"]
    g0, g1 = D["gate"]

    def yF(x):
        pts = R["front"]
        for (a, ya), (b, yb) in zip(pts, pts[1:]):
            if x <= b:
                return ya + (yb - ya) * (x - a) / (b - a)
        return pts[-1][1]
    PY = sy + 3.1
    y1 = PY + 4.0
    y2 = y1 + 4.8
    pool = (fT(y1) - T * 3.7, y1)
    sq = (pool[0] - T * 5.3, y1)
    fire = (sq[0] - T * 5.3, y1)
    gaz = (fire[0] - T * 5.4, y1 + 0.3)
    conn = (fire[0] + sq[0]) / 2
    beds = (conn, y2)
    green = (conn + T * 5.7, y2, 90)
    shed = (conn - T * 5.3, y2 + 0.3)
    ds = T                                                          # the door bed's side: away from the side path
    # wall bed: on the side of the door the gate is not on
    gc = (g0 + g1) / 2
    wside = s if not (g0 - .5 < xd + s * 3.2 < g1 + .5 or g0 - .5 < xd + s * 1.5 < g1 + .5) else -s
    wb = sorted((xd + wside * 1.5, max(-sx + .3, min(sx - .3 + 2, xd + wside * 5.0))))
    xt = lambda y: fT(y)
    xo = (lambda y: xl(y)) if T > 0 else (lambda y: xr(y))          # the other fence
    tl, tr = xl(-7.2) + 2.4, xr(-7.2) - 2.4
    if g0 - 1.5 < tl < g1 + 1.5:                                    # the drive is there: the tree goes beside it
        tl = g1 + 2.6
    if g0 - 1.5 < tr < g1 + 1.5:
        tr = g0 - 2.6
    trees = [("MAPLE", tl, -7.2, 7.5, 5.5, 3), ("MAPLE_RED", tr, -7.2, 5.6, 4.0, 7),
             ("OAK", xo(6.0) - T * 2.3, 6.0, 8.5, 7.0, 5), ("OAK", xt(6.0) - T * 2.3, 6.0, 8.0, 6.5, 9),
             ("PINE", xo(18.0) - T * 1.8, 18.0, 8.0, 4.0, 4), ("MAPLE", xt(18.5) + T * -1.8, 18.5, 5.5, 4.2, 8)]
    bx = fT(yF(0) + 2.9) - T * 5.0
    return dict(
        lot=dict(front=R["front"], left=left, right=right, back=(BL, BR)), auto=True, sx=sx, sy=sy, deck=R["deck"], xd=xd, xf=xf, gate=D["gate"],
        side=s * (sx + 1.2), side_end=PY - 0.55, conn=conn, prom_x1=pool[0], pool=pool, square=sq, gazebo=gaz, fire=fire, shed=shed, green=green,
        beds=beds, path_to=None, door_side=ds, wall_bed=tuple(wb), hy=(BL[1] + BR[1]) / 2 - 3.0,
        bins=(bx, yF(bx) + 2.9), dog=(xf + ds * 5.5, -sy - 2.0, -90 if ds > 0 else 90),
        balls=[(xl(4.0) + 1.3, 4.0), (xl(7.0) + 1.3, 7.0), (xr(-2.0) - 1.3, -2.0), (xr(2.0) - 1.3, 2.0), (pool[0] - T * 3.2, y1 - 1.6), (fire[0] + T * 3.0, y1 + 2.4)],
        cyp=[(xf + ds * 1.7, yF(xf) + 1.8)], trees=trees,
        boulders=[(xo(9.0) - T * 1.6, 9.0, .7, 2), (xo(9.0) - T * 2.3, 9.4, .5, 5), (xt(15.0) + T * -1.5, 15.0, .6, 3)],
        bed_left=(-3.5, PY - 1.0), bed_right=(-3.5, PY - 1.0))
