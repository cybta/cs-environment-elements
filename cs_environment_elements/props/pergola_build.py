"""Free-standing garden pergola, in the modern villa terrace's look: black steel posts and a ring-beam frame, open
oak slats on top or a pitched roof like the houses' hip roofs (one face per side up to a peak with a steel finial,
eaves 35 cm out, oak boards underneath on steel hip rafters, caps along the hips).

Any number of sides (4 = square) and any diameter (across the corners); a post under every corner, and more along a
side longer than MAX_SPAN. Origin: the ground, centre; a side faces the front (-Y).

Optional wooden platform (user, 2026-11-29: "60 cm with 4 stairs; with 5 or 6 sides the stairs along the sides"): an
oak deck DECK_PAST beyond the frame, the pergola standing on it, and steps down from it: one flight across the
front (-Y) side, or a ring of steps along every side (stairs "AUTO": front on a square, every side otherwise).
Steps = the treads below the deck; the rise is the height split evenly over steps + 1.

Material slots (materials()): 0 C_villa_trim (anthracite steel: posts, base plates, frame, rafters, hub, finial),
1 C_villa_cladding (oak slats / roof underside), 2 the roof, 3 its edge strip (shingles only;
neighborhood_materials.ROOF_EDGES).

Used by the Pergola panel (props/pergola.py) and by tools/props/build_pergolas.py (the catalog's fixed pergolas).
"""

import math
import os
import random

from mathutils import Vector

from ..buildings import fence_geom as fg

STEEL, OAK, ROOF, EDGE = 0, 1, 2, 3
UP = Vector((0, 0, 1))

BEAM_W, BEAM_D = 0.12, 0.24  # frame: width, depth
POST = 0.12                  # square steel posts
PLATE, PLATE_T = 0.24, 0.012
SLAT_W, SLAT_D, PITCH = 0.04, 0.12, 0.16     # oak slats on edge, centre to centre
RAFTER_W, RAFTER_D = 0.08, 0.2
HUB_R = 0.16                 # the hub's corner radius (under the roof's peak)
OVER = 0.35                  # eaves past the frame, square to each side
ROOF_T = 0.06
MAX_SPAN = 4.0               # a side longer than this gets posts between its corners
DECK_PAST = 0.25             # the platform reaches this far past the frame (still under the eaves)
TREAD = 0.28                 # step depth
_BOARDS = None


def roofs():
    """The houses' roofs: [(key, label, material)]."""
    from ..core import neighborhood_materials as nm
    return list(nm.ROOFS + nm.SHINGLES + nm.METAL_ROOFS)


def materials(roof_mat):
    """Material names for the slots, and whether the roof has its own edge strip."""
    from ..core import neighborhood_materials as nm
    edge = nm.ROOF_EDGES.get(roof_mat, roof_mat)
    return ["C_villa_trim", "C_villa_cladding", roof_mat] + ([edge] if edge != roof_mat else []), edge != roof_mat


def oak_boards():
    """The boards of the oak cladding sheet (C_villa_cladding: upright boards with dark joints) as UV ranges in
    metres [(u0, u1)], the inner 70 % of each, found from the picture's dark joint columns (read once)."""
    global _BOARDS
    if _BOARDS is not None:
        return _BOARDS
    import bpy
    import numpy as np
    from ..core import neighborhood_materials as nm
    rec = nm.RECIPES["C_villa_cladding"]
    img = bpy.data.images.load(os.path.join(nm.TEX_DIR, rec["tex"] + "_diff.jpg"))
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3].mean(2)
    bpy.data.images.remove(img)
    col = px.mean(0)
    joint = col < (np.median(col) * 0.6)
    boards, start = [], None
    for x in range(w + 1):
        if x < w and not joint[x]:
            start = x if start is None else start
        elif start is not None:
            if x - start > w / 40:
                m = (x - start) * 0.15
                boards.append(((start + m) / w / rec["scale"], (x - m) / w / rec["scale"]))
            start = None
    _BOARDS = boards or [(0.0, 0.1)]
    return _BOARDS


def oak_slat(P, rng, center, a, b, L, W, T, mat=OAK):
    """An oak slat: a box L long along a, W wide along b, T thick along a x b, every face mapped onto one board of the
    oak cladding sheet with the grain along the slat (metric UVs would cut across the sheet's joints and stripe it).
    Also used by the modern garden furniture (tools/props/build_modern_furniture.py)."""
    first = len(P.faces)
    P.box(center, a, b, L, W, T, mat, uv="metric")
    a = a.normalized()
    c = a.cross(b).normalized()
    b = c.cross(a)
    u0, u1 = rng.choice(oak_boards())
    v_off = rng.uniform(0.0, 4.0)
    for fi in range(first, len(P.faces)):
        pts = [Vector(P.verts[i]) for i in P.faces[fi]]
        nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        across, size = (c, T) if abs(nrm.dot(b)) > 0.9 else (b, W)
        uvs = []
        for p in pts:
            d = p - Vector(center)
            uvs.append((u0 + (u1 - u0) * (d.dot(across) / size + 0.5), v_off + d.dot(a)))
        P.uvs[fi] = uvs


