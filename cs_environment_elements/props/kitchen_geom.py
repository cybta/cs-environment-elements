"""Modern outdoor kitchen (user's picture, 2026-11-29): three modules side by side along X, front to -Y, origin on the
floor in the middle. In the garden furniture's look: anthracite steel frames (closed loops at the module ends, the body
on a 9 cm plinth), oak doors = a slat panel (C_oak_slats, slats upright) in the thick oak border, grey concrete
worktops with eased edges.

  sink     a concrete basin let into the worktop, a black gooseneck tap, a slatted door, a towel rail with hooks on
           the outer end
  grill    a built-in gas grill: a domed hood with a handle and a thermometer, a control panel with five knobs, two
           drawers with bar handles
  storage  a slatted door and open shelves beside it (firewood on the bottom one), a stainless side-burner lid on the
           worktop

Material slots (MAT_NAMES): 0 steel, 1 oak, 2 concrete, 3 slat panels, 4 stainless, 5 black (knobs, tap, handles),
6 the thermometer's face.
"""

import math

from mathutils import Vector

from ..buildings import bridge_geom as bg
from ..buildings import quay_build as qb
from ..buildings.bridge_path import Path
from .furniture_geom import BORDER_T, bordered_panel, block

MAT_NAMES = ["C_villa_trim", "C_villa_cladding", "C_kitchen_concrete", "C_oak_slats", "C_bridge_steel",
             "C_villa_stair_post", "C_line_white"]
STEEL, OAK, CONCRETE, SLATS, STAINLESS, BLACK, GAUGE = range(7)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

H, TOP_T = 0.9, 0.05         # worktop height, thickness
D = 0.65                     # module depth
T = 0.04                     # frame tube
FOOT = 0.09                  # the body's underside above the ground
MODULES = (("SINK", 0.95), ("GRILL", 1.0), ("STORAGE", 1.3))
GAP = 0.01                   # between two modules


def rect(x0, y0, x1, y1):
    return [Vector((x0, y0, 0)), Vector((x1, y0, 0)), Vector((x1, y1, 0)), Vector((x0, y1, 0))]


