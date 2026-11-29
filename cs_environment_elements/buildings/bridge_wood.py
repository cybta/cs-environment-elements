"""Old weathered wooden bridge: a timber trestle. Deck boards laid across, on stringers that run straight from
one pile bent to the next (so a curved bridge is a chain of short straight spans, as timber ones are). Each bent:
a cap beam on two or three round piles, X-braced in tiers when it stands tall. Wheel guards along the deck edges,
a railing of square posts with a cap rail and a mid rail, knee braces from the cap ends to the posts.

Old and worn: boards a little uneven, sagging, some missing; piles and posts out of plumb; here and there a
mid rail gone or hanging off one end. Same timber as the old fence and the quay (fence_geom.Parts: every piece
a random stretch of a real weathered plank).

Meshes, for the LODs (lod.py): "Frame" (stringers, bents, wheel guards: every level), "Deck" (the separate
boards, LOD0-1), "DeckFar" (the deck as one slab with a picture of the boards, LOD2-3:
tools/make_bridge_textures.py) and "Railing" (LOD0-2: at LOD3 its posts would go and leave the rails floating).
"""

import math

from mathutils import Vector

from . import bridge_geom as bg
from . import fence_geom as fg
from . import quay_build as qb
from .bridge_modern import parts
from .bridge_path import UP, evenly

WOOD, DECK_LOD = 0, 1
PLANK_T = 0.06
STRINGER_W, STRINGER_H = 0.15, 0.25
CAP_W, CAP_H = 0.25, 0.22
CAP_REACH = 0.35                    # the cap runs past the deck edge (knee braces start there)
POST = 0.12
BURY = 0.5
SHEET_BOARDS = 12                   # boards in one repeat of the far-deck picture


def materials():
    from ..core import neighborhood_materials as nm
    return [fg.wood_material(), nm.ensure("C_bridge_deck_lod")]


