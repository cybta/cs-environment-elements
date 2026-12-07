"""The lot as a plan for laying out a West Side yard (user, 2026-12-06: "let's do all the others", lots C4..C20):
the fence outline, its gates, the cottage's footprint (read off houses/<cottage>.blend), the road file's trees and
rocks, and an occupancy grid (10 cm) of what is taken. west/yard_groups.py places groups of pieces on it.

Cottage space (m): front, the veranda, to -Y. Rotations in degrees, 0 = the piece's front to -Y.
"""
import math

import numpy as np
import bpy

RES = 0.1
FENCE_GAP = 0.15          # nothing nearer the fence line than this (the fence's own posts and rails)
HOUSE_GAP = 0.35


def face_rot(fx, fy):
    """The rotation (deg) that turns a piece's front (-Y) to the direction (fx, fy)."""
    return math.degrees(math.atan2(fx, -fy))


def rot2(x, y, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def _seg_dist(X, Y, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]
    L2 = ex * ex + ey * ey
    t = np.clip(((X - a[0]) * ex + (Y - a[1]) * ey) / L2, 0, 1)
    return np.hypot(X - a[0] - t * ex, Y - a[1] - t * ey)


def _inside(X, Y, poly):
    ins = np.zeros(np.shape(X), bool)
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k], poly[k - 1]
        cross = (ay > Y) != (by > Y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = ax + (Y - ay) * (bx - ax) / (by - ay)
        ins ^= cross & (X < xi)
    return ins


class Edge:
    def __init__(self, a, b, poly):
        self.a, self.b = a, b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        self.len = L
        self.d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (-self.d[1], self.d[0])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if not _inside(np.array([mid[0] + n[0] * 0.3]), np.array([mid[1] + n[1] * 0.3]), poly)[0]:
            n = (-n[0], -n[1])
        self.n = n                                   # inward
        self.mid = mid
        if abs(n[1]) >= abs(n[0]):
            self.side = "front" if n[1] > 0 else "back"
        else:
            self.side = "left" if n[0] > 0 else "right"
        self.rot = face_rot(*n)                      # a piece backed onto this fence, facing into the lot

    def point(self, t):
        return self.a[0] + (self.b[0] - self.a[0]) * t, self.a[1] + (self.b[1] - self.a[1]) * t


class Opening:
    """A way into the lot: a gate (one leaf or two) or a door, and the swing of its leaves."""
    def __init__(self, leaves, edge):
        pts = []
        for g in leaves:
            hx, hy = g["hinge"][:2]
            w = g["dims"][0]
            pts += [(hx, hy), (hx + w * math.cos(g["rot"]), hy + w * math.sin(g["rot"]))]
        d = edge.d
        ts = [p[0] * d[0] + p[1] * d[1] for p in pts]
        lo, hi = pts[ts.index(min(ts))], pts[ts.index(max(ts))]
        self.a, self.b = lo, hi
        self.mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
        self.width = math.hypot(hi[0] - lo[0], hi[1] - lo[1])
        self.d, self.n, self.edge = d, edge.n, edge
        self.leaves = [(g["hinge"][0], g["hinge"][1], g["dims"][0]) for g in leaves]
        self.kind = "gate" if self.width > 2.4 else "door"
        self.names = [g["name"] for g in leaves]


class Plan:
    def __init__(self, lot, cottage):
        self.lot = lot
        self.poly = [tuple(p) for p in lot["outline"]]
        xs, ys = [p[0] for p in self.poly], [p[1] for p in self.poly]
        self.x0, self.y0 = min(xs) - 1.0, min(ys) - 1.0
        nx, ny = int((max(xs) + 1.0 - self.x0) / RES) + 1, int((max(ys) + 1.0 - self.y0) / RES) + 1
        gx = self.x0 + (np.arange(nx) + 0.5) * RES
        gy = self.y0 + (np.arange(ny) + 0.5) * RES
        self.X, self.Y = np.meshgrid(gx, gy)
        self.edges = [Edge(self.poly[k - 1], self.poly[k], self.poly) for k in range(len(self.poly))]
        self.edges = [e for e in self.edges if e.len > 0.5]
        ins = _inside(self.X, self.Y, self.poly)
        dist = np.min([_seg_dist(self.X, self.Y, e.a, e.b) for e in self.edges], axis=0)
        self.dfence = np.where(ins, dist, 0.0)
        self.free = ins & (dist > FENCE_GAP)
        self.inside_mask = ins
        self.bands = []                     # the drive, the walk: (a, b, width)
        self._house(cottage)
        self._near()
        self._openings()
        self.items = []                     # (label, kind, corners or circle) for the plan picture
        self.trees = []                     # (x, y, canopy)
        self.anchors = {}                   # group name -> (x, y)

    # ---------------------------------------------------------------- the cottage
    def _house(self, cot):
        def rect(suffix):
            o = bpy.data.objects.get(cot + suffix)
            if o is None:
                return None
            from mathutils import Vector
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            return [min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)]
        walls = rect("_GF_Walls") or rect("_Casings")
        deck = rect("_VerandaDeck") or [walls[0], walls[1], walls[2] - 1.5, walls[2]]
        steps = rect("_VerandaStringers") or rect("_VerandaSteps")
        self.walls = walls
        self.veranda = deck
        self.body = [min(walls[0], deck[0]), max(walls[1], deck[1]), min(walls[2], deck[2]), walls[3]]
        self.steps = steps
        self.foot = ((steps[0] + steps[1]) / 2, steps[2] - 0.3) if steps else (0.0, self.body[2] - 0.6)
        g = HOUSE_GAP
        b = self.body
        self.block_rect(b[0] - g, b[1] + g, b[2] - g, b[3] + g)
        if steps:
            self.block_rect(steps[0] - 0.3, steps[1] + 0.3, steps[2] - 0.6, steps[3])

    def house_dist(self, x, y):
        b = self.body
        return math.hypot(max(b[0] - x, 0, x - b[1]), max(b[2] - y, 0, y - b[3]))

    def region(self, x, y):
        b = self.body
        ex = {"left": b[0] - x, "right": x - b[1], "front": b[2] - y, "back": y - b[3]}
        k = max(ex, key=ex.get)
        return k if ex[k] > 0 else "house"

    # ---------------------------------------------------------------- what is round the lot
    def _near(self):
        self.near = []
        for o in self.lot.get("near", []):
            x, y = o["at"][:2]
            c = o["coll"]
            if c == "ON Trees":
                r, canopy = 1.3, 4.5
            elif c == "ON Rocks":
                r, canopy = 0.9, 0
            elif c == "ON Street":
                r, canopy = 0.6, 0
            else:
                continue
            self.near.append((o["name"], x, y, r, canopy))
            self.block_disc(x, y, r)

    def _openings(self):
        leaves = []
        for g in self.lot.get("gates", []):
            hx, hy = g["hinge"][:2]
            w = g["dims"][0]
            ex, ey = hx + w * math.cos(g["rot"]), hy + w * math.sin(g["rot"])
            if self.boundary_dist(hx, hy) < 0.7 and self.boundary_dist(ex, ey) < 0.7:
                leaves.append((g, (hx, hy), (ex, ey)))
        groups = []
        for lf in leaves:                       # two leaves meeting = one opening
            for grp in groups:
                if any(math.dist(p, q) < 0.6 for o in grp for p in o[1:] for q in lf[1:]):
                    grp.append(lf)
                    break
            else:
                groups.append([lf])
        self.openings = []
        for grp in groups:
            mx = sum(p[0] for lf in grp for p in lf[1:]) / (2 * len(grp))
            my = sum(p[1] for lf in grp for p in lf[1:]) / (2 * len(grp))
            edge = min(self.edges, key=lambda e: float(_seg_dist(np.array(mx), np.array(my), e.a, e.b)))
            self.openings.append(Opening([lf[0] for lf in grp], edge))
        self.openings.sort(key=lambda o: -o.width)
        self.main = self.openings[0] if self.openings else None
        for op in self.openings:
            for hx, hy, w in op.leaves:                       # the leaves swing in
                self.block_disc(hx, hy, w + 0.25)
            L, W = (7.0, op.width + 0.6) if op.kind == "gate" else (2.0, 1.4)
            self.block_band(op.mid, (op.mid[0] + op.n[0] * L, op.mid[1] + op.n[1] * L), W)
        if self.main:                                         # the walk from the steps to the way in
            m = self.main.mid
            inner = (m[0] + self.main.n[0] * 1.0, m[1] + self.main.n[1] * 1.0)
            self.block_band(self.foot, inner, 1.3)

    def clear_of_bands(self, x, y):
        return all(float(_seg_dist(np.array(x), np.array(y), a, b)) > w / 2 for a, b, w in self.bands)

    def boundary_dist(self, x, y):
        return min(float(_seg_dist(np.array(x), np.array(y), e.a, e.b)) for e in self.edges)

    # ---------------------------------------------------------------- the grid
    def _window(self, x0, x1, y0, y1):
        i0 = max(int((x0 - self.x0) / RES), 0)
        i1 = min(int((x1 - self.x0) / RES) + 2, self.X.shape[1])
        j0 = max(int((y0 - self.y0) / RES), 0)
        j1 = min(int((y1 - self.y0) / RES) + 2, self.X.shape[0])
        return slice(j0, j1), slice(i0, i1)

    def block_rect(self, x0, x1, y0, y1):
        w = self._window(x0, x1, y0, y1)
        X, Y = self.X[w], self.Y[w]
        self.free[w] &= ~((X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1))

    def block_disc(self, x, y, r):
        w = self._window(x - r, x + r, y - r, y + r)
        self.free[w] &= np.hypot(self.X[w] - x, self.Y[w] - y) > r

    def block_band(self, a, b, width):
        self.bands.append((a, b, width))
        x0, x1 = min(a[0], b[0]) - width, max(a[0], b[0]) + width
        y0, y1 = min(a[1], b[1]) - width, max(a[1], b[1]) + width
        w = self._window(x0, x1, y0, y1)
        self.free[w] &= _seg_dist(self.X[w], self.Y[w], a, b) > width / 2

    def obb_cells(self, x, y, rot, rect, grow=0.0):
        """The window and mask of grid cells inside a rotated rectangle (`rect`: local x0, x1, y0, y1)."""
        x0, x1, y0, y1 = rect[0] - grow, rect[1] + grow, rect[2] - grow, rect[3] + grow
        corners = [rot2(px, py, rot) for px in (x0, x1) for py in (y0, y1)]
        cx = [x + c[0] for c in corners]
        cy = [y + c[1] for c in corners]
        if min(cx) < self.x0 or min(cy) < self.y0 or max(cx) > self.X[0, -1] or max(cy) > self.Y[-1, 0]:
            return None, None
        w = self._window(min(cx), max(cx), min(cy), max(cy))
        dx, dy = self.X[w] - x, self.Y[w] - y
        lx, ly = rot2(dx, dy, -rot)
        m = (lx >= x0) & (lx <= x1) & (ly >= y0) & (ly <= y1)
        return w, m

    def fits(self, x, y, rot, rect, grow=0.0):
        w, m = self.obb_cells(x, y, rot, rect, grow)
        if w is None:
            return False
        if not m.any():                                    # thinner than a cell: its middle
            j, i = int((y - self.y0) / RES), int((x - self.x0) / RES)
            return 0 <= j < self.free.shape[0] and 0 <= i < self.free.shape[1] and bool(self.free[j, i])
        return bool(self.free[w][m].all())

    def take(self, x, y, rot, rect, grow=0.0, label="", kind="item"):
        w, m = self.obb_cells(x, y, rot, rect, grow)
        if w is not None:
            sub = self.free[w]
            sub[m] = False
            self.free[w] = sub
        corners = [rot2(px, py, rot) for px, py in ((rect[0], rect[2]), (rect[1], rect[2]), (rect[1], rect[3]),
                                                     (rect[0], rect[3]))]
        self.items.append((label, kind, [(round(x + c[0], 3), round(y + c[1], 3)) for c in corners]))

    def free_at(self, x, y, r=0.0):
        if r <= 0:
            j, i = int((y - self.y0) / RES), int((x - self.x0) / RES)
            return 0 <= j < self.free.shape[0] and 0 <= i < self.free.shape[1] and bool(self.free[j, i])
        w = self._window(x - r, x + r, y - r, y + r)
        m = np.hypot(self.X[w] - x, self.Y[w] - y) <= r
        return m.any() and bool(self.free[w][m].all())

    def fence_dist(self, x, y):
        j, i = int((y - self.y0) / RES), int((x - self.x0) / RES)
        if 0 <= j < self.free.shape[0] and 0 <= i < self.free.shape[1]:
            return float(self.dfence[j, i])
        return 0.0

    def open_points(self, step=0.5):
        """Free cells every `step` m (candidate spots)."""
        k = max(int(step / RES), 1)
        js, is_ = np.nonzero(self.free[::k, ::k])
        return [(float(self.X[j * k, i * k]), float(self.Y[j * k, i * k])) for j, i in zip(js, is_)]

    def to_json(self):
        return dict(outline=self.poly, walls=self.walls, body=self.body, steps=self.steps,
                    openings=[dict(a=o.a, b=o.b, leaves=o.leaves, kind=o.kind) for o in self.openings],
                    near=[(n, x, y, r, c) for n, x, y, r, c in self.near], items=self.items, trees=self.trees)
