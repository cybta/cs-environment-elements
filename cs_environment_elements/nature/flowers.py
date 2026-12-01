"""Flowers for the gardens (user, 2026-12-01: "model these flowers here for the garden and make them as optimized as
possible", Desktop/ref/flowers): Nature > Bushes > Flowers (nature/bushes_ui.py draws draw()). Tulips, hibiscus,
petunias, and the shrubs of flower_shrubs.py (hydrangea, rose, lavender, coreopsis): one plant, or a round or rectangular bed of them, all in one mesh with one material a level (one draw call).
The plants: nature/flower_plants.py. The picture: tools/make_flower_textures.py.

LOD0 near, LOD1 mid, LOD2 coarse, LOD3 the poster: two crossed cards a plant (a bed of many plants: every other plant, a
little bigger). The levels below LOD0 are stand-ins for buildings/lod.py (lod_from / lod_to).
A root empty named flowers-<kind>-<n>, origin on the ground in the middle, in its own collection under "Props".
"""

import math
import os
import random

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup
from mathutils import Matrix, Vector

from . import flower_plants as fp
from . import flower_climbers as fc
from . import flower_shrubs as fs
from . import grass

TAG, KEY = "flowers_gen", "flowers_settings"
TEX = os.path.join(os.path.dirname(__file__), "textures", "flowers", "flowers_diff.png")
TEX_SHRUBS = os.path.join(os.path.dirname(__file__), "textures", "flowers", "flower_shrubs_diff.png")
MAT, MAT_FAR = "Nature_Flowers", "Nature_FlowersFar"
MAT_SHRUBS, MAT_SHRUBS_FAR = "Nature_FlowerShrubs", "Nature_FlowerShrubsFar"
MIXED = {"TULIP_MIX": ("TULIP_RED", "TULIP_YELLOW")}
THIN_FROM = 6                  # plants in a bed from which the poster drops every other one
# The game's switch distances (user, 2026-12-01): LOD0 to 20 m, LOD1 to 30, LOD2 to 40, the poster to 50, then hidden
# (carpentry simulator/scripts/world/old_neighborhood.gd FLOWER_LODS)


class FLOWERS_Settings(PropertyGroup):
    kind: EnumProperty(name="Flower", default="TULIP_RED", items=[
        ("TULIP_RED", "Red Tulips", "A clump of three red tulips"),
        ("TULIP_YELLOW", "Yellow Tulips", "A clump of three yellow tulips"),
        ("TULIP_MIX", "Mixed Tulips", "Red and yellow tulip clumps, for a bed"),
        ("HIBISCUS", "Hibiscus", "An upright bush with red blooms and buds"),
        ("PETUNIA", "Petunia", "A low mound of purple blooms"),
        ("HYDRANGEA_BLUE", "Hydrangea, Blue", "A round shrub with big blue heads"),
        ("HYDRANGEA_WHITE", "Hydrangea, White", "A round shrub with big white heads"),
        ("HYDRANGEA_PINK", "Hydrangea, Pink", "A round shrub with big pink heads"),
        ("ROSE", "Pink Hibiscus Bush", "A round bush with pink blooms (was the rose bush)"),
        ("LAVENDER", "Lavender", "A tuft of purple spikes"),
        ("COREOPSIS", "Coreopsis", "A low mound of yellow daisies"),
        ("GERANIUM", "Geranium", "Red heads over a small mound of leaves"),
        ("MARIGOLD", "Marigold", "A small mound of orange pompoms"),
        ("CLIMBING_ROSE", "Pink Climber", "Pink blooms up a wall or fence; front to -Y"),
        ("WISTERIA", "Bougainvillea", "Purple bougainvillea hanging along the top of a wall or fence; front to -Y"),
        ("VINE", "Green Climber", "Leaves up a wall or fence; front to -Y")])
    shape: EnumProperty(name="Layout", default="ONE", items=[
        ("ONE", "One Plant", "A single plant"),
        ("ROUND", "Round Bed", "Plants spread over a disc, one mesh"),
        ("BED", "Long Bed", "Plants spread over a rectangle, one mesh")])
    radius: FloatProperty(name="Radius (m)", default=0.6, min=0.1, max=10.0, step=10, precision=2)
    length: FloatProperty(name="Length (m)", default=2.0, min=0.1, max=30.0, step=10, precision=2)
    width: FloatProperty(name="Width (m)", default=0.6, min=0.1, max=10.0, step=10, precision=2)
    spacing: FloatProperty(name="Spacing", default=1.0, min=0.5, max=3.0, step=10, precision=2,
                           description="Room between the plants (1 = just touching); more room, fewer triangles")
    size: FloatProperty(name="Size", default=1.0, min=0.4, max=2.5, step=5, precision=2)
    seed: IntProperty(name="Seed", default=1, min=1, description="Each plant's shape and where it stands")


