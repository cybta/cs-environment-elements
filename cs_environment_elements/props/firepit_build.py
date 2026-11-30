"""Fire pit lounge (ref: the user's picture, 2026-11-29): a raised stone-paved patio, built-in benches along its back
(straight, L or U): a stacked-stone back wall, the backrest (seat to cap) and the seat each a slat panel in a thick
oak border like the garden sofa, on a black steel frame over a recessed stone base, stone pillars with a step light at
the free ends, fine-limestone cap slabs (about 1 m pieces along the walls, one over each pillar, 4 mm joints, top
edges eased; user, 2026-11-29: one piece was tried and undone); a square stacked-stone fire pit capped with four
limestone slabs, lava rocks and flames; modern armchairs round the pit facing it.

Layout: the patio is centred on the origin (width along X, depth along Y), the benches along its back (+Y) and,
for L / U, down its left (-X) / both sides; the fire pit in the open middle, the chairs on its front side.

Materials (MAT_NAMES; furniture_geom's slots first): 0 steel, 1 oak, 2 grey cushions, 3 wall stone (Stone setting),
4 the caps (C_limestone_fine, the user's photo tools/sources/limestone_fine.jpg), 5 paving (Paving setting), 6 fire
(orange), 7 lava rock, 8 the pillar lights' glow, 9 the flames' yellow core, 10 the chairs' slat panels.

Meshes, for the LODs (buildings/lod.py): "Lounge" (patio, walls, pillars, pit: every level, normal rules), "Details"
(caps, slats, steel, lights, chairs: every part kept, so no seat drops out and leaves a bare base), "Rocks" (the lava
rocks, LOD0-1; the dark bed under them stays), "Flames" (kept).
"""

import math
import random

from mathutils import Matrix, Vector

from ..buildings import fence_geom as fg
from ..buildings import bridge_geom as bg
from . import furniture_geom as fu

STEEL, OAK, CUSHION, STONE, CAP, PAVING, FIRE, LAVA, GLOW, CORE, SLAT_PANEL = range(11)
X, Y, Z = fu.X, fu.Y, fu.Z

STONES = (("STACKED", "Stacked Stone", "C_wall_stone"), ("ASHLAR", "Limestone Ashlar", "C_villa_ashlar"),
          ("SLATE", "Dark Slate", "C_wall_slate"), ("LIMESTONE", "Limestone Blocks", "C_limestone_blocks"))
PAVINGS = (("STONE", "Stone Tiles", "C_villa_stone"), ("TRAVERTINE", "Travertine", "C_terrace_tiles"),
           ("PAVERS", "Pavers", "C_path"))

MARGIN = 0.15                # bench backs this far in from the patio edge
PATIO_T = 0.12
WALL_T = 0.3
WALL_H = 0.95                # the wall's cap top above the patio
CAP_T, CAP_OVER = 0.07, 0.035
CAP_PIECE = 1.0              # cap slabs about this long
JOINT = 0.002                # half the joint between two cap slabs
SEAT_H, SEAT_D = 0.45, 0.55  # seat top, seat depth from the wall's face
PILLAR_L = 0.5
PIT_WALL = 0.18
ROUND = 0.04                 # stone blocks' vertical corners rounded to this radius (user, 2026-11-29)


def mat_names(stone, paving):
    return ["C_villa_trim", "C_villa_cladding", "C_cushion_grey", dict((k, m) for k, _l, m in STONES)[stone],
            "C_limestone_fine", dict((k, m) for k, _l, m in PAVINGS)[paving], "C_fire", "C_lava_rock", "C_lamp_glow",
            "C_fire_core", "C_oak_slats"]


def parts(seed):
    P = fg.Parts(random.Random(seed))
    P.smooth = []
    return P


class Run:
    """One straight bench along a wall: from corner A along d, the seat on the n side (inward). Distances along it
    (s) from A; across (t) from the wall's back face."""

    def __init__(self, A, d, length, corner_start, corner_end):
        self.A, self.d, self.L = Vector((A[0], A[1], 0.0)), Vector(d), length
        self.n = Z.cross(self.d)                    # inward: to the left of d seen from above
        self.cs, self.ce = corner_start, corner_end

    def at(self, s, t, z):
        return self.A + self.d * s + self.n * t + Z * z


