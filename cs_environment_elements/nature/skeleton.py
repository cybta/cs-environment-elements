"""The branch skeleton the growers fill in, and its conversion to a mesh datablock.

A grower may also lay down shape guides (Skeleton.guide): editable polylines along the trunk and main limbs. Every
point and leaf card is bound to a place on one of them (`bind`), and rig.py turns them into an armature driven by
spline curves, so the finished tree can be bent by moving the spline points (see rig.py)."""

import json
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

GOLDEN_ANGLE = 2.39996
HELPER = 0.5            # metres from a leaf to its rotation helper points (see to_mesh)
UP = np.array([0.0, 0.0, 1.0])


def lerp(a, b, t):
    return a + (b - a) * t


def rot_z(v, angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])


def horizontal(v):
    h = np.array([v[0], v[1], 0.0])
    n = np.linalg.norm(h)
    return h / n if n > 1e-6 else np.array([1.0, 0.0, 0.0])


class Warp:
    """Whole-tree deformation applied to everything a grower adds: a twist about the vertical
    axis that builds up over `twist_height`, then a lean that grows with height. The lean is
    a shear, so the trunk sweeps over while the foliage pads stay level."""

    def __init__(self, p, twist_height):
        self.twist = p["twist"]
        self.twist_height = max(twist_height, 1e-3)
        k = math.tan(p["lean"]) / (2.0 * p["height"])
        self.lean = np.array([math.cos(p["lean_dir"]) * k, math.sin(p["lean_dir"]) * k, 0.0])

    def angle(self, z):
        return self.twist * min(max(z / self.twist_height, 0.0), 1.0)

    def point(self, p):
        z = max(float(p[2]), 0.0)
        return rot_z(p, self.angle(p[2])) + self.lean * (z * z)

    def direction(self, p, d):
        return rot_z(d, self.angle(p[2]))


def smooth_joint(points, radii, joint, reach=3, passes=3):
    """Round off the corner where two runs of a chain meet at index `joint`."""
    points, radii = [np.asarray(q, float) for q in points], list(radii)
    for _ in range(passes):
        old_p, old_r = list(points), list(radii)
        for k in range(max(1, joint - reach), min(len(points) - 1, joint + reach)):
            points[k] = 0.25 * old_p[k - 1] + 0.5 * old_p[k] + 0.25 * old_p[k + 1]
            radii[k] = 0.25 * old_r[k - 1] + 0.5 * old_r[k] + 0.25 * old_r[k + 1]
    return points, radii


