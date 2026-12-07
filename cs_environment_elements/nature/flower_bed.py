"""Planting beds and gravel areas (user, 2026-12-01: what Villa 2's garden was made with, in the plugin): Props > Garden &
Yard > Planting Bed. An outline (rectangle, oval, or a closed curve the user draws, selected) becomes soil or gravel with
a low edging, and the soil is planted with the chosen flowers of Nature > Bushes > Flowers in drifts: big ones in the
middle, small ones to the edge. One root "flowers-bed-<n>" (or "gravel-<n>") with LODs like the flowers': 4 shapes.

The geometry is shared with tools/scenes/villa2_garden.py (smooth, scatter, patch_mesh).
"""

import math
import random

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from . import flower_plants as fp
from . import flowers

TAG, KEY = "flower_bed_gen", "flower_bed_settings"
TOP = 0.06                     # the soil's top over the ground
EDGES = {"STONE": "C_villa_stone", "LIMESTONE": "C_limestone_fine", "STEEL": "C_villa_trim", "OAK": "C_villa_cladding"}
BED_KINDS = ("TULIP_RED", "TULIP_YELLOW", "HIBISCUS", "PETUNIA", "HYDRANGEA_BLUE", "HYDRANGEA_WHITE", "HYDRANGEA_PINK", "ROSE",
             "LAVENDER", "COREOPSIS", "GERANIUM", "MARIGOLD")


# --------------------------------------------------------------------------
# Outlines
# --------------------------------------------------------------------------

def smooth(pts, n=4):
    """A closed outline rounded through its points (centripetal-ish Catmull-Rom, tension 0.5)."""
    out, k = [], len(pts)
    for i in range(k):
        a, b, c, d = (Vector(pts[(i + j) % k]) for j in (-1, 0, 1, 2))
        m0, m1 = (c - a) * .4, (d - b) * .4
        for s in range(n):
            t = s / n
            out.append(b * (2 * t ** 3 - 3 * t ** 2 + 1) + m0 * (t ** 3 - 2 * t ** 2 + t) + c * (3 * t ** 2 - 2 * t ** 3) + m1 * (t ** 3 - t ** 2))
    return out


def inside(p, ring):
    hit = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            hit = not hit
    return hit


def edge_dist(p, ring):
    best = 1e9
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = b - a
        t = max(0.0, min(1.0, (p - a).dot(d) / max(d.length_squared, 1e-9)))
        best = min(best, (a + d * t - p).length)
    return best