class Lounge:
    def __init__(self, g):
        self.g = g
        self.rng = random.Random(g.seed)
        self.base = PATIO_T if g.patio else 0.0
        self.P, self.D, self.R, self.F = parts(1), parts(2), parts(3), parts(4)     # lounge, details, rocks, flames
        W, Dp = g.width, g.depth
        self.xmin, self.xmax = -W / 2 + MARGIN, W / 2 - MARGIN
        self.ymax, self.ymin = Dp / 2 - MARGIN, -Dp / 2 + MARGIN
        side = min(g.side_len, self.ymax - self.ymin)
        lay = g.layout
        left, right = lay in ("L", "U"), lay == "U"
        self.runs = []
        if lay != "NONE":
            self.runs.append(Run((self.xmax, self.ymax), (-1, 0, 0), self.xmax - self.xmin, right, left))   # back
        if left:
            self.runs.append(Run((self.xmin, self.ymax), (0, -1, 0), side, True, False))
        if right:
            self.runs.append(Run((self.xmax, self.ymax - side), (0, 1, 0), side, False, True))
        self.left, self.right = left, right

    def build(self):
        g = self.g
        if g.patio:
            fu.block(self.P, (0, 0, PATIO_T / 2), (g.width, g.depth, PATIO_T), PAVING)
        for run in self.runs:
            self.bench(run)
        pit = self.pit_spot()
        if g.pit:
            self.fire_pit(pit)
        if g.chairs:
            self.chairs(pit)
        self.objects = [("Lounge", self.P, {}), ("Details", self.D, {"lod_keep": True})]
        if self.R.faces:
            self.objects.append(("Rocks", self.R, {"lod_to": 1}))
        if self.F.faces:
            self.objects.append(("Flames", self.F, {"lod_keep": True}))
        return self

    # -- benches ----------------------------------------------------------------------
    def box(self, P, run, s0, s1, t0, t1, z0, z1, mat, stone=False):
        """A box between s0..s1 along the run, t0..t1 across it, z0..z1 above the base. stone: a stone block with its
        vertical corners rounded."""
        c = run.at((s0 + s1) / 2, (t0 + t1) / 2, self.base + (z0 + z1) / 2)
        if stone:
            bg.rounded_block(P, c, run.d, run.n, s1 - s0, t1 - t0, self.base + z0, self.base + z1, mat, ROUND)
        else:
            P.box(c, run.d, run.n, s1 - s0, t1 - t0, z1 - z0, mat, uv="metric")

    def cap(self, x0, y0, x1, y1, z):
        """One limestone cap slab over x0..x1, y0..y1 (the lounge's frame), CAP_T thick from z, top edges eased."""
        outline = [Vector((x0, y0, 0)), Vector((x1, y0, 0)), Vector((x1, y1, 0)), Vector((x0, y1, 0))]
        bg.eased_solid(self.D, outline, None, z, z + CAP_T, CAP)

    def run_cap(self, run, s0, s1, t0, t1):
        p, q = run.at(s0, t0, 0), run.at(s1, t1, 0)
        self.cap(min(p.x, q.x), min(p.y, q.y), max(p.x, q.x), max(p.y, q.y), self.base + WALL_H - CAP_T)

    def caps(self, run, s0, s1, t0, t1):
        """Cap slabs about CAP_PIECE long over s0..s1, a joint between them."""
        k = max(1, round((s1 - s0) / CAP_PIECE))
        step = (s1 - s0) / k
        for i in range(k):
            self.run_cap(run, s0 + i * step + (JOINT if i else 0.0), s0 + (i + 1) * step - (JOINT if i < k - 1 else 0.0),
                         t0, t1)

    def bench(self, run):
        g = self.g
        L = run.L
        top = WALL_H - CAP_T
        # where the wall, backrest and seat start / end: a corner run's wall stops at the other wall, its seat at the
        # other seat's front; a free end has a pillar
        w0 = WALL_T if run.cs and run is not self.runs[0] else 0.0
        w1 = L - WALL_T if run.ce and run is not self.runs[0] else L
        # backrests: a corner's side run's reaches the back wall, the first run's stops at that one's face
        bt = fu.BORDER_T
        b0 = (WALL_T + bt if run is self.runs[0] else WALL_T) if run.cs else PILLAR_L
        b1 = (L - WALL_T - bt if run is self.runs[0] else L - WALL_T) if run.ce else L - PILLAR_L
        s0 = (WALL_T + SEAT_D if run is not self.runs[0] else WALL_T) if run.cs else PILLAR_L
        s1 = (L - WALL_T - SEAT_D if run is not self.runs[0] else L - WALL_T) if run.ce else L - PILLAR_L
        p0 = w0 if run.cs else PILLAR_L
        p1 = w1 if run.ce else L - PILLAR_L
        self.box(self.P, run, p0, p1, 0, WALL_T, 0, top, STONE, stone=True)                       # back wall
        # caps butt up to each other with a joint: the first run's cover the corners, the others start past them; at a
        # free end they stop at the pillar's slab
        first = run is self.runs[0]
        c0 = (-CAP_OVER if first else WALL_T + CAP_OVER + 2 * JOINT) if run.cs else PILLAR_L + 0.045 + 2 * JOINT
        c1 = (L + CAP_OVER if first else L - WALL_T - CAP_OVER - 2 * JOINT) if run.ce else L - PILLAR_L - 0.045 - 2 * JOINT
        self.caps(run, c0, c1, -CAP_OVER, WALL_T + CAP_OVER)
        # backrest and seat as the garden sofa's: a slat panel (C_oak_slats) in a thick oak border (user, 2026-11-29);
        # the backrest covers the wall from the seat up to the cap (no stone between)
        fu.bordered_panel(self.D, self.rng, run.at((b0 + b1) / 2, WALL_T + bt / 2, self.base + (SEAT_H + top) / 2),
                          run.d, Z, b1 - b0, top - SEAT_H, SLAT_PANEL, OAK)
        fu.bordered_panel(self.D, self.rng, run.at((s0 + s1) / 2, WALL_T + SEAT_D / 2, self.base + SEAT_H - bt / 2),
                          run.d, run.n, s1 - s0, SEAT_D, SLAT_PANEL, OAK)
        zf = SEAT_H - bt
        self.box(self.D, run, s0, s1, WALL_T + SEAT_D - 0.06, WALL_T + SEAT_D - 0.02, zf - 0.08, zf, STEEL)  # front rail
        k = max(2, math.ceil((s1 - s0) / 1.2) + 1)
        for i in range(k):
            s = s0 + 0.03 + i * (s1 - s0 - 0.06) / (k - 1)
            self.box(self.D, run, s - 0.02, s + 0.02, WALL_T, WALL_T + SEAT_D - 0.06, zf - 0.04, zf, STEEL)   # brackets
        self.box(self.P, run, s0, s1, WALL_T, WALL_T + SEAT_D - 0.16, 0, zf - 0.08, STONE, stone=True)   # base
        # pillars at the free ends, a step light in each end face
        for free, (a, b), end in ((not run.cs, (0, PILLAR_L), 0.0), (not run.ce, (L - PILLAR_L, L), L)):
            if not free:
                continue
            depth = WALL_T + SEAT_D + 0.03
            self.box(self.P, run, a, b, 0, depth, 0, top, STONE, stone=True)
            self.run_cap(run, a - 0.045, b + 0.045, -0.045, depth + 0.045)               # the pillar's slab
            if g.lights:
                out = -1.0 if end == 0.0 else 1.0
                face = run.at(end, depth / 2, self.base + top - 0.16)
                c = face + run.d * out * 0.02
                self.D.box(c, run.d, run.n, 0.04, 0.16, 0.06, STEEL, uv="metric")                # housing
                self.D.box(c + run.d * out * 0.005 - Z * 0.032, run.d, run.n, 0.03, 0.12, 0.006, GLOW, uv="metric")

    # -- fire pit ---------------------------------------------------------------------
    def pit_spot(self):
        x0 = self.xmin + (WALL_T + SEAT_D if self.left else 0.0)
        x1 = self.xmax - (WALL_T + SEAT_D if self.right else 0.0)
        y1 = self.ymax - (WALL_T + SEAT_D if self.runs else 0.0)
        y0 = -self.g.depth / 2
        self.open = (x0, x1, y0)                     # the chairs stay inside it
        return Vector(((x0 + x1) / 2, y1 - (y1 - y0) * 0.42, self.base))

    def fire_pit(self, c):
        g, P = self.g, self.P
        S, H, wt = g.pit_size, g.pit_height, PIT_WALL
        top = H - 0.06
        # the stone ring: its outside one block with rounded corners, its inside four faces looking in
        bg.rounded_block(P, c, X, Y, S, S, c.z, c.z + top, STONE, ROUND, top=False)
        hi = S / 2 - wt
        inner = [c + Vector((sx * hi, sy * hi, 0)) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
        u = 0.0
        for i in range(4):
            p, q = inner[i], inner[(i + 1) % 4]
            quad = [p + Z * 0.0, q + Z * 0.0, q + Z * top, p + Z * top]
            P.verts += [tuple(v) for v in quad]
            n = len(P.verts) - 4
            d = q - p
            bg._add(P, [n, n + 1, n + 2, n + 3], [(u, 0), (u + d.length, 0), (u + d.length, top), (u, top)], STONE,
                    Vector((-d.y, d.x, 0)))                                  # facing the middle
            u += d.length
        out, inn, z = S / 2 + 0.03, S / 2 - wt - 0.03, c.z + top              # four cap slabs: two long, two short
        for sy in (-1, 1):
            y0, y1 = sorted((sy * inn, sy * out))
            self.pit_cap(c.x - out, c.y + y0, c.x + out, c.y + y1, z)
            x0, x1 = sorted((sy * inn, sy * out))
            self.pit_cap(c.x + x0, c.y - inn + 2 * JOINT, c.x + x1, c.y + inn - 2 * JOINT, z)
        inner = S - 2 * wt
        bed = top - 0.1
        h = inner / 2
        P._quad([c + Vector((-h, -h, bed)), c + Vector((h, -h, bed)), c + Vector((h, h, bed)), c + Vector((-h, h, bed))],
                [(0, 0), (1, 0), (1, 1), (0, 1)], LAVA)
        n = int(inner * inner / 0.0045)
        for _ in range(n):                                                     # lava rocks, heaped to the middle
            p = Vector((self.rng.uniform(-h + 0.04, h - 0.04), self.rng.uniform(-h + 0.04, h - 0.04), 0))
            r = self.rng.uniform(0.03, 0.055)
            heap = 0.05 * (1 - max(abs(p.x), abs(p.y)) / h)
            self.rock(c + p + Vector((0, 0, bed + r * 0.4 + heap)), r)
        if g.flames:                                                           # orange tongues, yellow ones inside
            for k in range(14):
                core = k >= 9
                spread = 0.35 if core else 0.6
                p = Vector((self.rng.uniform(-h, h) * spread, self.rng.uniform(-h, h) * spread, bed + 0.05))
                hgt = self.rng.uniform(0.15, 0.3) if core else self.rng.uniform(0.22, 0.48)
                self.flame(c + p, hgt, self.rng.uniform(0.1, 0.16) if core else self.rng.uniform(0.14, 0.22),
                           CORE if core else FIRE)

    def pit_cap(self, x0, y0, x1, y1, z):
        outline = [Vector((x0, y0, 0)), Vector((x1, y0, 0)), Vector((x1, y1, 0)), Vector((x0, y1, 0))]
        bg.eased_solid(self.D, outline, None, z, z + 0.06, CAP)

    def rock(self, c, r):
        """A lumpy lava rock: an icosahedron squashed and jittered."""
        t = (1 + 5 ** 0.5) / 2
        vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
              (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
              (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
              (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        rot = Matrix.Rotation(self.rng.uniform(0, 6.3), 3, Vector((self.rng.random(), self.rng.random(), 1)).normalized())
        base = len(self.R.verts)
        for v in vs:
            q = Vector(v).normalized() * r * self.rng.uniform(0.8, 1.15)
            q = rot @ q
            q.z *= 0.65
            self.R.verts.append(tuple(c + q))
        for f in fs:
            self.R.faces.append([base + i for i in f])
            self.R.uvs.append([(0, 0), (1, 0), (0.5, 1)])
            self.R.mats.append(LAVA)

    def flame(self, c, h, w, mat=FIRE):
        """A tongue of flame: two crossed upright cards of a flame's outline (emissive, seen from both sides)."""
        sway = self.rng.uniform(-0.3, 0.3) * w
        outline = [(-0.5, 0), (-0.47, 0.22), (-0.32, 0.5), (-0.14, 0.78), (sway / w, 1.0), (0.12, 0.74), (0.3, 0.46),
                   (0.46, 0.2), (0.5, 0)]
        a0 = self.rng.uniform(0, math.pi)
        for a in (a0, a0 + math.pi / 2):
            d = Vector((math.cos(a), math.sin(a), 0))
            pts = [c + d * (u * w) + Z * (v * h) for u, v in outline]
            self.F._quad(pts, [(u + 0.5, v) for u, v in outline], mat)

    # -- chairs -----------------------------------------------------------------------
    def chairs(self, pit):
        """Armchairs on the pit's front side, facing it, spread over a quarter circle or so; kept clear of the side
        benches and on the patio (each turned to face the pit from where it ends up)."""
        g = self.g
        chair = parts(9)
        fu.armchair(chair, self.rng)
        n = g.chairs
        spread = 70.0 if n <= 2 else 55.0
        r = g.pit_size / 2 + 1.25
        for i in range(n):
            a = math.radians(-90 + (i - (n - 1) / 2) * spread)
            pos = pit + Vector((math.cos(a), math.sin(a), 0)) * r
            x0, x1, y0 = self.open
            pos.x = min(max(pos.x, x0 + 0.6), x1 - 0.6)      # a turned chair is ~0.55 m wide each way
            pos.y = max(pos.y, y0 + 0.45)
            a = math.atan2(pos.y - pit.y, pos.x - pit.x)
            M = Matrix.Translation(pos) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
            fu.merge(self.D, chair, M, {fu.SLATS: SLAT_PANEL})


def build(g):
    return Lounge(g).build()
