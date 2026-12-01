"""Climbers for Nature > Bushes > Flowers (user, 2026-12-01: the plants that were only in the garden arches): climbing
rose, wisteria and a green climber, on the flower shrubs' sheet. They stand against a wall or a fence: the wall at
y = 0 behind them, front to -Y, the foot on the ground. A Long Bed is one row of them along the wall.
"""

from mathutils import Vector

from . import flower_plants as fp
from .flower_plants import UP, Plant

KINDS = ("CLIMBING_ROSE", "WISTERIA", "VINE")
fp.CELLS["bark"] = (960, 0, 1024, 64)
fp.REACH.update(CLIMBING_ROSE=0.55, VINE=0.55, WISTERIA=0.85)
FULL = [(0.01, 0.01), (0.99, 0.01), (0.99, 0.99), (0.01, 0.99)]


def card(P, cell, c, w, h, lean=0.0, turn=0.0, nor=None):
    """A picture w x h (half sizes) round c, its top leaning out by `lean`, its right side by `turn`."""
    x, y = Vector((w, -turn, 0.0)), Vector((0.0, -lean, h))
    P.face(cell, [c - x - y, c + x - y, c + x + y, c - x + y], FULL, nor or Vector((0, -1, 0.45)))


GRIDS = {"vine_rose": ((3, 4), (2, 2), (2, 2), (1, 1)), "vine": ((3, 5), (2, 3), (1, 2), (1, 2))}     # cards across, up: a LOD each


def climber(cell, rng, lod):
    """The wall covered with overlapping cards near the picture's own proportions; behind the roses, leaves."""
    P = Plant()
    w, z0, z1 = 0.5, 0.03, rng.uniform(1.75, 1.95)
    cols, rows = GRIDS[cell][lod]
    if cell == "vine_rose" and lod < fp.POSTER:
        n = 2 if lod < 2 else 1
        for j in range(n):
            card(P, "vine", Vector((0, -0.03, z0 + (z1 - z0) * (j + 0.5) / n)), w * 1.12, (z1 - z0) / n / 2 * 1.2, 0.02)
    for i in range(cols):
        for j in range(rows):
            x = -w + 2 * w * (i + 0.5) / cols + rng.uniform(-0.04, 0.04)
            z = z0 + (z1 - z0) * (j + 0.5) / rows + rng.uniform(-0.03, 0.03)
            hw, hh = w / cols * 1.36, (z1 - z0) / rows / 2 * 1.36
            z = max(z, hh * 0.9)
            flip = -1 if rng.random() < 0.5 else 1
            card(P, cell, Vector((x, -rng.uniform(0.06, 0.18), z)), hw * flip, hh, rng.uniform(-0.04, 0.08), rng.uniform(-0.07, 0.07))
    return P


def wisteria(_cell, rng, lod):
    """A twisting trunk, leaves along the top, the flowers hanging from them."""
    P = Plant()
    top, w = rng.uniform(1.95, 2.1), 0.85
    if lod == 0:
        pts = [Vector((0, -0.05, -0.01)), Vector((0.06, -0.08, 0.6)), Vector((-0.05, -0.05, 1.2)), Vector((0.03, -0.07, top - 0.1))]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            P.stem(a, b, 0.04 - 0.007 * k, "bark", 0.82)
        for s in (-1, 1):
            P.stem(pts[-1], Vector((s * w * 0.8, -0.06, top + 0.05)), 0.02, "bark", 0.5)
    else:
        s = Vector((0.035, 0, 0))
        P.face("bark", [-s + Vector((0, -0.05, 0)), s + Vector((0, -0.05, 0)), s + Vector((0, -0.05, top)), -s + Vector((0, -0.05, top))],
               fp.STRIP, Vector((0, -1, 0.3)))
    n = (5, 3, 1, 1)[lod]
    for k in range(n):                                             # leaves
        x = 0.0 if n == 1 else -w + 2 * w * k / (n - 1)
        card(P, "vine", Vector((x * 0.85, -0.1, top + rng.uniform(-0.03, 0.06))), w if n == 1 else w / n * 1.7, 0.24, 0.08)
    if lod == 0:
        for k in range(4):
            x = -w + 2 * w * (k + 0.5) / 4
            P.face("vine", [Vector((x + a, b, top + 0.12 + c)) for a, b, c in ((-0.3, 0.02, 0.06), (0.3, 0.02, 0.06), (0.3, -0.36, -0.06), (-0.3, -0.36, -0.06))],
                   FULL, UP)
    n = (17, 11, 7, 5)[lod]
    for k in range(n):
        x = -w + 2 * w * (k + 0.5) / n + rng.uniform(-0.03, 0.03)
        L = rng.uniform(0.34, 0.52) * (1.0, 1.05, 1.15, 1.25)[lod]
        card(P, "wisteria", Vector((x, -rng.uniform(0.1, 0.3), top - L * 0.85)), L * (0.45, 0.5, 0.6, 0.7)[lod], L, 0.02, rng.uniform(-0.05, 0.05))
    return P


fp.PLANTS.update(CLIMBING_ROSE=(climber, "vine_rose"), VINE=(climber, "vine"), WISTERIA=(wisteria, None))
fp.OWN_POSTER.update(KINDS)
