"""Realistic shrubs (user, 2026-12-02: "instead of these lowpoly stylized trees and bushes create something more realistic"):
Nature > Bushes > Shrub. Replaces the villas' icosphere blobs and cones. Built like the hedge (nature/hedge.py, its leaf
pictures and its LOD scheme), but round:

  Round     a mound of 1-5 overlapping lobes (an ellipsoid each), wider than high or as you like
  Cypress   a slim columnar conifer: one tapering bullet, its sprigs standing steeply up

Per plant (all in the hedge's materials, or tinted lighter with Light):
  Outer     the lobes' skin in the leaf picture, cut out: its gaps are holes            (LOD0-1)
  Lining    the skin turned inside out, a little in, dark leaves without holes: seen through the gaps (LOD0-1)
  Cards     sprigs of whole leaves standing out of the skin, 2 triangles each; half are LOD0 only    (CardsNear)
  Far       LOD2-3: one plain shape per lobe with the gaps painted in
A shrub is a root empty shrub-<n> (origin on the ground in the middle) in its own collection under "Props", with LODs.
"""

import math
import random

import bmesh
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup
from mathutils import Vector

from . import hedge

TAG, KEY = "shrub_gen", "shrub_settings"
OUTER, SPRIGS, INNER, FAR = hedge.OUTER, hedge.SPRIGS, hedge.INNER, hedge.FAR
CARDS_PER_M2 = 70.0           # at Cards 1, leaf 6 cm
Z = Vector((0, 0, 1))
TINT = (1.32, 1.28, 0.78)     # Light: fresh yellow-green leaves instead of the hedge's dark ones


class SHRUB_Settings(PropertyGroup):
    kind: EnumProperty(name="Shape", default="ROUND", items=[
        ("ROUND", "Round", "A mound of overlapping lobes"),
        ("CYPRESS", "Cypress", "A slim columnar conifer")])
    height: FloatProperty(name="Height (m)", default=0.7, min=0.15, max=6.0, step=5, precision=2)
    width: FloatProperty(name="Width (m)", default=0.8, min=0.1, max=5.0, step=5, precision=2, description="Across")
    lobes: IntProperty(name="Lobes", default=0, min=0, max=6, description="Round only: 0 = by the width")
    leaf: FloatProperty(name="Leaf Size (cm)", default=6.0, min=2.0, max=20.0, step=50, precision=1)
    cards: FloatProperty(name="Cards", default=1.0, min=0.0, max=4.0, step=10, precision=2,
                         description="How many leaf sprigs stand out of the skin (0 = none)")
    light: BoolProperty(name="Light Leaves", default=False, description="Fresh yellow-green instead of dark green")
    seed: IntProperty(name="Seed", default=1, min=1)


