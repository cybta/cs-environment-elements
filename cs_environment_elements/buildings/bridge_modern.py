"""Modern concrete road bridge: one or two lanes of asphalt with painted lines, kerbs and sidewalks (or concrete
safety barriers where there is no sidewalk), steel railings, street lamps, a box girder under the deck,
hammerhead piers as many as the span needs, and abutments where the ends meet the banks.

Cross section (x to the right of the curve, z up from the road surface; the curve is the road's centre line):

      railing                                                      railing
        ||  edge beam                                    edge beam  ||
        ##______ sidewalk _               _ sidewalk ______##
        ##                |_____ road ___|                  ##     (kerbs 18 cm)
        ##________________________________________________##
                  \\__                              __/            deck slab, thicker toward the girder
                     \\_____ box girder ___________/

Two-way: two lanes, a centre line (dashed, solid or double) and edge lines. One-way: one lane, edge lines and
arrows painted along the direction of the curve (start -> end).

Meshes, by what the LODs (lod.py) do with them:
  Bridge   piers and abutments: every level
  Deck     deck + lines, cut into sections every 2.5 degrees of turn: LOD0-1
  DeckFar  the same every 7 degrees (a stand-in, LOD2-3; only when the bridge curves enough to differ)
  Railing  posts and rails: LOD0-2 (at LOD3 the posts would go and leave the rails floating)
  Lamps    every part kept at every level (lod_keep), so no head is left without its pole
The lines follow the deck's own sections (the polyline through them), never the curve between: on a dip
the curve runs below the deck's straight pieces and would hide the lines.
"""

import math

from mathutils import Vector

from . import bridge_geom as bg
from . import fence_geom as fg
from . import quay_build as qb
from .bridge_path import UP, Path, evenly

MAT_NAMES = ("C_wall_concrete", "C_asphalt", "C_sidewalk", "C_curb", "C_line_white", "C_bridge_steel",
             "C_lamp_glow", "C_villa_trim")
CONC, ASPH, WALK, CURB, LINE, STEEL, GLOW, DARK = range(8)

KERB_H = 0.18
EDGE_W, EDGE_UP = 0.4, 0.12          # edge beam outside a sidewalk: width, height above the walk
SLAB_EDGE, SLAB_ROOT = 0.45, 0.6     # deck slab depth under the road: at the outer edge, at the girder
SHOULDER = 0.5                       # road past the outer lane line
LINE_W, LINE_IN, LINE_Z = 0.15, 0.3, 0.006
DASH, DASH_GAP = 3.0, 6.0
# New Jersey safety barrier, (out from the road edge, up), ending on its flat top
BARRIER = ((0.05, 0.075), (0.2, 0.33), (0.26, 0.85), (0.5, 0.85))
CAP_H, CAP_W = 1.0, 1.6              # pier cap (hammerhead): height, thickness along the road
BURY = 0.6                           # piers and abutments reach this far into the ground
ARROW = ((0.0, -0.13), (3.2, -0.13), (3.2, -0.5), (5.0, 0.0), (3.2, 0.5), (3.2, 0.13), (0.0, 0.13))


def parts(rng):
    P = fg.Parts(rng)
    P.smooth = []
    return P


def materials():
    from ..core import neighborhood_materials as nm
    return [nm.ensure(n) for n in MAT_NAMES]


LAMP_H, LAMP_REACH = 8.0, 1.7


def street_lamp(P, rng, base, out, along, double=False, mats=(STEEL, DARK, GLOW)):
    """The bridge's street lamp standing at `base`: a base plate, a round steel pole, an arm bending out toward the
    horizontal unit `out` (`along` = the other horizontal axis), a flat dark head with its glowing lens under it.
    `double`: a second arm and head the other way (a median lamp). The Props section's street lamps are built with
    it too (tools/props/build_street_lamps.py), so they are the bridge's lamp. `mats`: (steel, dark, glow) slots."""
    steel, dark, glow = mats
    base, out, along = Vector(base), Vector(out).normalized(), Vector(along).normalized()
    P.box(base + UP * 0.01, UP, along, 0.02, 0.32, 0.32, dark, uv="metric")              # base plate
    top = base + UP * LAMP_H
    start = base
    if double:                                    # the pole up to under the bend, each arm on from there
        start = top - UP * 0.6                    # just under where the bends start: little shared tube
        qb.tube(P, rng, P.smooth, [base, start], 0.075, segs=10, mat=steel, cap_end=False)
    for o in ((out, -out) if double else (out,)):
        path = qb.fillet([start, top - UP * 0.4, top + o * 0.3, top + o * LAMP_REACH], 0.5)
        qb.tube(P, rng, P.smooth, path, 0.075, segs=10, mat=steel, cap_start=not double)
        head = top + o * (LAMP_REACH + 0.3) - UP * 0.02
        P.box(head, o, along, 0.75, 0.3, 0.12, dark, uv="metric")
        P.box(head - UP * 0.065, o, along, 0.6, 0.22, 0.012, glow, uv="metric")