def corners(n, R):
    """Corners of a regular n-gon of corner radius R, counter-clockwise, one side facing -Y."""
    return [Vector((R * math.cos(a), R * math.sin(a), 0.0))
            for a in (-math.pi / 2 + math.pi / n + 2 * math.pi * k / n for k in range(n))]


class Pergola:
    def __init__(self, sides, diameter, clear=2.5, top="ROOF", pitch=30.0, edge=False, seed=1,
                 platform=0.0, steps=3, stairs="AUTO"):
        self.n, self.R = sides, diameter / 2
        self.clear, self.top_kind, self.pitch = clear, top, pitch
        self.top = clear + BEAM_D
        self.edge_slot = EDGE if edge else ROOF
        self.P = fg.Parts(random.Random(seed))
        self.P.smooth = []
        self.rng = random.Random(5)              # slats: which board of the sheet, where along it
        half = math.pi / self.n
        self.apo = self.R * math.cos(half)       # centre to the middle of a side
        self.platform, self.steps = platform, steps
        self.stairs = stairs if stairs != "AUTO" else ("FRONT" if sides == 4 else "ALL")

    def build(self):
        apo = self.apo
        self.frame(corners(self.n, self.R), corners(self.n, self.R * (apo - BEAM_W) / apo))
        self.posts()
        if self.top_kind == "ROOF":
            self.roof()
        else:
            self.slats(corners(self.n, self.R * (apo - BEAM_W) / apo))
        if self.platform > 0:
            h = self.platform
            self.P.verts = [(x, y, z + h) for x, y, z in self.P.verts]      # the pergola stands on the deck
            self.deck()
        return self

    # -- platform -----------------------------------------------------------------------
    def solid(self, ring, z, along):
        """An upright oak block on `ring` (xy points, counter-clockwise) from the ground to z: boards on top running
        along `along`, level boards round the sides (no bottom)."""
        P = self.P
        across = Vector((along.y, -along.x, 0.0))
        top = [Vector((p.x, p.y, z)) for p in ring]
        P.poly(top, OAK)
        P.uvs[-1] = [(p.dot(across), p.dot(along)) for p in top]
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            quad = [Vector((a.x, a.y, 0.0)), Vector((b.x, b.y, 0.0)), Vector((b.x, b.y, z)), Vector((a.x, a.y, z))]
            d = (b - a).normalized()
            P.poly(quad, OAK)
            P.uvs[-1] = [(q.z, q.dot(d)) for q in quad]

    def deck(self):
        """The platform, and its steps: across the front side, or round every side (mitred at the corners)."""
        n, h, half = self.n, self.platform, math.pi / self.n
        a0 = self.apo + DECK_PAST
        front = Vector((1.0, 0.0, 0.0))
        self.solid(corners(n, a0 / math.cos(half)), h, front)
        rise = h / (self.steps + 1)
        for k in range(1, self.steps + 1):
            z = h - k * rise
            if self.stairs == "FRONT":
                w = a0 * math.tan(half)                       # half the deck's front side
                y0, y1 = -(a0 + k * TREAD), -(a0 + (k - 1) * TREAD)
                ring = [Vector((-w, y0, 0)), Vector((w, y0, 0)), Vector((w, y1, 0)), Vector((-w, y1, 0))]
                self.solid(ring, z, front)
            else:
                inner = corners(n, (a0 + (k - 1) * TREAD) / math.cos(half))
                outer = corners(n, (a0 + k * TREAD) / math.cos(half))
                for i in range(n):
                    j = (i + 1) % n
                    self.solid([outer[i], outer[j], inner[j], inner[i]], z, (outer[j] - outer[i]).normalized())

    # -- frame, posts ------------------------------------------------------------------
    def frame(self, outer, inner):
        """A ring beam: one mitred prism per side between the outer and inner polygon."""
        n = len(outer)
        for i in range(n):
            j = (i + 1) % n
            ring = [outer[i], outer[j], inner[j], inner[i]]
            self.P.prism([(p.x, p.y) for p in ring], [self.clear] * 4, [self.top] * 4, STEEL)

    def post(self, at, b):
        """A post from the ground to the frame, its faces square to the horizontal unit b, on a base plate."""
        P = self.P
        P.box(Vector((at.x, at.y, PLATE_T / 2)), b, b.cross(UP), PLATE, PLATE, PLATE_T, STEEL, uv="metric")
        P.box(Vector((at.x, at.y, self.clear / 2)), UP, b, self.clear, POST, POST, STEEL, uv="metric")

    def posts(self):
        """Under the frame's centre line: one at every corner (square to the sides on a square, turned to the centre
        otherwise), and evenly between the corners on a side longer than MAX_SPAN."""
        line = corners(self.n, self.R * (self.apo - BEAM_W / 2) / self.apo)
        for i, c in enumerate(line):
            self.post(c, Vector((1, 0, 0)) if self.n == 4 else c.normalized())
            d = line[(i + 1) % self.n] - c
            k = math.ceil(d.length / MAX_SPAN - 1e-6) - 1
            for j in range(1, k + 1):
                self.post(c + d * (j / (k + 1)), d.normalized())

    # -- open top --------------------------------------------------------------------------
    def slat(self, center, a, b, L):
        oak_slat(self.P, self.rng, center, a, b, L, SLAT_W, SLAT_D, OAK)

    def slats(self, inner):
        """Oak slats along X inside the frame, tops flush with it, each as long as the frame lets it be."""
        ys = [p.y for p in inner]
        y_lo, y_hi = min(ys), max(ys)
        n = int((y_hi - y_lo - SLAT_W) // PITCH)
        y0 = (y_lo + y_hi) / 2 - (n - 1) * PITCH / 2
        for k in range(n):
            y = y0 + k * PITCH
            spans = [_chord(inner, y + e) for e in (-SLAT_W / 2, SLAT_W / 2)]
            if None in spans:
                continue
            x0, x1 = max(s[0] for s in spans), min(s[1] for s in spans)
            if x1 - x0 > 0.1:
                self.slat(Vector(((x0 + x1) / 2, y, self.top - SLAT_D / 2)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                          x1 - x0)

    # -- roof -----------------------------------------------------------------------------
    def roof(self):
        """A pitched roof over the frame, as the houses' hip roofs: one sloping face per side meeting at a peak, the
        eaves OVER past the frame. Tiles / shingles / metal on top, oak boards underneath, the eave edges in the
        roof's edge strip (UVs as buildings/roof_edge), a cap along every hip, steel hip rafters from the frame's
        corners to a hub under the peak, a steel finial on it."""
        P, n, R = self.P, self.n, self.R
        half = math.pi / n
        tn = math.tan(math.radians(self.pitch))
        apo = self.apo
        apo_e = apo + OVER
        z_e = self.top - OVER * tn                         # the underside meets the frame's outer top edge
        dt = ROOF_T / math.cos(math.radians(self.pitch))   # the top skin = the underside lifted straight up
        lo = [e + UP * z_e for e in corners(n, apo_e / math.cos(half))]
        hi = [p + UP * dt for p in lo]
        peak = UP * (z_e + apo_e * tn)
        for i in range(n):
            j = (i + 1) % n
            P.poly([hi[i], hi[j], peak + UP * dt], ROOF)
            P.poly([peak, lo[j], lo[i]], OAK)
            P.poly([lo[i], lo[j], hi[j], hi[i]], self.edge_slot)
            t = (lo[j] - lo[i]).normalized()
            P.uvs[-1] = [(lo[i].dot(t), 0.0), (lo[j].dot(t), 0.0), (hi[j].dot(t), 1.0), (hi[i].dot(t), 1.0)]
            hip = (peak + UP * dt) - hi[i]                 # hip cap: a ridge of roofing along the hip
            a = hip.normalized()
            b = a.cross(UP).normalized()
            P.box(hi[i] + hip * 0.5 + a.cross(b).normalized() * -0.025, a, b, hip.length, 0.14, 0.05, ROOF,
                  uv="metric")

        def hip_under(r):                                  # the underside's height over a hip, r from the centre
            return z_e + (apo_e - r * math.cos(half)) * tn

        r0 = R * (apo - BEAM_W / 2) / apo                  # rafters: the frame's corner -> the hub
        r1 = HUB_R
        for c in corners(n, 1.0):
            A = c * r0 + UP * (hip_under(r0) - RAFTER_D / 2)
            B = c * r1 + UP * (hip_under(r1) - RAFTER_D / 2)
            a = (B - A).normalized()
            P.box((A + B) / 2, a, c.cross(UP), (B - A).length, RAFTER_W, RAFTER_D, STEEL, uv="metric")
        hub = [(p.x, p.y) for p in corners(n, HUB_R)]
        P.prism(hub, [hip_under(HUB_R) - RAFTER_D - 0.1] * n, [hip_under(HUB_R)] * n, STEEL)
        fin = [(p.x, p.y) for p in corners(n, 0.05)]
        P.prism(fin, [peak.z] * n, [peak.z + dt + 0.3] * n, STEEL)


def _chord(poly, y):
    """x-range where the level line at y crosses a convex polygon, or None."""
    xs = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a.y - y) * (b.y - y) <= 0 and abs(b.y - a.y) > 1e-9:
            xs.append(a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def build(sides, diameter, clear=2.5, top="ROOF", roof_mat="C_roof_red", pitch=30.0, seed=1,
          platform=0.0, steps=3, stairs="AUTO"):
    """-> (Parts with .smooth, material names). platform: the deck's height (0 = none)."""
    names, edge = materials(roof_mat)
    return Pergola(sides, diameter, clear, top, pitch, edge, seed, platform, steps, stairs).build().P, names


def side_length(sides, diameter):
    return diameter * math.sin(math.pi / sides)