KEYS = list(FLOWERS_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_flowers


def selected_flowers(context):
    from ..props import generated as gen
    return gen.selected(context, TAG)


def material(far=False, shrubs=False):
    """The picture, two-sided; far: one-sided (the far cards have their own backs)."""
    name = (MAT_SHRUBS_FAR if far else MAT_SHRUBS) if shrubs else (MAT_FAR if far else MAT)
    mat = grass.cutout_material(name, TEX_SHRUBS if shrubs else TEX, None, 0.6)
    mat.use_backface_culling = far
    mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
    return mat


def materials():
    """Slots: near, far; the shrubs' near, far."""
    return [material(), material(far=True), material(shrubs=True), material(far=True, shrubs=True)]


def spots(g):
    """[(kind, x, y, turn, scale, seed)]: rows offset by half a step, each plant moved a little."""
    rng = random.Random(g.seed * 37 + 5)
    kinds = MIXED.get(g.kind, (g.kind,))

    def one(x, y):
        return (rng.choice(kinds), x, y, rng.uniform(0, math.tau), g.size * rng.uniform(0.9, 1.1),
                rng.randrange(1 << 30))
    if g.shape == "ONE":
        k, x, y, _turn, _scale, seed = one(0.0, 0.0)
        return [(k, x, y, 0.0, g.size, seed)]
    if g.kind in fc.KINDS:                                            # one row along the wall, all facing the same way
        n = 1 if g.shape == "ROUND" else max(1, round(g.length / (2 * fp.REACH[g.kind] * g.size * g.spacing)))
        return [(k, g.length * ((i + 0.5) / n - 0.5), 0.0, 0.0, s, seed)
                for i in range(n) for k, _x, _y, _t, s, seed in [one(0.0, 0.0)]] if n > 1 else [(g.kind, 0.0, 0.0, 0.0, g.size, g.seed)]
    reach = fp.REACH[kinds[0]] * g.size
    step = 2 * reach * g.spacing
    hx, hy = (g.length / 2, g.width / 2) if g.shape == "BED" else (g.radius, g.radius)
    ix, iy = max(0.0, hx - 0.8 * reach), max(0.0, hy - 0.8 * reach)    # the outer plants stay inside the bed
    ny = int(2 * iy / (step * 0.87)) + 1
    jig = 0.12 * step
    out = []
    for j in range(ny):
        y = 0.0 if ny == 1 else -iy + 2 * iy * j / (ny - 1)
        nx, x0, x1 = int(2 * ix / step) + 1, -ix, ix
        if j % 2 and nx > 1:
            nx -= 1
            x0, x1 = -ix + ix / nx, ix - ix / nx
        for i in range(nx):
            x = (x0 + x1) / 2 if nx == 1 else x0 + (x1 - x0) * i / (nx - 1)
            px, py = x + rng.uniform(-jig, jig), y + rng.uniform(-jig, jig)
            px, py = min(max(px, -ix), ix), min(max(py, -iy), iy)
            if g.shape == "ROUND" and math.hypot(px, py) > ix + 1e-4:
                continue
            out.append(one(px, py))
    return out or [one(0.0, 0.0)]


def parts(plants, lod, bigger=1.0):
    from .hedge import parts as new
    P = new(0)
    for kind, x, y, turn, scale, seed in plants:
        rot, at = Matrix.Rotation(turn, 3, "Z"), Vector((x, y, 0.0))
        plant = fp.plant(kind, seed, lod)
        for fi, (pts, uvs, nors) in enumerate(plant.faces):
            b = len(P.verts)
            P.verts += [tuple(rot @ p * (scale * bigger) + at) for p in pts]
            P.smooth.append(len(P.faces))
            P.faces.append(list(range(b, b + len(pts))))
            P.uvs.append(list(uvs))
            P.mats.append((1 if fi in plant.far else 0) + (2 if kind in fs.KINDS + fc.KINDS else 0))
            P.nors.append([rot @ n for n in nors])
    return P


def build(context, g, name=None, root=None):
    from ..buildings import lod
    from ..props import generated as gen
    plants = spots(g)
    thin = plants[::2] if len(plants) >= THIN_FROM and g.kind not in fc.KINDS else plants
    levels = [("Near", parts(plants, 0), {"lod_to": 0}),
              ("Mid", parts(plants, 1), {"lod_from": 1, "lod_to": 1}),
              ("Far", parts(plants, 2), {"lod_from": 2, "lod_to": 2}),
              ("Last", parts(thin, fp.POSTER, 1.15 if thin is not plants else 1.0), {"lod_from": 3})]
    keep = {"lod_keep": True, "lod_normals": True, "lod_cutout": True}
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, [(label, P, {**keep, **props}) for label, P, props in levels],
                   materials())
    for label, P, _props in levels:
        ob = next(o for o in root.children_recursive if o.name == f"{root.name}_{label}")
        lod._drop_unused_materials(ob.data)
        ob.data.normals_split_custom_set([tuple(n) for f in P.nors for n in f])
    gen.store(root, TAG, KEY, g, KEYS)
    counts = [sum(len(f) - 2 for f in P.faces) for _l, P, _p in levels]
    n = f"{len(plants)} plants" if len(plants) > 1 else "1 plant"
    return root, f"{n}, {' / '.join(f'{c:,}' for c in counts)} triangles (LOD0-3)"


