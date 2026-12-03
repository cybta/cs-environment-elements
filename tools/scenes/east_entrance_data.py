"""Per-house numbers for east_house_entrance.py (houses 7-17), read from the road file (fence gates / doors) and the house files (front door,
sidewalk ring) on 2026-12-02. House space. d = which side the street is on (-1: -Y, +1: +Y); sx, sy = the ring's half sizes; xd = the house's
front door x; xf = the fence door x; gate = the driveway gate's x range; yg / yd = the fence line's y at the gate / at the door."""
DATA = {
    7: dict(d=-1, sx=6.40, sy=4.53, xd=2.35, xf=2.33, gate=(-2.18, 1.47), yg=-10.32, yd=-10.35),
    8: dict(d=-1, sx=5.22, sy=4.53, xd=1.65, xf=0.78, gate=(-10.92, -7.27), yg=-10.57, yd=-10.32),
    9: dict(d=-1, sx=7.83, sy=5.18, xd=3.10, xf=3.08, gate=(-7.47, -3.82), yg=-11.07, yd=-10.97),
    10: dict(d=1, sx=10.35, sy=6.08, xd=3.64, xf=3.65, gate=(-19.51, -15.86), yg=12.61, yd=12.86),
    11: dict(d=-1, sx=5.50, sy=4.30, xd=-2.55, xf=-2.57, gate=(-1.68, 1.97), yg=-10.65, yd=-10.67),
    12: dict(d=-1, sx=6.00, sy=4.68, xd=2.32, xf=2.31, gate=(-13.39, -9.06), yg=-10.90, yd=-10.64),
    13: dict(d=-1, sx=5.22, sy=4.53, xd=1.40, xf=1.38, gate=(-11.70, -8.05), yg=-10.33, yd=-10.32),
    14: dict(d=-1, sx=6.20, sy=4.53, xd=3.56, xf=3.58, gate=(-0.97, 2.68), yg=-10.33, yd=-10.33),
    15: dict(d=-1, sx=6.10, sy=4.85, xd=-1.00, xf=-0.99, gate=(-0.13, 3.52), yg=-10.69, yd=-10.67),
    16: dict(d=-1, sx=6.05, sy=4.90, xd=3.04, xf=3.06, gate=(-15.71, -12.08), yg=-9.61, yd=-11.25),
    17: dict(d=-1, sx=6.12, sy=4.57, xd=-3.27, xf=-4.85, gate=(9.74, 13.90), yg=-10.48, yd=-10.76),
}
