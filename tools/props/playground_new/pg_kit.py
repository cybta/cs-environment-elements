"""Mesh kit of the modern playground: tubes, lathes, plates and chutes in flat palette colours. Every mesh is built at a
detail level (0 near, 1 mid, 2 far): the same shapes with fewer sides. Smooth shaded, sharp over 38 degrees."""
import math

import bmesh
import bpy
from mathutils import Vector

COLORS = ["red", "blue", "yellow", "navy", "black", "darkred", "white", "green"]      # the palette's cells, left to right
SRGB = [(214, 24, 32), (38, 52, 158), (245, 206, 38), (30, 38, 92), (38, 38, 40), (166, 16, 24), (232, 232, 228), (54, 150, 70)]
STEEL, CHAIN, SAND = "steel", "chain", "sand"
MATS = ("C_playground_new", "C_playground_steel", "C_playground_chain", "C_playground_sand")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
V = lambda *a: Vector(a)


def lerp(a, b, t):
    return a + (b - a) * t


def fillet(pts, r, n=3):
    """The path with its inner corners rounded."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = a - b, c - b
        k = min(r, u.length * .49, w.length * .49)
        p, q = b + u.normalized() * k, b + w.normalized() * k
        out += [(p * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + q * t) * t for t in (i / n for i in range(n + 1))]
    return out + [pts[-1]]


class Mesh:
    def __init__(self, lod=0):
        self.lod = lod
        self.v, self.f, self.uv, self.m = [], [], [], []

    def n(self, sides):
        """How many sides at this detail."""
        return max(3, sides if self.lod == 0 else round(sides * .67) if self.lod == 1 else round(sides * .4))

    def put(self, verts, faces, col, uvs=None):
        b = len(self.v)
        self.v += [Vector(p) for p in verts]
        for k, f in enumerate(faces):
            self.f.append([b + i for i in f])
            self.m.append(1 if col == STEEL else 2 if col == CHAIN else 3 if col == SAND else 0)
            c = (0.5, 0.5) if col in (STEEL, CHAIN, SAND) else ((COLORS.index(col) + .5) / len(COLORS), .5)
            self.uv.append(uvs[k] if uvs else [c] * len(f))

    def grid(self, rings, col, closed=True, caps=True, loop=False):
        """Quads between rings of points (closed: each ring is a loop; loop: the last ring joins the first)."""
        k, m = len(rings[0]), len(rings)
        faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) % m * k + (j + 1) % k, (i + 1) % m * k + j)
                 for i in range(m if loop else m - 1) for j in range(k if closed else k - 1)]
        if caps and closed and not loop:
            faces += [tuple(range(k))[::-1], tuple(range((m - 1) * k, m * k))]
        self.put([p for r in rings for p in r], faces, col)

    def tube(self, path, r, col, sides=6, caps=False, loop=False):
        path = [Vector(p) for p in path]
        k, m = self.n(sides), len(path)
        d = lambda i: ((path[(i + 1) % m] - path[i - 1]) if loop or 0 < i < m - 1 else
                       path[1] - path[0] if i == 0 else path[-1] - path[-2]).normalized()
        x, rings = d(0).orthogonal().normalized(), []
        for i in range(m):
            t = d(i)
            x = (x - t * x.dot(t)).normalized()
            y = t.cross(x)
            rings.append([path[i] + (x * math.cos(a) + y * math.sin(a)) * r for a in (j * math.tau / k for j in range(k))])
        self.grid(rings, col, caps=caps, loop=loop)

    def lathe(self, at, prof, col, sides=12, axis=Z):
        """Profile [(radius, height)] turned round `axis` at `at`; a radius 0 closes it."""
        at, axis = Vector(at), Vector(axis).normalized()
        k = self.n(sides)
        x = axis.orthogonal().normalized()
        y = axis.cross(x)
        verts, rows = [], []
        for r, h in prof:
            ids = []
            for j in range(1 if r < 1e-6 else k):
                a = j * math.tau / k
                ids.append(len(verts))
                verts.append(at + axis * h + (x * math.cos(a) + y * math.sin(a)) * r)
            rows.append(ids)
        faces = []
        for a, b in zip(rows, rows[1:]):
            for j in range(k):
                q = [a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]]
                faces.append(tuple(dict.fromkeys(q)))
        self.put(verts, [f for f in faces if len(f) > 2], col)

    def ball(self, at, r, col, sides=10):
        n = 5 if self.lod == 0 else 3
        self.lathe(at, [(r * math.sin(math.pi * i / n) if 0 < i < n else 0, -r * math.cos(math.pi * i / n)) for i in range(n + 1)], col, sides)

    def post(self, x, y, z0, z1, r=.055, col="blue", cap="red"):
        """A round post, with a ball-topped cap."""
        self.lathe((x, y, 0), [(r, z0), (r, z1)] + ([] if cap else [(0, z1)]), col, 10)
        if cap:
            c = r * 1.25
            top = [(r, z1 - .02), (c, z1 - .015), (c, z1 + .03)]
            self.lathe((x, y, 0), top + ([(c * .75, z1 + .075)] if self.lod < 2 else []) + [(0, z1 + .095)], cap, 10)

    def box(self, lo, hi, col, bevel=0.0):
        lo, hi = Vector(lo), Vector(hi)
        b = bevel if self.lod == 0 else 0
        ring = lambda z, k: [V(lo.x + k, lo.y + k, z), V(hi.x - k, lo.y + k, z), V(hi.x - k, hi.y - k, z), V(lo.x + k, hi.y - k, z)]
        self.grid([ring(lo.z, 0), ring(hi.z - b, 0)] + ([ring(hi.z, b)] if b else []), col)

    def plate(self, o, a, b, t, pts, col):
        """An outline [(a, b)] in the plane of unit vectors a, b through o, thickness vector t (o in the middle)."""
        o, a, b, t = Vector(o), Vector(a), Vector(b), Vector(t)
        if self.lod == 2 and len(pts) > 10:
            pts = pts[::2]
        flat = [o + a * p + b * q for p, q in pts]
        self.grid([[p - t / 2 for p in flat], [p + t / 2 for p in flat]], col)

    def ring_plate(self, o, a, b, t, inner, outer, col):
        """A flat band between two open outlines of the same count (an arch)."""
        o, a, b, t = Vector(o), Vector(a), Vector(b), Vector(t)
        P = lambda q, s: o + a * q[0] + b * q[1] + t * (s / 2)
        rows = [[P(i, -1), P(e, -1), P(e, 1), P(i, 1)] for i, e in zip(inner, outer)]
        self.grid(rows, col)

    def shell(self, frames, inner, outer, col):
        """A chute: cross-sections [(side, up)] of its upper and under sides, swept along frames (point, side, up);
        `inner` / `outer` may be functions of t = 0..1 along it."""
        rings, m = [], len(frames)
        get = lambda f, t: f(t) if callable(f) else f
        for i, (p, s, u) in enumerate(frames):
            t = i / (m - 1)
            a, b = get(inner, t), get(outer, t)
            rings.append([p + s * x + u * y for x, y in a] + [p + s * x + u * y for x, y in reversed(b)])
        self.grid(rings, col, caps=False)
        k = len(rings[0])
        for r in (rings[0], rings[-1]):
            self.put(r, [(i, i + 1, k - 2 - i, k - 1 - i) for i in range(k // 2 - 1)], col)

    def rail(self, p, q, h, bars, col="yellow", r=.019, thin=.012, low=.09):
        """A barrier between two points at floor height: a bar above and below, uprights between (sloped or level)."""
        p, q = Vector(p), Vector(q)
        for z in (low, h):
            self.tube([p + Z * z, q + Z * z], r, col)
        n = bars if self.lod < 2 else max(1, bars // 2)
        for k in range(n):
            a = p.lerp(q, (k + 1) / (n + 1))
            self.tube([a + Z * low, a + Z * h], thin, col, 4)

    def chain(self, a, b, w=.034):
        """Two crossed cards with the links' picture, or a thin tube far away."""
        a, b = Vector(a), Vector(b)
        if self.lod == 2:
            return self.tube([a, b], .006, STEEL, 3)
        d, L = (b - a).normalized(), (b - a).length
        x = d.orthogonal().normalized()
        for s in (x, d.cross(x)):
            s = s * (w / 2)
            self.put([a - s, a + s, b + s, b - s], [(0, 1, 2, 3)], CHAIN, [[(0, 0), (1, 0), (1, L / .12), (0, L / .12)]])

    def build(self, name, mats, coll, origin=(0, 0, 0)):
        o = Vector(origin)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p - o) for p in self.v], [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        for poly, uv in zip(me.polygons, self.uv):
            for li, u in zip(poly.loop_indices, uv):
                uvl.data[li].uv = u
        used = sorted(set(self.m))
        for k in used:
            me.materials.append(mats[k])
        me.polygons.foreach_set("material_index", [used.index(k) for k in self.m])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(name, me)
        ob.location = o
        coll.objects.link(ob)
        return ob


def arch(w, h, base=0.0, n=10, scallop=0.0):
    """Outline of a round-cornered arch from (-w, base) over to (w, base), h high."""
    out = [(-w, base)]
    mid = base + (h - base) * .35
    for i in range(n + 1):
        a = math.pi * (1 - i / n)
        c, s = math.cos(a), math.sin(a)
        z = mid + (h - mid) * s ** .5 if s > 1e-9 else mid
        bump = scallop * abs(math.sin(3 * a)) * min(1, s * 1.3)
        out.append((math.copysign(abs(c) ** .55, c) * w, z + bump))
    return out + [(w, base)]


def ellipse(cx, cz, rx, rz, n=12):
    return [(cx + rx * math.cos(i * math.tau / n), cz + rz * math.sin(i * math.tau / n)) for i in range(n)]


def smooth_outline(pts, n=2):
    """A closed outline rounded by Catmull-Rom through its points."""
    out, k = [], len(pts)
    for i in range(k):
        p0, p1, p2, p3 = (Vector(pts[(i + j) % k]) for j in (-1, 0, 1, 2))
        for s in range(n):
            t = s / n
            q = .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
            out.append((q.x, q.y))
    return out


# --------------------------------------------------------------------------
# Textures, materials
# --------------------------------------------------------------------------

def textures(folder):
    """The palette (64 x 8) and the chain's links (32 x 128, alpha)."""
    import os

    import numpy as np

    def save(name, a):
        h, w = a.shape[:2]
        img = bpy.data.images.new(name, w, h, alpha=True)
        img.alpha_mode = "CHANNEL_PACKED"
        img.pixels.foreach_set(a.astype(np.float32).ravel())
        img.filepath_raw, img.file_format = os.path.join(folder, name), "PNG"
        img.save()
        bpy.data.images.remove(img)
    pal = np.ones((8, 64, 4))
    for i, c in enumerate(SRGB):
        pal[:, i * 8:i * 8 + 8, :3] = np.array(c) / 255
    save("playground_new_palette.png", pal)
    y, x = np.mgrid[0:128, 0:32] + .5
    a, col = np.zeros((128, 32)), np.full((128, 32), .5)
    for c, edge in ((0, 0), (64, 1), (128, 0)):                       # a link from the front, the next one edge-on
        dy = np.maximum(np.abs(y - c) - 22, 0)
        d = np.hypot(x - 16, dy)
        on = (np.abs(d - 11) < 4.5) if not edge else ((np.abs(x - 16) < 4.5) & (np.abs(y - c) < 38))
        shade = .42 + .28 * np.clip(1 - np.abs(d - 10) / 6, 0, 1) if not edge else .42 + .28 * np.clip(1 - np.abs(x - 15) / 5, 0, 1)
        col = np.where(on, shade, col)
        a = np.where(on, 1.0, a)
    save("playground_new_chain.png", np.dstack([col, col, col * 1.02, a]))


def materials(folder):
    import os
    out = []
    for k, name in enumerate(MATS):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        b = nt.nodes["Principled BSDF"]
        mat.use_backface_culling = k != 2
        if k == 3:                                                    # the sandbox's sand (tools/props/build_sandbox.py's maps)
            for slot, fn in (("Base Color", "diff"), ("Roughness", "rough"), ("Normal", "nor_gl")):
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(os.path.join(folder, "playground_sand_%s_1k.png" % fn))
                if slot != "Base Color":
                    t.image.colorspace_settings.name = "Non-Color"
                if slot == "Normal":
                    nm = nt.nodes.new("ShaderNodeNormalMap")
                    nt.links.new(t.outputs["Color"], nm.inputs["Color"])
                    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
                else:
                    nt.links.new(t.outputs["Color"], b.inputs[slot])
            mat.diffuse_color = (.7, .61, .45, 1)
            out.append(mat)
            continue
        if k == 1:
            b.inputs["Base Color"].default_value = (.55, .56, .58, 1)
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1.0, .32
            mat.diffuse_color = (.55, .56, .58, 1)
        else:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.location = (-450, 250)
            t.image = bpy.data.images.load(os.path.join(folder, "playground_new_" + ("chain" if k else "palette") + ".png"))
            t.image.alpha_mode = "CHANNEL_PACKED"
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = .5 if k else .34
            if k:
                g = nt.nodes.new("ShaderNodeMath")                    # exports as glTF alphaMode MASK
                g.operation = "GREATER_THAN"
                g.inputs[1].default_value = .5
                nt.links.new(t.outputs["Alpha"], g.inputs[0])
                nt.links.new(g.outputs[0], b.inputs["Alpha"])
        out.append(mat)
    return out