class FLOWERS_OT_generate(Operator):
    bl_idname = "flowers_gen.generate"
    bl_label = "Generate Flowers"
    bl_description = "Build new flowers at the 3D cursor, named flowers-<kind>-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        from ..props import generated as gen
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        root, info = build(context, g, name=naming.next_name(f"flowers-{naming.slug(g.kind)}"))
        return gen.finish(self, context, root, info)


class FLOWERS_OT_rebuild(Operator):
    bl_idname = "flowers_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected flowers with the settings shown, where they stand"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_flowers(context) is not None and context.mode == "OBJECT"

    def execute(self, context):
        from ..core import naming
        from ..props import generated as gen
        g, root = _settings(context), selected_flowers(context)
        prefix = naming.slug("flowers", g.kind)
        auto = naming.prefix_of(root.name)                         # a name given by hand stays
        name = naming.next_name(prefix) if auto and auto.startswith("flowers-") and auto != prefix else None
        root, info = build(context, g, name=name, root=root)
        return gen.finish(self, context, root, info)


class FLOWERS_OT_load(Operator):
    bl_idname = "flowers_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected flowers' settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_flowers(context) is not None

    def execute(self, context):
        from ..props import generated as gen
        gen.load(selected_flowers(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


ROWS = {"ONE": (), "ROUND": ("radius", "spacing"), "BED": ("length", "width", "spacing")}


def draw(layout, context):
    """The Flowers type's panel (drawn by Nature > Bushes)."""
    from ..props import generated as gen
    g = _settings(context)
    layout.prop(g, "kind")
    layout.row(align=True).prop(g, "shape", expand=True)
    c = layout.column(align=True)
    climber = g.kind in fc.KINDS
    for k in ROWS[g.shape] + ("size", "seed"):
        if not climber or k not in ("radius", "width") and (k != "spacing" or g.shape == "BED"):
            c.prop(g, k)
    if climber:
        layout.label(text="Stands against a wall; Long Bed = a row", icon="INFO")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("flowers_gen.generate", icon="ADD")
    root = selected_flowers(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("flowers_gen.rebuild", icon="FILE_REFRESH")
        row.operator("flowers_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


classes = (FLOWERS_Settings, FLOWERS_OT_generate, FLOWERS_OT_rebuild, FLOWERS_OT_load)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_flowers = PointerProperty(type=FLOWERS_Settings)


def unregister():
    del bpy.types.Scene.cs_flowers
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