class WoodBridge:
    def __init__(self, g, path, ground, rng):
        self.g, self.path, self.ground, self.rng = g, path, ground, rng
        self.P = parts(rng)              # frame
        self.deck = parts(rng)           # boards (LOD0-1)
        self.far = parts(rng)            # one slab (LOD2-3)
        self.rail = parts(rng)           # railing (LOD0-2)
        self.L = path.length
        self.w = g.width
        self.bents = evenly(self.L, g.bent_spacing, inset=min(0.15, self.L / 4))
        self.wear = g.wear
        self.notes = []

    def build(self):
        self.boards()
        self.far_deck()
        self.stringers()
        piles = sum(self.bent(s) for s in self.bents)
        if self.g.curbs:
            self.curbs()
        self.railing()
        self.objects = [("Frame", self.P, {}), ("Deck", self.deck, {"lod_to": 1}),
                        ("DeckFar", self.far, {"lod_from": 2}), ("Railing", self.rail, {"lod_to": 2})]
        self.notes.append(f"{len(self.bents)} bent(s), {piles} pile(s), {self.boards_laid} boards")
        return self

    # -- deck -----------------------------------------------------------------
    def boards(self):
        g, rng, w = self.g, self.rng, self.w
        s, n, laid = 0.0, 0, 0
        while s < self.L - 0.05:
            bw = min(g.plank_width * rng.uniform(0.88, 1.12), self.L - s)
            if bw < 0.06:
                break
            sc = s + bw / 2
            edge = sc < 0.5 or sc > self.L - 0.5                     # never a hole at the ends
            if edge or rng.random() >= g.missing:
                p, t, r = self.path.frame(sc)
                yaw = math.radians(rng.gauss(0.0, 0.5) * (1 + 2 * self.wear))
                ra = (r * math.cos(yaw) + Vector((t.x, t.y, 0.0)).normalized() * math.sin(yaw)).normalized()
                length = w + rng.uniform(-0.04, 0.05)
                off = rng.uniform(-0.03, 0.03)
                dz = rng.uniform(-0.012, 0.003) * (1 + 2 * self.wear)
                self.deck.box(p + ra * off + UP * (-PLANK_T / 2 + dz), ra, t, length, bw, PLANK_T)
                laid += 1
            s += bw + g.gap
            n += 1
        self.boards_laid = laid
        self.pitch = self.L / max(n, 1)

    def far_deck(self):
        """The deck as one slab for LOD2-3: the picture's boards run across, SHEET_BOARDS per repeat."""
        w = self.w
        rep = SHEET_BOARDS * self.pitch
        prof = [(-w / 2, -PLANK_T), (w / 2, -PLANK_T), (w / 2, -0.004), (-w / 2, -0.004)]
        st = self.path.stations(max_step=10.0)
        bg.sweep(self.far, self.path, st, prof, [DECK_LOD] * 4,
                 uvfn=lambda s, x, z, v: (x / w + 0.5, s / rep))

    def stringers(self):
        """Beams along the bridge, straight from bent to bent; neighbouring spans' beams lap side by side
        over the cap."""
        w = self.w
        n = max(3, round(w / 0.8) + 1)
        z = -PLANK_T - STRINGER_H / 2
        for k, (a, b) in enumerate(zip(self.bents, self.bents[1:])):
            side = STRINGER_W / 2 * (1 if k % 2 else -1)
            for i in range(n):
                x = -w / 2 + 0.2 + i * (w - 0.4) / (n - 1) + side
                p0, p1 = self.path.at(a, x, z), self.path.at(b, x, z)
                d = (p1 - p0).normalized() * 0.15
                r = self.path.frame((a + b) / 2)[2]
                self.P.beam(p0 - d, p1 + d, r, STRINGER_H, STRINGER_W)

    # -- bents ------------------------------------------------------------------
    def bent(self, s):
        """Cap beam on round piles at s, X-braced in tiers when tall -> piles placed."""
        g, rng, w = self.g, self.rng, self.w
        p, t, r = self.path.frame(s)
        th = Vector((t.x, t.y, 0.0)).normalized()
        cap_top = p.z - PLANK_T - STRINGER_H
        cap_mid = cap_top - CAP_H / 2
        self.P.box(p + UP * (cap_mid - p.z), r, th, w + 2 * CAP_REACH, CAP_W, CAP_H)
        xs = [-(w / 2 - 0.12), w / 2 - 0.12] + ([0.0] if w > 3.6 else [])
        top_z = cap_top - CAP_H + 0.04
        piles = []
        for x in xs:
            q = p + r * x
            gz = self.ground.z(q)
            if top_z - gz < 0.25:
                continue
            lean = Vector((rng.gauss(0, 0.01), rng.gauss(0, 0.01), 0.0)) * (1 + 2 * self.wear)
            rad = g.pile_radius * rng.uniform(0.9, 1.1)
            base = Vector((q.x, q.y, gz - BURY)) - lean * (top_z - gz)
            tip = Vector((q.x, q.y, top_z))
            qb.tube(self.P, rng, self.P.smooth, [base, tip], rad, segs=10, mat=WOOD, uv="plank", cap_start=False)
            piles.append((x, gz, rad))
        outer = [pl for pl in piles if abs(pl[0]) > 0.01]
        if len(outer) == 2:
            self.braces(p, r, th, outer, cap_top - CAP_H)
        return len(piles)

    def braces(self, p, r, th, piles, under_cap):
        """X braces across the bent, one board on each face, in tiers about 3 m tall."""
        (xa, ga, ra), (xb, gb, rb) = sorted(piles)
        top = under_cap - 0.12
        bottom = max(ga, gb) + 0.35
        h = top - bottom
        if h < 1.2:
            return
        tiers = max(1, math.ceil(h / 3.0))
        dh = h / tiers
        for i in range(tiers):
            za, zb = top - i * dh, top - (i + 1) * dh
            for face, (x0, x1) in ((1, (xa, xb)), (-1, (xb, xa))):
                off = th * face * (max(ra, rb) + 0.03)
                p0 = p + r * x0 + off
                p1 = p + r * x1 + off
                p0.z, p1.z = za, zb
                d = (p1 - p0).normalized() * 0.1
                self.P.beam(p0 - d, p1 + d, th, 0.2, 0.05)

    # -- edges ------------------------------------------------------------------
    def curbs(self):
        """Wheel guards: square timbers along both deck edges, straight bent to bent."""
        for sign in (-1, 1):
            x = sign * (self.w / 2 - 0.1)
            for a, b in zip(self.bents, self.bents[1:]):
                p0, p1 = self.path.at(a, x, 0.08), self.path.at(b, x, 0.08)
                r = self.path.frame((a + b) / 2)[2]
                self.P.beam(p0, p1, r, 0.16, 0.16)

    def railing(self):
        """Square posts outside the deck edge at each bent and halfway between, a cap rail along their tops,
        a mid rail on their inner face, knee braces from the cap ends up to the bent posts."""
        g, rng, w = self.g, self.rng, self.w
        stops = []
        for a, b in zip(self.bents, self.bents[1:]):
            stops.append((a, True))
            if b - a > 2.4:
                stops.append(((a + b) / 2, False))
        stops.append((self.bents[-1], True))
        bottom = -PLANK_T - STRINGER_H
        for sign in (-1, 1):
            x = sign * (w / 2 + POST / 2 + 0.01)
            tops = []
            for s, at_bent in stops:
                p, t, r = self.path.frame(s)
                th = Vector((t.x, t.y, 0.0)).normalized()
                top = g.rail_height + rng.uniform(-0.02, 0.02) * (1 + 2 * self.wear)
                lean = r * sign * rng.gauss(0, 0.012) * (1 + 2 * self.wear)
                c = p + r * x + UP * ((top + bottom) / 2) + lean * 0.5
                self.rail.box(c, (UP * (top - bottom) + lean).normalized(), th, top - bottom, POST, POST)
                tops.append(p + r * x + lean + UP * top)
                if at_bent:
                    cap_z = -PLANK_T - STRINGER_H - CAP_H / 2
                    k0 = p + r * sign * (w / 2 + CAP_REACH - 0.06) + UP * cap_z - th * 0.05 * sign
                    k1 = p + r * sign * (w / 2 + POST + 0.04) + UP * 0.45 - th * 0.05 * sign
                    self.rail.beam(k0, k1, th, 0.12, 0.06)
            for (s0, _), (s1, _), a, b in zip(stops, stops[1:], tops, tops[1:]):
                d = (b - a).normalized() * (POST / 2 + 0.02)
                rr = self.path.frame((s0 + s1) / 2)[2]
                self.rail.beam(a - d + UP * 0.03, b + d + UP * 0.03, rr, 0.06, 0.15)       # cap rail
                roll = rng.random()
                if roll < self.wear * 0.1:
                    continue                                                                  # mid rail gone
                inner = -rr * sign * (POST / 2 + 0.025)
                m0 = self.path.at(s0, x, g.rail_height * 0.5) + inner
                m1 = self.path.at(s1, x, g.rail_height * 0.5) + inner
                if roll < self.wear * 0.2:                                                    # hanging off one end
                    m1 = m1 - UP * 0.4 + (m0 - m1) * 0.08
                self.rail.beam(m0, m1, rr, 0.12, 0.045)


def build(g, path, ground, rng):
    return WoodBridge(g, path, ground, rng).build()