def area_of(ring):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def curve_points(context, ob, step=0.25):
    """A curve object's points in world space, evened out to about `step`. -> ([Vector], closed)"""
    ev = ob.evaluated_get(context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    closed = bool(ob.data.splines and ob.data.splines[0].use_cyclic_u)
    if len(pts) < 2:
        return pts, closed
    path = pts + pts[:1] if closed else pts
    L = sum((b - a).length for a, b in zip(path, path[1:]))
    n = max(3 if closed else 1, round(L / step))
    out, want, gone = [], 0, 0.0
    for a, b in zip(path, path[1:]):
        d = (b - a).length
        while want <= n and want * L / n <= gone + d + 1e-6:
            out.append(a.lerp(b, min(1.0, (want * L / n - gone) / d) if d > 1e-9 else 0.0))
            want += 1
        gone += d
    return (out[:n] if closed else out), closed


def patch_mesh(name, ring, mat, top, base=0.0, edge_mat="C_villa_stone", width=0.09, rise=0.05):
    """A flat area inside `ring`, `top` over `base`, with a low edging round it (rise over the area): one mesh."""
    from ..core import neighborhood_materials as nm
    from ..props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    if area_of(ring) < 0:
        ring = ring[::-1]
    k = len(ring)
    inner = []
    for i in range(k):
        d = (ring[(i + 1) % k] - ring[i - 1]).normalized()
        inner.append(ring[i] + Vector((-d.y, d.x)) * width)
    ze, zt = base + top + rise, base + top

    def V3(p, zz):
        return Vector((p.x, p.y, zz))
    verts, faces, uvs, idx = [], [], [], []

    def add(pts, u, m):
        b = len(verts)
        verts.extend(pts)
        faces.append(list(range(b, b + len(pts))))
        uvs.append(u)
        idx.append(m)
    for tri in tessellate_polygon([[V3(p, 0) for p in inner]]):
        t = [inner[i if isinstance(i, int) else i[0]] for i in tri]
        if (t[1] - t[0]).cross(t[2] - t[0]) < 0:
            t.reverse()
        add([V3(p, zt) for p in t], [(p.x, p.y) for p in t], 0)
    s = 0.0
    for i in range(k):
        a, b, p, q = ring[i], ring[(i + 1) % k], inner[i], inner[(i + 1) % k]
        e = s + (b - a).length
        add([V3(a, base - .03), V3(b, base - .03), V3(b, ze), V3(a, ze)], [(s, 0), (e, 0), (e, ze - base + .03), (s, ze - base + .03)], 1)
        add([V3(a, ze), V3(b, ze), V3(q, ze), V3(p, ze)], [(s, .2), (e, .2), (e, .2 + width), (s, .2 + width)], 1)
        add([V3(p, ze), V3(q, ze), V3(q, zt - .01), V3(p, zt - .01)], [(s, .4), (e, .4), (e, .46), (s, .46)], 1)
        s = e
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for p, u in zip(me.polygons, uvs):
        for li, c in zip(p.loop_indices, u):
            uv.data[li].uv = c
    for m in (mat, edge_mat):
        me.materials.append(nm.ensure(m))
    me.polygons.foreach_set("material_index", idx)
    return me


def scatter(ring, mix, seed, avoid=(), spread=1.0, scale=1.0):
    """Plants filling an outline in drifts: the area is shared between patches of one kind each (mix: kinds, repeated
    for more), big ones keep to the middle, small ones come to the edge. avoid: [(x, y, radius)]."""
    r = random.Random(seed)
    x0, x1 = min(p.x for p in ring), max(p.x for p in ring)
    y0, y1 = min(p.y for p in ring), max(p.y for p in ring)

    def pick():
        return Vector((r.uniform(x0, x1), r.uniform(y0, y1)))
    area = abs(area_of(ring))
    patches, order = [], list(mix)
    r.shuffle(order)
    want = max(len(order), round(area / 1.3))
    for k in range(want):
        best = max((p for p in (pick() for _ in range(60)) if inside(p, ring)),
                   key=lambda p: min([(p - q).length for q, _k in patches] or [1]), default=None)
        if best is not None:
            patches.append((best, order[k % len(order)]))
    out, done = [], []
    for _ in range(int(area * 160) if patches else 0):
        p = pick()
        if not inside(p, ring):
            continue
        kind = min(patches, key=lambda q: (q[0] - p).length)[1]
        s = scale * r.uniform(.88, 1.12)
        R = fp.REACH[kind] * s
        if edge_dist(p, ring) < R * .8 + .06:
            s *= .72                                              # a smaller one fits nearer the edge
            R *= .72
            if edge_dist(p, ring) < R * .8 + .06:
                continue
        if any((p - q).length < (R + t) * .86 * spread for q, t in done):
            continue
        if any((p.x - ax) ** 2 + (p.y - ay) ** 2 < (ar + R * .8) ** 2 for ax, ay, ar in avoid):
            continue
        done.append((p, R))
        out.append((kind, p.x, p.y, r.uniform(0, math.tau), s, r.randrange(1 << 30)))
    return out


# --------------------------------------------------------------------------
# The generator
# --------------------------------------------------------------------------

class FLOWERBED_Settings(PropertyGroup):
    shape: EnumProperty(name="Outline", default="OVAL", items=[
        ("RECT", "Rectangle", "A rectangle"), ("OVAL", "Oval", "An oval"),
        ("DROP", "Teardrop", "Round at +X, narrowing to a blunt end at -X"),
        ("CURVE", "Curve", "The selected closed curve, as drawn (any shape)")])
    length: FloatProperty(name="Length (m)", default=3.0, min=0.4, max=40.0, step=10, precision=2)
    width: FloatProperty(name="Width (m)", default=1.4, min=0.4, max=40.0, step=10, precision=2)
    fill: EnumProperty(name="Filled With", default="SOIL", items=[
        ("SOIL", "Planted Soil", "Soil with flowers"), ("BARE", "Bare Soil", "Soil only"), ("GRAVEL", "Gravel", "A gravel area")])
    edge: EnumProperty(name="Edging", default="STONE", items=[
        ("STONE", "Grey Stone", ""), ("LIMESTONE", "Limestone", ""), ("STEEL", "Anthracite Steel", ""), ("OAK", "Oak", "")])
    edge_w: FloatProperty(name="Edging Width (m)", default=0.09, min=0.02, max=0.4, step=1, precision=3)
    mix: EnumProperty(name="Flowers", options={"ENUM_FLAG"}, default={"LAVENDER", "ROSE", "COREOPSIS"},
                      items=[(k, k.replace("_", " ").title(), "") for k in BED_KINDS])
    spread: FloatProperty(name="Spacing", default=1.0, min=0.7, max=3.0, step=10, precision=2,
                          description="Room between the plants; more room, fewer triangles")
    scale: FloatProperty(name="Plant Size", default=1.0, min=0.5, max=2.0, step=5, precision=2)
    seed: IntProperty(name="Seed", default=1, min=1)


KEYS = list(FLOWERBED_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_flower_bed


def selected_bed(context):
    from ..props import generated as gen
    return gen.selected(context, TAG)


def outline(context, g, curve=None):
    """-> (ring round its own middle, where the middle stands)"""
    if g.shape == "CURVE":
        pts, _closed = curve_points(context, curve)
        z = min(p.z for p in pts)
        mid = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, z))
        return [Vector((p.x - mid.x, p.y - mid.y)) for p in pts], mid
    a, b = g.length / 2, g.width / 2
    if g.shape in ("OVAL", "DROP"):
        n = max(16, min(64, round(math.pi * (a + b) / .2)))
        ts = [k * math.tau / n for k in range(n)]
        if g.shape == "OVAL":
            ring = [Vector((a * math.cos(t), b * math.sin(t))) for t in ts]
        else:                                     # (user, 2026-12-06: a bed like the picture's, one end narrower)
            ring = [Vector((a * math.cos(t), b * math.sin(t) * (0.42 + 0.58 * (1 + math.cos(t)) / 2) ** 0.8)) for t in ts]
            ring = [Vector((p.x, p.y / 0.796)) for p in ring]     # the widest point is then the width asked
    else:
        ring = [Vector(p) for p in ((-a, -b), (a, -b), (a, b), (-a, b))]
    return ring, context.scene.cursor.location.copy()


