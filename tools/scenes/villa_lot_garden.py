"""Shared helpers of the villa lots' gardens (east_villa4_lot.py, east_villa6_lot.py; Villa 3's villa3_garden.py has its own
copies): the lot's fences as lines, wavy bed bands along them, trees, boulders, lights, trellises. Villa space, metres; the
kit (villa2_lot_kit) has VILLA / YARD set by the lot script before this is imported.
"""
import math

from mathutils import Vector

import villa2_lot_kit as kit
from villa2_lot_kit import place, tree
from villa2_garden import MULCH, ground_patch


class Lot:
    """The fences: left and right are lines ((x, y), (x, y)); back too (x of y); front is y = y0 + slope x."""

    def __init__(self, front, left, right, back):
        self.front, self.left, self.right, self.back = front, left, right, back

    @staticmethod
    def _x(line, y):
        (x0, y0), (x1, y1) = line
        return x0 + (x1 - x0) * (y - y0) / (y1 - y0)

    @staticmethod
    def _y(line, x):
        (x0, y0), (x1, y1) = line
        return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

    def xL(self, y):
        return self._x(self.left, y)

    def xR(self, y):
        return self._x(self.right, y)

    def yB(self, x):
        return self._y(self.back, x)

    def yF(self, x):
        return self.front[0] + self.front[1] * x

    def strip(self, side, y0, y1, a, b, wob=0.25, step=3.6):
        """A wavy band along the left / right fence, a..b metres in from it, as a ring."""
        n = max(2, int((y1 - y0) / step) + 1)
        ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
        s = 1 if side == "L" else -1
        at = self.xL if side == "L" else self.xR
        out = [(at(y) + s * a + wob * math.sin(y * 0.8), y) for y in ys]
        inn = [(at(y) + s * b + wob * math.sin(y * 0.6 + 1.0), y) for y in ys]
        return out + inn[::-1]


def blob(cx, cy, rx, ry, k=10, wob=0.15):
    return [(cx + rx * math.cos(t) * (1 + wob * math.sin(3 * t)), cy + ry * math.sin(t) * (1 + wob * math.cos(2 * t)))
            for t in (i * math.tau / k for i in range(k))]


# Patches that are farm soil, not gravel (user, 2026-12-06: the kitchen gardens and the arbors' circles, like the
# plantations' soil, props/plantation_mats.py); the names stay "gravel-<name>" (the game and the tools know them so).
SOIL = ("kitchen-garden", "arbor")


def gravel(rings):
    for name, ring in rings:
        mat = "C_bed_soil" if name in SOIL else "C_world_gravel"
        ground_patch("Beds", "gravel-" + name, [Vector(p) for p in ring], mat, .012, rise=.03)


def disk(cx, cy, r, k=28):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (i * math.tau / k for i in range(k))]


def rocks(boulders):
    """The exporter leaves rock- out (stood in Godot): the spots."""
    from cs_environment_elements.nature import rocks as R
    kit._into("Rocks (placed in Godot)")
    s = kit.ctx.scene.treegen_rock
    base = dict(rock_type="BOULDER", elongation=1.3, flatness=s.flatness, roughness=s.roughness, facets=s.facets, strata=s.strata,
                surface=s.surface, moss=s.moss, detail=2)
    for x, y, size, seed in boulders:
        R.create_rock(kit.ctx, dict(base, size=size, seed=seed), Vector((x, y, kit.GROUND + MULCH * .5)))


def lights(spots):
    for x, y, r in spots:
        place("Lights", "YARD", "garden_light", x, y, r)


def trees(spots, orchard=()):
    """spots: (species, x, y, height, canopy, seed); orchard: (x, y) maples."""
    z = "Trees (placed in Godot)"
    for sp, x, y, h, c, seed in spots:
        tree(z, sp, x, y, h, c, seed, **({"bole": 1.5} if sp == "PINE" else {}))          # a pine: 1.5 m of bare trunk
    for k, (x, y) in enumerate(orchard):
        tree(z, "MAPLE", x, y, 4.2 + .3 * (k % 2), 3.2, 12 + k)


def arches(arch, arbor, trellis):
    """arch (x, y); arbor (x, y, turn) with its bench; trellis [(x, y, turn)]."""
    z = "Arches"
    a = place(z, "GARDEN", "rose_arch", arch[0], arch[1], 0)
    for o in a.children_recursive:
        if "Gate" in o.name:
            o.rotation_euler.z = math.radians(96)                  # stands open
    place(z, "GARDEN", "wisteria_arbor", arbor[0], arbor[1], arbor[2], kit.GROUND + .012)
    place(z, "YARD", "bench_modern", arbor[0] - .1, arbor[1] + .1, arbor[2], kit.GROUND + .012)
    for x, y, rot in trellis:
        place(z, "GARDEN", "rose_trellis", x, y, rot)