class Kitchen:
    def __init__(self, P, rng):
        self.P, self.rng = P, rng
        total = sum(w for _k, w in MODULES) + GAP * (len(MODULES) - 1)
        x = -total / 2
        self.spans = []
        for kind, w in MODULES:
            self.spans.append((kind, x, x + w))
            x += w + GAP

    def build(self):
        for i, (kind, x0, x1) in enumerate(self.spans):
            self.frame(x0, x1)
            getattr(self, kind.lower())(x0, x1, i == 0, i == len(self.spans) - 1)
        return self

    # -- shared ----------------------------------------------------------------------------
    def frame(self, x0, x1):
        """Posts at the corners, a closed loop at each end (on the ground, under the top), plinth and top rails."""
        P, zt = self.P, H - TOP_T
        for x in (x0 + T / 2, x1 - T / 2):
            block(P, (x, 0, T / 2), (T, D, T))                                   # on the ground
            block(P, (x, 0, zt - T / 2), (T, D, T))                              # under the worktop
            for y in (-D / 2 + T / 2, D / 2 - T / 2):
                block(P, (x, y, zt / 2), (T, T, zt - 2 * T + 0.002))             # posts
        w = x1 - x0 - 2 * T
        for y in (-D / 2 + T / 2, D / 2 - T / 2):
            block(P, ((x0 + x1) / 2, y, FOOT - T / 2), (w, T, T))                # plinth rails
        block(P, ((x0 + x1) / 2, -D / 2 + T / 2, zt - T / 2), (w, T, T))         # front top rail

    def body(self, x0, x1, z0=FOOT, z1=H - TOP_T - T):
        """The steel cabinet behind the front, between the frame's posts."""
        block(self.P, ((x0 + x1) / 2, 0.025, (z0 + z1) / 2), (x1 - x0, D - 2 * T - 0.05, z1 - z0))

    def worktop(self, x0, x1, hole=None):
        outer = rect(x0, -D / 2 - 0.025, x1, D / 2)
        inner = rect(*hole) if hole else None
        bg.eased_solid(self.P, outer, inner, H - TOP_T, H, CONCRETE)

    def door(self, x0, x1, handle_right=True):
        """A slatted door in the oak border between x0 and x1, a black bar handle on one side."""
        z0, z1 = FOOT + 0.02, H - TOP_T - T - 0.02
        c = Vector(((x0 + x1) / 2, -D / 2 + BORDER_T / 2 + 0.008, (z0 + z1) / 2))
        bordered_panel(self.P, self.rng, c, Z, X, z1 - z0, x1 - x0, SLATS, OAK)
        hx = (x1 - 0.07) if handle_right else (x0 + 0.07)
        self.bar(Vector((hx, c.y - BORDER_T / 2, c.z - 0.16)), Vector((hx, c.y - BORDER_T / 2, c.z + 0.16)))

    def bar(self, a, b, out=0.035):
        """A round bar handle from a to b, standing `out` proud of the face on two legs."""
        n = -Y * out
        qb.tube(self.P, self.rng, self.P.smooth, qb.fillet([a, a + n, b + n, b], 0.015), 0.009, segs=8, mat=BLACK)

    # -- modules ---------------------------------------------------------------------------
    def sink(self, x0, x1, first, last):
        P = self.P
        self.body(x0 + T, x1 - T)
        self.door(x0 + T + 0.01, x1 - T - 0.01)
        hole = (x0 + 0.12, -0.21, x0 + 0.56, 0.13)
        self.worktop(x0 - (0.025 if first else 0.0), x1, hole)
        zb = H - TOP_T - 0.16                                     # the basin under the hole
        ring = rect(*hole)
        u = 0.0
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            base = len(P.verts)
            P.verts += [(p.x, p.y, zb), (q.x, q.y, zb), (q.x, q.y, H - TOP_T), (p.x, p.y, H - TOP_T)]
            d = q - p
            bg._add(P, [base, base + 1, base + 2, base + 3], [(u, zb), (u + d.length, zb), (u + d.length, H),
                                                              (u, H)], CONCRETE, Vector((-d.y, d.x, 0)))
            u += d.length
        base = len(P.verts)
        P.verts += [(p.x, p.y, zb) for p in ring]
        bg._add(P, [base + i for i in range(4)], [(p.x, p.y) for p in ring], CONCRETE, Z)
        tx, ty = (hole[0] + hole[2]) / 2, hole[3] + 0.08         # tap behind the basin
        foot = Vector((tx, ty, H))
        qb.tube(P, self.rng, P.smooth, [foot, foot + Z * 0.05], 0.022, segs=10, mat=BLACK)
        qb.tube(P, self.rng, P.smooth, qb.fillet([foot + Z * 0.05, foot + Z * 0.32, foot + Z * 0.32 - Y * 0.17,
                                                  foot + Z * 0.24 - Y * 0.17], 0.05), 0.012, segs=8, mat=BLACK)
        qb.tube(P, self.rng, P.smooth, [foot + Z * 0.12 + X * 0.015, foot + Z * 0.15 + X * 0.07], 0.006, segs=6,
                mat=BLACK)                                         # lever
        if first:                                                  # towel rail with hooks on the outer end
            xr, zr = x0 - 0.055, 0.8
            for y in (-0.22, 0.22):
                qb.tube(P, self.rng, P.smooth, [Vector((x0, y, zr)), Vector((xr, y, zr))], 0.009, segs=6, mat=BLACK)
            qb.tube(P, self.rng, P.smooth, [Vector((xr, -0.25, zr)), Vector((xr, 0.25, zr))], 0.011, segs=8,
                    mat=BLACK)
            for y in (-0.1, 0.0, 0.1):
                hook = [Vector((xr, y, zr)), Vector((xr, y, zr - 0.07)), Vector((xr - 0.03, y, zr - 0.07)),
                        Vector((xr - 0.03, y, zr - 0.05))]
                qb.tube(P, self.rng, P.smooth, qb.fillet(hook, 0.012), 0.005, segs=6, mat=BLACK)

    def grill(self, x0, x1, first, last):
        P = self.P
        xi0, xi1 = x0 + T, x1 - T
        self.body(xi0, xi1, FOOT, H - 0.19)
        yf = -D / 2 + 0.012
        block(P, ((x0 + x1) / 2, yf + 0.015, H - 0.095), (xi1 - xi0, 0.03, 0.17))   # control panel
        for k in range(5):                                         # knobs
            x = xi0 + (xi1 - xi0) * (k + 0.5) / 5
            p = Vector((x, yf, H - 0.1))
            qb.tube(P, self.rng, P.smooth, [p, p - Y * 0.006], 0.034, segs=12, mat=STAINLESS)
            qb.tube(P, self.rng, P.smooth, [p - Y * 0.006, p - Y * 0.04], 0.024, segs=12, mat=BLACK)
        for z0, z1 in ((FOOT + 0.01, FOOT + 0.3), (FOOT + 0.31, H - 0.2)):    # two drawers
            c = Vector(((x0 + x1) / 2, yf + 0.01, (z0 + z1) / 2))
            block(P, c, (xi1 - xi0 - 0.02, 0.02, z1 - z0 - 0.01))
            self.bar(Vector((c.x - 0.2, c.y - 0.01, c.z + 0.06)), Vector((c.x + 0.2, c.y - 0.01, c.z + 0.06)), 0.03)
        block(P, ((x0 + x1) / 2, 0.0, H - 0.01), (x1 - x0, D, 0.02))      # the grill's top plate
        # the hood: upright at the front and back, a rounded dome over them (a superellipse, flatter on top)
        hood = [(-0.27, 0.0)]
        for k in range(13):
            a = math.pi * (1 - k / 12)
            c, s = math.cos(a), math.sin(a)
            hood.append((0.27 * math.copysign(abs(c) ** 0.55, c), 0.14 + 0.18 * abs(s) ** 0.55))
        hood.append((0.27, 0.0))                                   # (y, z) from the top plate, front to back
        prof = [(-y, z) for y, z in hood]                          # sweep's x is the path's right = -y here
        path = Path([Vector((xi0 + 0.02, 0.02, H)), Vector((xi1 - 0.02, 0.02, H))])
        bg.sweep(P, path, [0.0, path.length], prof, [STEEL] * len(prof), smooth=P.smooth,
                 smooth_edges=set(range(1, len(prof) - 2)))
        yh, zh = 0.02 - 0.27, H + 0.13                             # the hood's handle
        a, b = Vector((xi0 + 0.1, yh, zh)), Vector((xi1 - 0.1, yh, zh))
        qb.tube(P, self.rng, P.smooth, qb.fillet([a, a - Y * 0.05, b - Y * 0.05, b], 0.02), 0.012, segs=8,
                mat=STAINLESS)
        g = Vector(((x0 + x1) / 2, 0.02 - 0.16, H + 0.305))         # thermometer on the dome
        n = Vector((0, -0.45, 0.89)).normalized()
        qb.tube(P, self.rng, P.smooth, [g - n * 0.01, g + n * 0.012], 0.035, segs=14, mat=GAUGE)

    def storage(self, x0, x1, first, last):
        P = self.P
        xi0, xi1 = x0 + T, x1 - T
        split = xi0 + 0.82                                         # the door's part | the shelves
        self.body(xi0, split)
        self.door(xi0 + 0.01, split - 0.01, handle_right=False)
        z0, zt = FOOT, H - TOP_T - T
        block(P, (split + 0.006, 0.0, (z0 + zt) / 2), (0.012, D - 2 * T, zt - z0))     # divider
        block(P, ((split + xi1) / 2, D / 2 - T - 0.006, (z0 + zt) / 2), (xi1 - split, 0.012, zt - z0))   # back
        for z in (z0 + 0.006, (z0 + zt) / 2):                       # shelves
            block(P, ((split + xi1) / 2, 0.0, z), (xi1 - split, D - 2 * T, 0.012))
        r = 0.045                                                   # firewood on the bottom shelf
        for row, n in ((0, 4), (1, 3)):
            for k in range(n):
                x = split + 0.06 + (k + 0.5 * row) * (2 * r + 0.006) + self.rng.uniform(-0.005, 0.005)
                z = z0 + 0.012 + r + row * (r * 1.7)
                y = self.rng.uniform(-0.02, 0.02)
                qb.tube(P, self.rng, P.smooth, [Vector((x, y - 0.2, z)), Vector((x, y + 0.2, z))],
                        r * self.rng.uniform(0.85, 1.05), segs=7, mat=OAK)
        self.worktop(x0, x1 + (0.025 if last else 0.0))
        block(P, (x0 + 0.27, 0.05, H + 0.012), (0.4, 0.4, 0.024), STAINLESS)          # side burner lid


def outdoor_kitchen(P, rng):
    """The kitchen into Parts P (with .smooth); materials: MAT_NAMES."""
    Kitchen(P, rng).build()
