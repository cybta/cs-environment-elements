"""A bridge's path and what lies under it.

The bridge follows the first spline of a curve object (a Bezier is the usual one; poly and NURBS splines
work too). The road surface (modern) or the top of the boards (wooden) runs exactly along it, so the
curve's height is the deck's height: a curve that rises in the middle gives a humped bridge.

Path: the spline sampled densely in world space and measured by distance, so builders ask for
"where am I 12.5 m along" (point, tangent, right). Cross sections stand plumb: `right` is level, square
to the tangent seen from above, and up is world Z, however steep the deck climbs.

Ground: what the piers and piles stand on. "SCENE" casts a ray straight down onto whatever is there
(terrain, a river bed), passing through water and through this and other bridges; "DEPTH" is a flat
ground a set height under the deck's lowest end (also the fallback where the ray finds nothing).
"""

import math

import bpy
from mathutils import Vector

UP = Vector((0.0, 0.0, 1.0))
DOWN = Vector((0.0, 0.0, -1.0))
BEZIER_SAMPLES = 64                 # per Bezier segment
WATERY = ("water", "river", "lake", "sea", "ocean", "pond")


def _bezier(p0, p1, p2, p3, n):
    out = []
    for i in range(n):
        t = i / n
        mt = 1.0 - t
        out.append(p0 * mt ** 3 + p1 * 3 * mt * mt * t + p2 * 3 * mt * t * t + p3 * t ** 3)
    return out


def curve_points(ob, context=None):
    """World-space points along the curve's first spline, start to end ([] if it has none)."""
    if ob is None or ob.type != "CURVE" or not ob.data.splines:
        return []
    sp = ob.data.splines[0]
    M = ob.matrix_world
    if sp.type == "BEZIER" and len(sp.bezier_points) >= 2:
        bp = sp.bezier_points
        n = len(bp)
        pts = []
        for i in range(n if sp.use_cyclic_u else n - 1):
            a, b = bp[i], bp[(i + 1) % n]
            pts += _bezier(M @ a.co, M @ a.handle_right, M @ b.handle_left, M @ b.co, BEZIER_SAMPLES)
        pts.append(M @ bp[0 if sp.use_cyclic_u else n - 1].co)
        return pts
    # poly / NURBS: the evaluated curve as Blender draws it
    dg = (context or bpy.context).evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        return [M @ v.co for v in me.vertices]
    finally:
        ev.to_mesh_clear()


class Path:
    """A polyline measured by distance. All positions in world space."""

    def __init__(self, pts):
        clean = [Vector(pts[0])]
        for p in pts[1:]:
            if (Vector(p) - clean[-1]).length > 1e-4:
                clean.append(Vector(p))
        self.pts = clean
        self.cum = [0.0]
        for a, b in zip(clean, clean[1:]):
            self.cum.append(self.cum[-1] + (b - a).length)
        self.length = self.cum[-1]

    def _seg(self, s):
        s = min(max(s, 0.0), self.length)
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= s:
                lo = mid
            else:
                hi = mid
        return lo, s

    def point(self, s):
        """Position s metres along (clamped to the ends; past them it carries on straight)."""
        if s < 0.0:
            return self.pts[0] + self.tangent(0.0) * s
        if s > self.length:
            return self.pts[-1] + self.tangent(self.length) * (s - self.length)
        i, s = self._seg(s)
        a, b = self.pts[i], self.pts[i + 1]
        seg = self.cum[i + 1] - self.cum[i]
        return a.lerp(b, (s - self.cum[i]) / seg if seg > 0 else 0.0)

    def tangent(self, s, d=0.25):
        """Unit direction of travel at s (3D: it climbs where the deck climbs)."""
        a = self.point(max(0.0, min(s - d, self.length - 2 * d))) if self.length > 2 * d else self.pts[0]
        b = self.point(min(self.length, max(s + d, 2 * d))) if self.length > 2 * d else self.pts[-1]
        t = b - a
        return t.normalized() if t.length > 1e-9 else Vector((0.0, 1.0, 0.0))

    def frame(self, s):
        """(point, tangent, right): right is level and square to the tangent seen from above."""
        t = self.tangent(s)
        r = Vector((t.y, -t.x, 0.0))
        r = r.normalized() if r.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        return self.point(s), t, r

    def at(self, s, x, z=0.0):
        """The spot `x` m to the right of the path and `z` m above it, s metres along."""
        p, _, r = self.frame(s)
        return p + r * x + UP * z

    def stations(self, s0=0.0, s1=None, max_step=8.0, turn=2.5, extra=()):
        """Distances to put cross sections at between s0 and s1: both ends, every `extra` inside, and enough
        between that no section turns or tilts more than `turn` degrees from the last one (curves get many,
        straight runs few)."""
        s1 = self.length if s1 is None else s1
        out = [s0]
        last_t = self.tangent(s0)
        for s in self.cum[1:-1]:
            if s <= s0 + 0.05 or s >= s1 - 0.05:
                continue
            t = self.tangent(s)
            if math.degrees(last_t.angle(t, 0.0)) > turn or s - out[-1] > max_step:
                out.append(s)
                last_t = t
        steps = []
        for a, b in zip(out, out[1:] + [s1]):          # straight stretches longer than max_step: split
            k = max(1, math.ceil((b - a) / max_step - 1e-6))
            steps += [a + (b - a) * i / k for i in range(k)]
        steps.append(s1)
        steps += [e for e in extra if s0 < e < s1]
        steps.sort()
        merged = [steps[0]]
        for s in steps[1:]:
            if s - merged[-1] > 0.03:
                merged.append(s)
            elif s == s1:
                merged[-1] = s1
        return merged

    def lowest(self):
        return min(p.z for p in self.pts)


def evenly(length, most, inset=0.0):
    """Split [inset, length - inset] into the fewest equal steps no longer than `most` -> the cut points."""
    span = max(length - 2 * inset, 0.0)
    n = max(1, math.ceil(span / most - 1e-6))
    return [inset + span * i / n for i in range(n + 1)]


class Ground:
    """Where the ground is under a spot: hit the scene below, or a flat floor `drop` m under the deck's lowest
    point. `skip` holds objects the ray passes through (the bridge itself, its curve)."""

    def __init__(self, context, path, mode, drop, skip=()):
        self.context = context
        self.mode = mode
        self.floor = path.lowest() - drop
        self.skip = set(skip)
        self.dg = context.evaluated_depsgraph_get() if mode == "SCENE" else None

    def _passes(self, ob):
        if ob is None or ob.name in self.skip or ob.get("lod", 0) != 0:
            return True
        if any(c.get("roomgen_bridge") for c in ob.users_collection):
            return True
        names = [ob.name.lower()] + [m.name.lower() for m in getattr(ob.data, "materials", []) if m]
        return any(w in n for n in names for w in WATERY)

    def z(self, p, above=3.0):
        """Ground height under world point p (searched from `above` m over it)."""
        if self.mode != "SCENE":
            return self.floor
        origin = Vector((p.x, p.y, p.z + above))
        for _ in range(16):
            hit, loc, _n, _i, ob, _m = self.context.scene.ray_cast(self.dg, origin, DOWN, distance=500.0)
            if not hit:
                return self.floor
            if not self._passes(ob):
                return loc.z
            origin = loc + DOWN * 0.01
        return self.floor

    def lowest(self, pts, above=3.0):
        return min(self.z(p, above) for p in pts)