KEYS = list(SHRUB_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_shrub


def selected_shrub(context):
    from ..props import generated as gen
    return gen.selected(context, TAG)


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------

def _tinted(src, name):
    """A copy of material src with its colour multiplied by TINT."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    from ..core import neighborhood_materials as nm
    mat = src.copy()
    mat.name = name
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    nm._sock(mix.inputs, "Factor_Float").default_value = 1.0
    nm._sock(mix.inputs, "B_Color").default_value = (*TINT, 1.0)
    nt.links.new(link.from_socket, nm._sock(mix.inputs, "A_Color"))
    nt.links.new(nm._sock(mix.outputs, "Result_Color"), bsdf.inputs["Base Color"])
    return mat


def materials(light):
    base = hedge.materials()
    return [_tinted(m, m.name + "_Light") for m in base] if light else base


# --------------------------------------------------------------------------
# Shapes: every one gives (position, outward normal) of a surface point, and the skin as faces
# --------------------------------------------------------------------------

class Body:
    """Skin of a plant: verts (Vector), faces (index lists) and the outward normals per vertex, UVs in leaf-tile metres."""

    def __init__(self):
        self.v, self.f, self.n, self.uv = [], [], [], []

    def add_ellipsoid(self, c, r, rng, sub, jitter, tile):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        base = len(self.v)
        ks = [1.0 + rng.uniform(-jitter, jitter) for _ in bm.verts]
        for v, k in zip(bm.verts, ks):
            p = Vector((v.co.x * r.x, v.co.y * r.y, v.co.z * r.z)) * k
            self.v.append(c + p)
            nrm = Vector((v.co.x / r.x, v.co.y / r.y, v.co.z / r.z))
            self.n.append((nrm.normalized() + Z * 0.12).normalized())
        for f in bm.faces:
            self.f.append([base + v.index for v in f.verts])
            m = sum((v.co for v in f.verts), Vector())
            k = max(range(3), key=lambda i: abs(m[i]))
            s = 1.0 if m[k] > 0 else -1.0
            a, b = ((1, 2), (0, 2), (0, 1))[k]
            off = 0.37 * k + (0.19 if s > 0 else 0.0), 0.53 * k + (0.41 if s > 0 else 0.0)
            self.uv.append([(math.atan2(v.co[a], s * v.co[k]) * r[a] / tile + off[0],
                             math.atan2(v.co[b], s * v.co[k]) * r[b] / tile + off[1]) for v in f.verts])
        bm.free()

    def add_bullet(self, R, h, rng, rings, sides, jitter, tile):
        """The cypress: radius r(t) from a narrow foot through the belly to the tip, t = 0..1 up."""
        def radius(t):
            foot = 0.55 + 0.45 * min(1.0, t / 0.22) ** 0.7
            return R * foot * max(0.0, 1.0 - t ** 2.1) ** 0.55
        base = len(self.v)
        wob = [rng.uniform(-jitter, jitter) for _ in range(sides)]
        for i in range(rings + 1):
            t = i / rings
            r = radius(t)
            dr = (radius(min(1.0, t + 0.02)) - radius(max(0.0, t - 0.02))) / (0.04 * h)
            for j in range(sides if r > 1e-4 else 1):
                a = j * math.tau / sides
                k = 1.0 + wob[j] * (1 - t)
                self.v.append(Vector((r * k * math.cos(a), r * k * math.sin(a), t * h)))
                self.n.append(Vector((math.cos(a), math.sin(a), -dr * 0.8)).normalized() if r > 1e-4 else Z)
        rows, at = [], base
        for i in range(rings + 1):
            c = sides if radius(i / rings) > 1e-4 else 1
            rows.append(list(range(at, at + c)))
            at += c
        for a, b in zip(rows, rows[1:]):
            for j in range(sides):
                q = [a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]]
                q = list(dict.fromkeys(q))
                if len(q) > 2:
                    self.f.append(q)
                    self.uv.append([((math.atan2(self.v[i].y, self.v[i].x) % math.tau) * max(R, .01) * 0.8 / tile
                                     + 0.13, self.v[i].z / tile + 0.31) for i in q])
        # the seam: faces across the atan2 wrap get their u moved on by a turn
        for f, uvs in zip(self.f[-sides * rings:], self.uv[-sides * rings:]):
            us = [u for u, _v in uvs]
            if us and max(us) - min(us) > math.pi * R * 0.8 / tile:
                lim = (max(us) + min(us)) / 2
                for k, (u, v) in enumerate(uvs):
                    if u < lim:
                        uvs[k] = (u + math.tau * max(R, .01) * 0.8 / tile, v)

    def put(self, P, mat, inward=False, shrink=0.0):
        """The skin into Parts P. inward: turned inside out and `shrink` metres in (the lining)."""
        for f, uvs in zip(self.f, self.uv):
            pts = [self.v[i] - self.n[i] * shrink for i in f]
            nors = [-self.n[i] if inward else self.n[i] for i in f]
            hedge._face(P, pts, uvs, nors, mat)


def lobes(g, rng):
    """[(centre, radii)] of a round shrub: a main lobe and smaller ones round it, each wider than the last is high."""
    w, h = g.width, g.height
    n = g.lobes or max(1, min(5, round(w / 0.42)))
    main = Vector((w * 0.5 * 0.8 if n > 1 else w * 0.5, w * 0.5 * 0.8 if n > 1 else w * 0.5, h * 0.5))
    out = [(Vector((0, 0, h * 0.5 * 0.96)), Vector((main.x * (1.0 if n == 1 else 0.82), main.y * (1.0 if n == 1 else 0.82), h * 0.5 * 0.96)))]
    for k in range(n - 1):
        a = rng.uniform(0, math.tau) if k == 0 else a + math.tau / (n - 1) + rng.uniform(-0.4, 0.4)
        s = rng.uniform(0.6, 0.78)
        rx = main.x * s
        rz = h * 0.5 * rng.uniform(0.62, 0.84)
        out.append((Vector((math.cos(a) * w * 0.27, math.sin(a) * w * 0.27, rz * 0.98)), Vector((rx, rx * rng.uniform(.9, 1.1), rz))))
    return out


def surface_points(body_lobes, rng, per_m2, kind, h):
    """Fibonacci points over each lobe (or the bullet): [(point, normal)]."""
    pts = []
    if kind == "ROUND":
        for c, r in body_lobes:
            area = 4 * math.pi * ((r.x * r.y) ** 1.6 + (r.x * r.z) ** 1.6 + (r.y * r.z) ** 1.6) / 3 ** 1.0
            area = 4 * math.pi * ((((r.x * r.y) ** 1.6 + (r.x * r.z) ** 1.6 + (r.y * r.z) ** 1.6) / 3) ** (1 / 1.6))
            n = max(12, int(area * per_m2))
            for k in range(n):
                z = 1 - 2 * (k + 0.5) / n
                a = k * 2.39996 + rng.uniform(-0.25, 0.25)
                s = math.sqrt(1 - z * z)
                u = Vector((s * math.cos(a), s * math.sin(a), z))
                pts.append((c + Vector((u.x * r.x, u.y * r.y, u.z * r.z)) * rng.uniform(0.93, 1.0),
                            (Vector((u.x / r.x, u.y / r.y, u.z / r.z)).normalized() + Z * 0.12).normalized()))
    return pts


def cypress_points(R, h, rng, per_m2):
    pts = []
    area = math.pi * R * h * 1.1
    n = max(20, int(area * per_m2))
    for k in range(n):
        t = 1 - math.sqrt(1 - (k + 0.5) / n) * 0.97         # fewer toward the tip
        t = min(max(t, 0.02), 0.97)
        r = R * (0.55 + 0.45 * min(1.0, t / 0.22) ** 0.7) * max(0.0, 1.0 - t ** 2.1) ** 0.55
        a = k * 2.39996
        out = Vector((math.cos(a), math.sin(a), 0.0))
        pts.append((out * (r * rng.uniform(0.93, 1.0)) + Z * (t * h), (out + Z * 0.22).normalized()))
    return pts


def add_cards(P, Q, pts, g, rng, L0, tilts):
    for at, n in pts:
        card_ = hedge.card
        dst = Q if rng.random() < 0.5 else P
        card_(dst, rng, at, n, L0 * rng.uniform(0.75, 1.2), 1.0, SPRIGS, tilts)


def build(context, g, name=None, root=None):
    from ..buildings import lod
    from ..props import generated as gen
    rng = random.Random(g.seed * 5 + 1)
    tile = g.leaf / 100.0 * 10.0 * 0.8
    cyp = g.kind == "CYPRESS"
    outer, lining, cards, near, far = (hedge.parts(g.seed * 10 + k) for k in range(5))
    body, farbody = Body(), Body()
    if cyp:
        R, h = g.width / 2, g.height
        body.add_bullet(R, h, rng, 12, 14, 0.04, tile)
        farbody.add_bullet(R, h, rng, 5, 7, 0.0, tile)
        pts = cypress_points(R, h, rng, CARDS_PER_M2 * g.cards * (6.0 / g.leaf) ** 1.5)
        tilts = (8, 32)
    else:
        lb = lobes(g, rng)
        for c, r in lb:
            body.add_ellipsoid(c, r, rng, 2, 0.05, tile)
            farbody.add_ellipsoid(c, r, rng, 1, 0.07, tile)
        pts = surface_points(lb, rng, CARDS_PER_M2 * g.cards * (6.0 / g.leaf) ** 1.5, g.kind, g.height)
        tilts = (22, 62)
    body.put(outer, OUTER)
    body.put(lining, INNER, inward=True, shrink=0.012 + g.leaf / 100 * 0.15)
    farbody.put(far, FAR)
    if g.cards > 0:
        add_cards(cards, near, pts, g, rng, g.leaf / 100.0 * 3.1, tilts)
    keep = {"lod_keep": True, "lod_normals": True}
    objects = [("Outer", outer, {**keep, "lod_to": 1, "lod_cutout": True}),
               ("Lining", lining, {**keep, "lod_to": 1, "lod_cutout": True})]
    if cards.faces:
        objects.append(("Cards", cards, {**keep, "lod_to": 1, "lod_cutout": True}))
    if near.faces:
        objects.append(("CardsNear", near, {"lod_to": 0}))
    objects.append(("Far", far, {**keep, "lod_from": 2}))
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, objects, materials(g.light))
    for label, P, _p in objects:
        ob = next(o for o in root.children_recursive if o.name == f"{root.name}_{label}")
        hedge._normals(ob, P.nors)
        lod._drop_unused_materials(ob.data)
    gen.store(root, TAG, KEY, g, KEYS)
    tris = sum(len(f) - 2 for _l, P, pr in objects if not pr.get("lod_from") for f in P.faces)
    return root, f"{g.width:.2f} x {g.height:.2f} m, {len(cards.faces) + len(near.faces)} cards, {tris:,} triangles"


# --------------------------------------------------------------------------
# Operators, panel
# --------------------------------------------------------------------------

class SHRUB_OT_generate(Operator):
    bl_idname = "shrub_gen.generate"
    bl_label = "Generate Shrub"
    bl_description = "Build a new shrub at the 3D cursor, named shrub-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        from ..props import generated as gen
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root, info = build(context, _settings(context), name=naming.next_name("shrub"))
        return gen.finish(self, context, root, info)


class SHRUB_OT_rebuild(Operator):
    bl_idname = "shrub_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected shrub with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_shrub(context) is not None

    def execute(self, context):
        from ..props import generated as gen
        root, info = build(context, _settings(context), root=selected_shrub(context))
        return gen.finish(self, context, root, info)


class SHRUB_OT_load(Operator):
    bl_idname = "shrub_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected shrub's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_shrub(context) is not None

    def execute(self, context):
        from ..props import generated as gen
        gen.load(selected_shrub(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


def draw(layout, context):
    """The Shrub type's panel (drawn by Nature > Bushes)."""
    from ..props import generated as gen
    g = _settings(context)
    layout.row().prop(g, "kind", expand=True)
    c = layout.column(align=True)
    for k in ("height", "width"):
        c.prop(g, k)
    sub = c.column(align=True)
    sub.enabled = g.kind == "ROUND"
    sub.prop(g, "lobes")
    layout.prop(g, "leaf")
    layout.prop(g, "cards")
    layout.prop(g, "light")
    layout.prop(g, "seed")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("shrub_gen.generate", icon="ADD")
    root = selected_shrub(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("shrub_gen.rebuild", icon="FILE_REFRESH")
        row.operator("shrub_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


classes = (SHRUB_Settings, SHRUB_OT_generate, SHRUB_OT_rebuild, SHRUB_OT_load)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_shrub = PointerProperty(type=SHRUB_Settings)


def unregister():
    del bpy.types.Scene.cs_shrub
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