def build(context, g, name=None, root=None, curve=None):
    from ..buildings import lod
    from ..props import generated as gen
    old = [Vector(p) for p in root.get("flower_bed_ring", [])] if root is not None else []
    if g.shape == "CURVE" and curve is None and old:
        ring, at = old, None                                         # a rebuild: the outline it was made with
    else:
        ring, at = outline(context, g, curve)
    fresh = root is None
    root = gen.root_for(context, name, root)
    if fresh:
        root.location = at
    root["flower_bed_ring"] = [list(p) for p in ring]
    gravel = g.fill == "GRAVEL"
    me = patch_mesh(root.name + "_Ground", ring, "C_world_gravel" if gravel else "C_bed_soil", .012 if gravel else TOP,
                    edge_mat=EDGES[g.edge], width=g.edge_w, rise=.03 if gravel else .05)
    ob = bpy.data.objects.new(me.name, me)
    ob.parent = root
    for k in ("roomgen_prop_part", "lod_keep", "lod_nocull"):
        ob[k] = True
    root.users_collection[0].objects.link(ob)
    counts, plants = [len(me.loop_triangles) or sum(len(p.vertices) - 2 for p in me.polygons)] * 4, []
    if g.fill == "SOIL" and g.mix:
        plants = scatter(ring, sorted(g.mix), g.seed, (), g.spread, g.scale)
    if plants:
        thin = plants[::2] if len(plants) >= flowers.THIN_FROM else plants
        levels = []
        for lv, (label, props) in enumerate((("Near", {"lod_to": 0}), ("Mid", {"lod_from": 1, "lod_to": 1}),
                                             ("Far", {"lod_from": 2, "lod_to": 2}), ("Last", {"lod_from": 3}))):
            P = flowers.parts(thin if lv == fp.POSTER else plants, lv, 1.15 if lv == fp.POSTER and thin is not plants else 1.0)
            P.verts = [(x, y, z + TOP) for x, y, z in P.verts]
            levels.append((label, P, dict(props, lod_keep=True, lod_normals=True, lod_cutout=True)))
            counts[lv] += sum(len(f) - 2 for f in P.faces)
        gen.add_meshes(root, levels, flowers.materials())
        for label, P, _props in levels:
            fl = next(o for o in root.children_recursive if o.name == f"{root.name}_{label}")
            lod._drop_unused_materials(fl.data)
            fl.data.normals_split_custom_set([tuple(n) for f in P.nors for n in f])
    root[TAG] = True
    import json
    root[KEY] = json.dumps({k: sorted(getattr(g, k)) if k == "mix" else getattr(g, k) for k in KEYS})
    return root, f"{abs(area_of(ring)):.1f} m2, {len(plants)} plants, {' / '.join(f'{c:,}' for c in counts)} triangles (LOD0-3)"


