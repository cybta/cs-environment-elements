"""Bush growth rules. A bush has no wood: leaf cards cover a dome, flower cards sit on it.

Reworked 2026-11-30 (user: "huge and not really organized, empty in one place... make it smaller and more appealing"):
the old one rooted ~90 half-metre cards in a patch at the ground and aimed them at the outline, which left the top
hollow, a notch where the spiral thinned and flowers floating past the leaves. Now:

  - leaves spread evenly over a half-ellipsoid dome by a golden spiral (equal area per leaf, the top included), three
    quarters on the outside, a quarter as an inner layer so the dome is not see-through;
  - each leaf lies along the dome, its face outward, its tip running out and down the slope like a shrub's, its
    stem well inside (so the leaves round the top cross over it and close it);
  - leaves a size that follows the bush (0.3 x (height + half the width)), so a bush is many small leaves;
  - flowers spread over the upper dome just inside the leaves' tips, facing out;
  - the dome is shrunk by half a leaf, so the bush comes out at the Height and Width set.
"""

import math

import numpy as np

from .skeleton import GOLDEN_ANGLE, UP, Skeleton

LEAF, FLOWER = 0, 1                 # cells of the bush texture, and the card each anchor uses


def grow_bush(p, rng):
    H = p["height"]
    rx = 0.5 * p["canopy"]
    sk = Skeleton()
    size = 0.3 * (H + rx)                               # a leaf's length
    h_in, r_in = max(H - 0.45 * size, 0.3 * H), max(rx - 0.45 * size, 0.3 * rx)

    def reach(tilt):
        """Distance from the centre to the (shrunk) dome, `tilt` from vertical."""
        return 1.0 / math.sqrt((math.sin(tilt) / r_in) ** 2 + (math.cos(tilt) / h_in) ** 2)

    def frame(tilt, az):
        out = np.array([math.cos(az), math.sin(az), 0.0])
        nrm = out * math.sin(tilt) + UP * math.cos(tilt)            # out of the dome
        down = out * math.cos(tilt) - UP * math.sin(tilt)           # down the slope
        return nrm, down

    count = max(12, round(80 * p["density"]))
    shell = round(count * 0.75)
    for layer, (n, depth, start) in enumerate(((shell, (0.86, 0.98), 0.0), (count - shell, (0.45, 0.65), 1.3))):
        for k in range(n):
            z = 1.0 - (k + 0.5) / n * 0.9                           # cos(tilt): even area, top to 84 deg
            tilt = math.acos(z) + math.radians(rng.uniform(-4.0, 4.0))
            az = start + k * GOLDEN_ANGLE + rng.uniform(-0.25, 0.25)
            nrm, down = frame(tilt, az)
            pos = nrm * reach(tilt) * rng.uniform(*depth)
            L = size * rng.uniform(0.85, 1.15) * (0.85 if layer else 1.0)
            d = down * 0.65 + nrm * 0.4 + UP * (0.1 + 0.25 * math.sin(tilt))   # top ~37 deg up, sides ~33 down
            d = d / np.linalg.norm(d)
            base = pos - d * (L * 0.6)                       # the stem well inside: the top closes
            base[2] = max(base[2], 0.0)
            flip = -1.0 if rng.random() < 0.5 else 1.0
            sk.leaf(base, d, (L * flip, L, L), roll=rng.uniform(-0.45, 0.45), up=tuple(nrm), variant=LEAF)

    # Flowers: on the upper dome, on the leaves' surface, facing out. Low ranks, so a tight budget drops them last.
    flowers = p["flowers"]
    for k in range(flowers):
        z = 1.0 - (k + 0.5) / flowers * 0.55                        # top to ~63 deg
        tilt = math.acos(z) + math.radians(rng.uniform(-5.0, 5.0))
        az = k * GOLDEN_ANGLE + 0.7 + rng.uniform(-0.3, 0.3)
        nrm, down = frame(tilt, az)
        side = np.cross(nrm, down)
        spin = rng.uniform(0.0, 2.0 * math.pi)
        tangent = down * math.cos(spin) + side * math.sin(spin)
        fs = 0.7 * size * rng.uniform(0.8, 1.15)
        sk.leaf(nrm * (reach(tilt) * 0.93 + 0.05 * size), tangent, (fs, fs, fs), roll=rng.uniform(-0.3, 0.3),
                rank=rng.uniform(0.0, 0.45), up=tuple(nrm), variant=FLOWER)
    return sk