class ModernBridge:
    def __init__(self, g, path, ground, rng):
        self.g, self.path, self.ground, self.rng = g, path, ground, rng
        self.P = parts(rng)              # piers, abutments
        self.L = path.length
        lanes = 2 if g.lanes == "TWO_WAY" else 1
        self.rh = lanes * g.lane_width / 2 + SHOULDER                  # road half width
        both = {"BOTH": (True, True), "LEFT": (True, False), "RIGHT": (False, True), "NONE": (False, False)}
        left, right = both[g.sidewalks]
        self.walk = {-1: left, 1: right}
        self.edge = {s: self.rh + (g.sidewalk_width + EDGE_W if self.walk[s] else BARRIER[-1][0]) for s in (-1, 1)}
        self.D = max(g.deck_depth, SLAB_ROOT + 0.3)
        self.g_top = min(self.edge.values()) * 0.55                     # box girder half widths
        self.g_bot = self.g_top - 0.25 * (self.D - SLAB_ROOT)
        self.piers = evenly(self.L, g.span)[1:-1]
        self.section_ring, self.section_mats = self.section()
        self.notes = []

    def build(self):
        fine = self.path.stations(max_step=10.0, extra=self.piers)
        coarse = self.path.stations(max_step=10.0, turn=7.0, extra=self.piers)
        self.objects = [("Bridge", self.P, {})]
        if len(coarse) < len(fine):
            self.objects += [("Deck", self.deck(fine), {"lod_to": 1}), ("DeckFar", self.deck(coarse), {"lod_from": 2})]
        else:
            self.objects.append(("Deck", self.deck(fine), {}))
        rail = parts(self.rng)
        for sign in (-1, 1):
            self.railing(rail, sign)
        self.objects.append(("Railing", rail, {"lod_to": 2}))
        if self.g.lamps:
            lamps = parts(self.rng)
            self.lamps(lamps)
            self.objects.append(("Lamps", lamps, {"lod_keep": True}))
        built = sum(self.pier(s) for s in self.piers)
        self.abutment(0.0, 1.0)
        self.abutment(self.L, -1.0)
        self.notes.append(f"{built} pier(s)")
        return self

    # -- deck -----------------------------------------------------------------
    def half(self, sign):
        """One side of the section from the road's centre out and round under to the girder's middle ->
        (points, edge materials), x mirrored for the left."""
        rh, g = self.rh, self.g
        pts, mats = [(0.0, 0.0)], []

        def to(x, z, mat):
            pts.append((x, z))
            mats.append(mat)

        to(rh, 0.0, ASPH)
        if self.walk[sign]:
            top = KERB_H + EDGE_UP
            to(rh, KERB_H, CURB)
            to(rh + g.sidewalk_width, KERB_H, WALK)
            to(rh + g.sidewalk_width, top, CONC)
            to(self.edge[sign], top, CONC)
        else:
            for bx, bz in BARRIER:
                to(rh + bx, bz, CONC)
        to(self.edge[sign], -SLAB_EDGE, CONC)
        to(self.g_top, -SLAB_ROOT, CONC)
        to(self.g_bot, -self.D, CONC)
        to(0.0, -self.D, CONC)
        return [(x * sign, z) for x, z in pts], mats

    def section(self):
        """The whole deck section as one closed ring -> (points, edge materials): the right half from the
        girder's bottom up and in to the road's centre, then the left half out and down."""
        rp, rm = self.half(1)
        lp, lm = self.half(-1)
        m = len(rp) - 1
        return rp[::-1] + lp[1:-1], [rm[m - 1 - i] for i in range(m)] + lm

    def deck(self, stations):
        """The deck cut at `stations`, with its lines on top -> Parts."""
        P = parts(self.rng)
        bg.sweep(P, self.path, stations, self.section_ring, self.section_mats)
        self.markings(P, Path([self.path.point(s) for s in stations]))
        return P

    @staticmethod
    def strip(P, dp, s0, s1, x, w=LINE_W):
        """A painted line from s0 to s1 along the deck polyline `dp`, cut at every one of its corners."""
        st = [s0] + [c for c in dp.cum if s0 + 0.01 < c < s1 - 0.01] + [s1]
        bg.sweep(P, dp, st, [(x + w / 2, LINE_Z), (x - w / 2, LINE_Z)], [LINE], closed=False)

    def markings(self, P, dp):
        g, L = self.g, dp.length
        for sign in (-1, 1):
            self.strip(P, dp, 0.0, L, sign * (self.rh - LINE_IN))
        if g.lanes == "TWO_WAY":
            if g.centre_line == "DASHED":
                n = max(1, round((L + DASH_GAP) / (DASH + DASH_GAP)))
                pitch = (L + DASH_GAP) / n                              # whole dashes from end to end
                for i in range(n):
                    self.strip(P, dp, i * pitch, i * pitch + pitch - DASH_GAP, 0.0)
            elif g.centre_line == "SOLID":
                self.strip(P, dp, 0.0, L, 0.0)
            else:
                for x in (-0.12, 0.12):
                    self.strip(P, dp, 0.0, L, x, 0.12)
        elif g.arrows and L > 12.0:
            for s in evenly(L - 12.0, 30.0):
                bg.flat(P, dp, 6.0 + s - 2.5, ARROW, LINE_Z, LINE)

    # -- railings, lamps ------------------------------------------------------------
    def rail_base(self, sign):
        """(x of the railing's centre line, z of what it stands on)."""
        if self.walk[sign]:
            return sign * (self.edge[sign] - EDGE_W / 2), KERB_H + EDGE_UP
        return sign * (self.rh + (BARRIER[-2][0] + BARRIER[-1][0]) / 2), BARRIER[-1][1]

    def bar(self, P, x, z, w, h, mat=STEEL):
        st = self.path.stations(0.08, self.L - 0.08, max_step=10.0, turn=4.0)
        prof = [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]
        bg.sweep(P, self.path, st, prof, [mat] * 4)

    def railing(self, P, sign):
        """Pedestrian railing on the edge beam (posts every ~2 m, a flat handrail, three rails), or a single
        steel rail on posts along the top of a safety barrier."""
        x, z0 = self.rail_base(sign)
        walk = self.walk[sign]
        height, spacing = (1.1, 2.0) if walk else (0.35, 2.5)
        for s in evenly(self.L, spacing, inset=0.2):
            p, t, r = self.path.frame(s)
            th = Vector((t.x, t.y, 0.0)).normalized()
            c = p + r * x + UP * (z0 + height / 2)
            P.box(c, UP, th, height, 0.1, 0.06, STEEL, uv="metric")
        if walk:
            self.bar(P, x, z0 + height + 0.03, 0.12, 0.06)
            for h in (0.25, 0.55, 0.85):
                self.bar(P, x, z0 + h, 0.04, 0.04)
        else:
            self.bar(P, x, z0 + height + 0.04, 0.1, 0.08)

    def lamps(self, P):
        L = self.L
        if L < 8.0:
            return
        end = min(6.0, L / 4)
        for i, s in enumerate(evenly(L - 2 * end, self.g.lamp_spacing)):
            self.lamp(P, s + end, (1, -1)[i % 2])

    def lamp(self, P, s, sign):
        """A street lamp on the railing line, its arm reaching out over the road (street_lamp)."""
        x, z0 = self.rail_base(sign)
        p, t, r = self.path.frame(s)
        th = Vector((t.x, t.y, 0.0)).normalized()
        street_lamp(P, self.rng, p + r * x + UP * z0, -r * sign, th)

    # -- piers, abutments ----------------------------------------------------------
    def pier(self, s):
        """A hammerhead pier under the girder at s: a cap beam across and one rounded column down into the
        ground -> 1, or 0 where the deck is too close to the ground for one."""
        p, t, r = self.path.frame(s)
        th = Vector((t.x, t.y, 0.0)).normalized()
        cap_top = p.z - self.D
        across = self.g_bot * 1.4
        thick = 1.2 if self.g.lanes == "TWO_WAY" else 1.0
        ground = self.ground.lowest([p + r * u for u in (-across / 2, 0.0, across / 2)])
        col_top = cap_top - CAP_H
        if col_top - ground < 0.3:
            return 0
        cap_len = 2 * self.g_bot + 0.8
        bg.rounded_block(self.P, p, r, th, cap_len, CAP_W, cap_top - CAP_H, cap_top, CONC, 0.06)   # corners rounded
        rad = thick / 2
        hl = max(across / 2 - rad, 0.05)
        seg = 8
        ring = []
        for k in range(seg + 1):                                        # right end, then left end (CCW)
            a = -math.pi / 2 + math.pi * k / seg
            ring.append(p + r * (hl + rad * math.cos(a)) + th * (rad * math.sin(a)))
        for k in range(seg + 1):
            a = math.pi / 2 + math.pi * k / seg
            ring.append(p + r * (-hl + rad * math.cos(a)) + th * (rad * math.sin(a)))
        rounds = set(range(seg)) | set(range(seg + 1, 2 * seg + 1))
        bg.prism(self.P, ring, ground - BURY, col_top, CONC, self.P.smooth, rounds, top=False)
        return 1

    def abutment(self, s, inward):
        """The block a deck end rests on, reaching back into the bank; none where the bank is up at the deck."""
        p, t, r = self.path.frame(s)
        th = Vector((t.x, t.y, 0.0)).normalized() * inward
        back, front = 1.5, 1.0
        x0, x1 = -self.edge[-1] - 0.2, self.edge[1] + 0.2
        corners = [p + th * a + r * x for a in (-back, front) for x in (x0, x1)]
        ground = self.ground.lowest(corners + [p])
        top = p.z - SLAB_ROOT - 0.02
        if top - ground < 0.2:
            return
        h = top - ground + BURY
        c = p + th * ((front - back) / 2) + r * ((x0 + x1) / 2)
        bg.rounded_block(self.P, c, r, th, x1 - x0, back + front, top - h, top, CONC, 0.06)


def build(g, path, ground, rng):
    """-> builder with .objects [(label, Parts, custom properties)] and .notes; materials()."""
    return ModernBridge(g, path, ground, rng).build()