def _curve(context):
    ob = context.active_object
    return ob if ob is not None and ob.type == "CURVE" else None


class FLOWERBED_OT_generate(Operator):
    bl_idname = "flower_bed_gen.generate"
    bl_label = "Generate Planting Bed"
    bl_description = "Build a bed or gravel area at the 3D cursor, or inside the selected closed curve"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        from ..props import generated as gen
        g, curve = _settings(context), _curve(context)
        if g.shape == "CURVE" and (curve is None or not curve.data.splines or not curve.data.splines[0].use_cyclic_u):
            self.report({"ERROR"}, "Select a closed curve (Curve > Toggle Cyclic) first")
            return {"CANCELLED"}
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root, info = build(context, g, naming.next_name("gravel" if g.fill == "GRAVEL" else "flowers-bed"), curve=curve)
        return gen.finish(self, context, root, info)


class FLOWERBED_OT_rebuild(Operator):
    bl_idname = "flower_bed_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected bed with the settings shown, where it stands (a drawn outline is kept)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_bed(context) is not None and context.mode == "OBJECT"

    def execute(self, context):
        from ..props import generated as gen
        root, info = build(context, _settings(context), root=selected_bed(context))
        return gen.finish(self, context, root, info)


class FLOWERBED_OT_load(Operator):
    bl_idname = "flower_bed_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected bed's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_bed(context) is not None

    def execute(self, context):
        import json
        g = _settings(context)
        for k, v in json.loads(selected_bed(context).get(KEY, "{}")).items():
            if k in KEYS:
                setattr(g, k, set(v) if k == "mix" else v)
        return {"FINISHED"}


def draw(layout, context):
    """The Planting Bed's panel (drawn as a piece of Props > Garden & Yard)."""
    from ..props import generated as gen
    g = _settings(context)
    layout.row(align=True).prop(g, "shape", expand=True)
    c = layout.column(align=True)
    if g.shape == "CURVE":
        ob = _curve(context)
        c.label(text=f"Curve: {ob.name}" if ob else "Select a closed curve", icon="CURVE_DATA")
    else:
        c.prop(g, "length")
        c.prop(g, "width")
    layout.prop(g, "fill")
    c = layout.column(align=True)
    c.prop(g, "edge")
    c.prop(g, "edge_w")
    if g.fill == "SOIL":
        layout.label(text="Flowers (Shift: several)")
        layout.grid_flow(columns=2, even_columns=True, align=True).prop(g, "mix")
        c = layout.column(align=True)
        for k in ("spread", "scale", "seed"):
            c.prop(g, k)
    big = layout.row()
    big.scale_y = 1.5
    big.operator("flower_bed_gen.generate", icon="ADD")
    root = selected_bed(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("flower_bed_gen.rebuild", icon="FILE_REFRESH")
        row.operator("flower_bed_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


classes = (FLOWERBED_Settings, FLOWERBED_OT_generate, FLOWERBED_OT_rebuild, FLOWERBED_OT_load)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_flower_bed = PointerProperty(type=FLOWERBED_Settings)


def unregister():
    del bpy.types.Scene.cs_flower_bed
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