class Skeleton:
    def __init__(self, warp=None):
        self.warp = warp
        self.points, self.radius, self.level, self.length, self.edges = [], [], [], [], []
        self.leaf_pos, self.leaf_rot, self.leaf_scale, self.leaf_rank = [], [], [], []
        self.leaf_card, self.leaf_twig = [], []
        # Per branch: (first point, budget cut, parent branch or -1, first point's index);
        # per point: its branch's cut.
        self.branches, self.cut = [], []
        # Shape guides: (name, points, parent binding or None). Per point / leaf: (guide, u) or None.
        self.guides, self.bind, self.leaf_bind, self.leaf_axes = [], [], [], []

    # ------------------------------------------------------------------ guides
    def guide(self, name, points, parent=None):
        """Add a shape guide along `points` (one bone per segment). `parent`: a binding, e.g.
        ("pin", guide, point), saying which bone of another guide it hangs from. Returns its index."""
        if self.warp is not None:
            points = [self.warp.point(q) for q in points]
        self.guides.append((name, [tuple(float(c) for c in q) for q in points], None))
        index = len(self.guides) - 1
        if parent is not None:
            self.guides[index] = (name, self.guides[index][1], self._binding(parent, points[0]))
        return index

    def project(self, g, p):
        """Where `p` (warped) lies along guide g: segment index + fraction, 0..segments."""
        pts = np.asarray(self.guides[g][1])
        a, b = pts[:-1], pts[1:]
        ab = b - a
        t = np.clip(np.einsum("ij,ij->i", np.asarray(p) - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-12),
                    0.0, 1.0)
        dist = np.linalg.norm(a + ab * t[:, None] - np.asarray(p), axis=1)
        k = int(np.argmin(dist))
        return k + float(t[k])

    def _binding(self, bind, p):
        """bind: None, a guide index (follow it: bound where p projects), or ("pin", guide, q):
        bound where the unwarped point q projects, whatever p is."""
        if bind is None:
            return None
        if isinstance(bind, int):
            return (bind, self.project(bind, p))
        _, g, q = bind
        if self.warp is not None:
            q = self.warp.point(np.asarray(q, float))
        return (g, self.project(g, q))

    def branch(self, points, radii, level, parent=-1, bind=None):
        """Add a branch; returns its index, for the leaves on it and the branches off it.
        `parent` is the branch it grows from, if its leaves should follow it (see leaf).
        `bind`: the shape guide it follows (see _binding), or a list of those, one per point."""
        if self.warp is not None:
            points = [self.warp.point(q) for q in points]
        binds = bind if isinstance(bind, list) else [bind] * len(points)
        self.bind += [self._binding(b, q) for b, q in zip(binds, points)]
        index = len(self.branches)
        # When the triangle budget is tight, the bark node tree removes branches whose cut is
        # above its keep value: twigs (level 3, cut 0.5..1) go before secondary branches
        # (level 2, 0..0.5), in an evenly spread order; trunk and limbs (-1) always stay.
        order = (index * 0.7548776662 + 0.31) % 1.0
        cut = 0.5 * order + (0.5 if level >= 3 else 0.0) if level >= 2 else -1.0
        base = len(self.points)
        self.branches.append((tuple(float(c) for c in points[0]), cut, parent, base))
        travelled = 0.0
        for i, (p, r) in enumerate(zip(points, radii)):
            if i:
                travelled += float(np.linalg.norm(np.asarray(p) - np.asarray(points[i - 1])))
                self.edges.append((base + i - 1, base + i))
            self.points.append(tuple(float(c) for c in p))
            self.radius.append(float(r))
            self.level.append(level)
            self.length.append(travelled)
            self.cut.append(cut)
        return index

    def leaf(self, position, direction, scale, roll=0.0, rank=None, up=(0.0, 0.0, 1.0), variant=0,
             twig=-1, bind=None):
        """Add a foliage card. The card's +Y points along `direction`, +Z is its top side.
        `variant` picks one of the species' cards, unless the species mixes them (leaf_variants).
        `twig`: the branch the card hangs on. If the budget removes that branch, the card moves
        to where it grew from (or where its parent grew from, if that went too), so it never
        hangs in the air. `bind`: the shape guide it follows (see _binding)."""
        if self.warp is not None:
            direction = self.warp.direction(position, direction)
            position = self.warp.point(position)
        self.leaf_bind.append(self._binding(bind, position))
        y = Vector(direction).normalized()
        x = y.cross(Vector(up))
        if x.length < 1e-4:
            x = Vector((1.0, 0.0, 0.0))
        x.normalize()
        z = x.cross(y)
        if roll:
            q = Quaternion(y, roll)
            x, z = q @ x, q @ z
        euler = Matrix((x, y, z)).transposed().to_euler("XYZ")
        self.leaf_axes.append((tuple(y), tuple(z)))
        if rank is None:
            # Low-discrepancy sequence: any density threshold keeps an evenly spread subset.
            rank = (len(self.leaf_pos) * 0.6180339887) % 1.0
        self.leaf_pos.append(tuple(float(c) for c in position))
        self.leaf_rot.append(tuple(euler))
        self.leaf_scale.append(tuple(float(c) for c in scale))
        self.leaf_rank.append(float(rank))
        self.leaf_card.append(variant)
        self.leaf_twig.append(twig)

    def leaf_variants(self, mix, seed, canopy):
        """Which leaf-atlas cell each foliage card uses, in the shares given by `mix`.
        Cells follow a smooth noise field, so each colour forms patches in the crown, with
        neighbouring cells of the atlas next to each other (green fades to red through pale)."""
        count = len(self.leaf_pos)
        if not mix or count == 0:
            return np.array(self.leaf_card, np.int32)
        rng = random.Random(seed + 7919)
        offset = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
        frequency = 2.2 / max(canopy, 0.1)
        field = np.array([noise.noise(Vector(q) * frequency + offset) + rng.uniform(-0.12, 0.12)
                          for q in self.leaf_pos])
        quantile = (np.argsort(np.argsort(field)) + 0.5) / count      # evenly spread 0..1
        edges = np.cumsum(mix) / max(sum(mix), 1e-6)
        return np.minimum(np.searchsorted(edges, quantile), len(mix) - 1).astype(np.int32)

    def to_mesh(self, name, mix=None, seed=0, canopy=1.0):
        """A mesh datablock with the attributes nodes.py expects."""
        sk = self
        n_branch, n_leaf = len(sk.points), len(sk.leaf_pos)
        # With shape guides, each leaf gets two loose helper points (its card's +Y and +Z ends)
        # after the leaves: the armature moves them with it, and the node group turns the card to match.
        helpers = []
        if sk.guides:
            for position, (y, z) in zip(sk.leaf_pos, sk.leaf_axes):
                helpers.append(tuple(p + HELPER * c for p, c in zip(position, y)))
            for position, (y, z) in zip(sk.leaf_pos, sk.leaf_axes):
                helpers.append(tuple(p + HELPER * c for p, c in zip(position, z)))
        n_extra = len(helpers)
        total = n_branch + n_leaf + n_extra

        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(total)
        mesh.edges.add(len(sk.edges))
        mesh.vertices.foreach_set("co", np.array(sk.points + sk.leaf_pos + helpers, np.float32).ravel())
        if sk.edges:
            mesh.edges.foreach_set("vertices", np.array(sk.edges, np.int32).ravel())

        def attribute(attr_name, data_type, values, field="value"):
            values = np.asarray(values)
            if n_extra:                                 # the helper points: zeros
                width = len(values) // (n_branch + n_leaf)
                values = np.concatenate([values, np.zeros(n_extra * width, values.dtype)])
            mesh.attributes.new(attr_name, data_type, "POINT").data.foreach_set(field, values)

        attribute("radius", "FLOAT", np.array(sk.radius + [0.0] * n_leaf, np.float32))
        attribute("level", "INT", np.array(sk.level + [0] * n_leaf, np.int32))
        attribute("len", "FLOAT", np.array(sk.length + [0.0] * n_leaf, np.float32))
        attribute("leaf", "BOOLEAN", np.array([False] * n_branch + [True] * n_leaf, bool))
        attribute("rank", "FLOAT", np.array([0.0] * n_branch + sk.leaf_rank, np.float32))
        attribute("variant", "INT", np.concatenate(
            [np.zeros(n_branch, np.int32), sk.leaf_variants(mix, seed, canopy)]))
        zeros = [(0.0, 0.0, 0.0)] * n_branch
        attribute("rot", "FLOAT_VECTOR", np.array(zeros + sk.leaf_rot, np.float32).ravel(), "vector")
        # Where each card goes if the budget removes its twig (cut / root) or the twig's parent
        # branch too (cut2 / root2). Branch points carry their own cut.
        cut, root, cut2, root2 = [], [], [], []
        root_i, root2_i = [], []
        for position, twig in zip(sk.leaf_pos, sk.leaf_twig):
            first, own, parent, first_i = sk.branches[twig] if twig >= 0 else (position, -1.0, -1, -1)
            up_first, up_cut, _, up_i = sk.branches[parent] if parent >= 0 else (first, -1.0, -1, first_i)
            cut.append(own)
            root.append(first)
            cut2.append(up_cut)
            root2.append(up_first)
            root_i.append(first_i)
            root2_i.append(up_i)
        attribute("cut", "FLOAT", np.array(sk.cut + cut, np.float32))
        attribute("cut2", "FLOAT", np.array([-1.0] * n_branch + cut2, np.float32))
        attribute("root", "FLOAT_VECTOR", np.array(zeros + root, np.float32).ravel(), "vector")
        attribute("root2", "FLOAT_VECTOR", np.array(zeros + root2, np.float32).ravel(), "vector")
        attribute("lscale", "FLOAT_VECTOR", np.array(zeros + sk.leaf_scale, np.float32).ravel(), "vector")
        if sk.guides:
            sk._guide_attributes(mesh, attribute, n_branch, n_leaf, root_i, root2_i)
        mesh.update()
        return mesh

    def _guide_attributes(self, mesh, attribute, n_branch, n_leaf, root_i, root2_i):
        """Bindings to the shape guides (rig.py makes the bone weights from them), the helper
        points of each leaf (aim_i, up_i) and the points the pruned cards move to (root_i, root2_i),
        which the node group reads back after the armature has moved them. Helpers keep their leaf's binding."""
        binds = self.bind + self.leaf_bind + self.leaf_bind + self.leaf_bind
        g = np.array([b[0] if b else -1 for b in binds], np.int32)
        u = np.array([b[1] if b else 0.0 for b in binds], np.float32)
        mesh.attributes.new("bind_g", "INT", "POINT").data.foreach_set("value", g)
        mesh.attributes.new("bind_u", "FLOAT", "POINT").data.foreach_set("value", u)
        first = n_branch + n_leaf
        leaves = np.arange(n_leaf, dtype=np.int32)
        none = np.full(n_branch, -1, np.int32)
        attribute("aim_i", "INT", np.concatenate([none, first + leaves]))
        attribute("up_i", "INT", np.concatenate([none, first + n_leaf + leaves]))
        attribute("root_i", "INT", np.concatenate([none, np.array(root_i, np.int32)]))
        attribute("root2_i", "INT", np.concatenate([none, np.array(root2_i, np.int32)]))
        mesh["cs_guides"] = json.dumps([dict(name=name, points=points, parent=parent)
                                        for name, points, parent in self.guides])
