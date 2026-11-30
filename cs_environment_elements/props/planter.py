"""Planters and pots, built to size (user, 2026-11-30: "planters and pots: nothing movable for terraces or entrances...
add multiple material for it"): shown in Props > Planters & Pots as the "Planter" piece (the catalog item's panel is
draw() here). Seven shapes, the materials of planter_mats.MATERIALS, on the ground, a recessed plinth or legs, with
soil, mulch or gravel on top and a plant, or empty for your own (geometry: planter_build, plants: planter_plants).

A planter is a root empty named planter-<shape>-<n> (origin on the ground in the middle, a trough along X) in its own
collection under "Props", with LOD1-3. Generate = a new one at the 3D cursor; Rebuild Selected = the selected one again
with the settings shown, where it stands; Material to Selected = only the material and colour, on every selected
planter; Load Settings = the selected one's settings back into the panel.
"""

import json

import bpy
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup

from . import generated as gen
from . import planter_mats as pm

TAG, KEY = "planter_gen", "planter_settings"
SHAPES = [("CUBE", "Square", "A square box"), ("TROUGH", "Trough", "A long box"),
          ("TAPER", "Tapered", "Square, narrower at the foot"), ("ROUND", "Cylinder", "A straight round pot"),
          ("POT", "Classic Pot", "A round pot with a collar, narrower at the foot"),
          ("ROUNDED", "Rounded", "A round pot with a belly"), ("BOWL", "Bowl", "A low wide bowl")]
PLANTS = [("NONE", "None", "Empty, only the planting surface"), ("FERN", "Fern", "Nature's fern"),
          ("GRASS", "Grass", "A clump of long grass"), ("FLOWERS", "Flowering Bush", "Nature's pink flowering bush"),
          ("BALL", "Clipped Ball", "A clipped evergreen ball"), ("CONE", "Clipped Cone", "A clipped evergreen cone"),
          ("STANDARD", "Ball on a Stem", "A clipped ball on a bare stem"),
          ("HEDGE", "Hedge", "A clipped block over the whole planter (a dome in round ones)")]
# S / M / L / XL per shape: (size or length, width, height)
SIZES = {
    "CUBE": ((0.3, 0, 0.3), (0.4, 0, 0.4), (0.5, 0, 0.5), (0.7, 0, 0.6)),
    "TROUGH": ((0.6, 0.25, 0.25), (0.9, 0.3, 0.35), (1.2, 0.4, 0.45), (1.8, 0.45, 0.6)),
    "TAPER": ((0.3, 0, 0.4), (0.38, 0, 0.6), (0.45, 0, 0.8), (0.5, 0, 1.0)),
    "ROUND": ((0.28, 0, 0.28), (0.4, 0, 0.4), (0.5, 0, 0.55), (0.7, 0, 0.6)),
    "POT": ((0.2, 0, 0.19), (0.32, 0, 0.3), (0.45, 0, 0.42), (0.65, 0, 0.6)),
    "ROUNDED": ((0.28, 0, 0.26), (0.4, 0, 0.38), (0.55, 0, 0.5), (0.75, 0, 0.7)),
    "BOWL": ((0.4, 0, 0.16), (0.6, 0, 0.24), (0.8, 0, 0.32), (1.1, 0, 0.42)),
}


class PLANTERGEN_Settings(PropertyGroup):
    shape: EnumProperty(name="Shape", items=SHAPES, default="CUBE")
    size: FloatProperty(name="Size (m)", default=0.4, min=0.12, max=2.5, step=5, precision=2,
                        description="Across the top: the side, or the diameter at its widest")
    length: FloatProperty(name="Length (m)", default=0.9, min=0.3, max=4.0, step=10, precision=2)
    width: FloatProperty(name="Width (m)", default=0.3, min=0.15, max=1.5, step=5, precision=2)
    height: FloatProperty(name="Height (m)", default=0.4, min=0.1, max=1.5, step=5, precision=2,
                          description="Of the planter itself, without plinth or legs")
    material: EnumProperty(name="Material", items=[(m[0], m[1], m[2]) for m in pm.MATERIALS], default="CONCRETE")
    color: FloatVectorProperty(name="Colour", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0,
                               default=(0.16, 0.30, 0.36), description="Of the glaze or the paint")
    foot: EnumProperty(name="Foot", default="NONE", items=[
        ("NONE", "Ground", "Standing straight on the ground"),
        ("PLINTH", "Plinth", "On a recessed black plinth: a shadow gap under it"),
        ("LEGS", "Legs", "On a frame with legs")])
    leg_height: FloatProperty(name="Leg Height (m)", default=0.15, min=0.05, max=0.8, step=5, precision=2)
    leg_material: EnumProperty(name="Legs", default="STEEL", items=[
        ("STEEL", "Black Steel", "Square steel tube"), ("OAK", "Oak", "Oak legs and rails")])
    top: EnumProperty(name="Top", items=[(k, label, d) for k, label, d, _m, _u in pm.TOPS], default="SOIL")
    plant: EnumProperty(name="Plant", items=PLANTS, default="NONE")
    plant_size: FloatProperty(name="Plant Size", default=1.0, min=0.5, max=2.0, step=5, precision=2)
    seed: IntProperty(name="Seed", default=1, min=1, description="Which boards, how each plant grows")


KEYS = list(PLANTERGEN_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_planter


def selected_planter(context):
    return gen.selected(context, TAG)


def selected_planters(context):
    """Every planter the selection touches."""
    out = []
    for ob in context.selected_objects:
        while ob.parent is not None:
            ob = ob.parent
        if ob.get(TAG) and ob not in out:
            out.append(ob)
    return out


def prefix(g):
    return {"CUBE": "planter-square", "TROUGH": "planter-trough", "TAPER": "planter-tapered",
            "ROUND": "planter-cylinder", "POT": "planter-pot", "ROUNDED": "planter-rounded",
            "BOWL": "planter-bowl"}[g.shape]


def build(context, g, name=None, root=None):
    from .planter_build import build as make
    objects, mats, info = make(g)
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, objects, mats)
    for ob in root.children_recursive:                    # each mesh carries only the materials it uses
        _trim(ob.data)
    gen.store(root, TAG, KEY, g, KEYS)
    return root, info


def _trim(me):
    from ..buildings import lod
    lod._drop_unused_materials(me)


class PLANTERGEN_OT_generate(Operator):
    bl_idname = "planter_gen.generate"
    bl_label = "Generate Planter"
    bl_description = "Build a new planter at the 3D cursor, named planter-<shape>-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        root, info = build(context, g, name=naming.next_name(prefix(g)))
        return gen.finish(self, context, root, info)


class PLANTERGEN_OT_rebuild(Operator):
    bl_idname = "planter_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected planter with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_planter(context) is not None

    def execute(self, context):
        from ..core import naming
        g = _settings(context)
        root = selected_planter(context)
        root, info = build(context, g, name=naming.keep_or_next(root.name, prefix(g)), root=root)
        return gen.finish(self, context, root, info)


class PLANTERGEN_OT_load(Operator):
    bl_idname = "planter_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected planter's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_planter(context) is not None

    def execute(self, context):
        gen.load(selected_planter(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class PLANTERGEN_OT_material(Operator):
    bl_idname = "planter_gen.material"
    bl_label = "Material to Selected"
    bl_description = "Give every selected planter the material and colour shown; its shape, size and plant stay"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return bool(selected_planters(context))

    def execute(self, context):
        from ..buildings import lod, lod_ui
        g = _settings(context)
        mine = {k: json.loads(json.dumps(list(getattr(g, k)) if k == "color" else getattr(g, k))) for k in KEYS}
        roots = selected_planters(context)
        for root in roots:
            had_lods, level = "lod0_tris" in root, root.get("lod_preview", 0)
            gen.load(root, KEY, g, KEYS)
            g.material, g.color = mine["material"], mine["color"]
            build(context, g, root=root)
            if had_lods:
                lod.build(root)
                lod.show(root, level)
            else:
                lod_ui.after_build(context, root)
        for k, v in mine.items():                         # the panel as it was
            setattr(g, k, v)
        for o in context.selected_objects:
            o.select_set(False)
        for root in roots:
            root.select_set(True)
        context.view_layer.objects.active = roots[-1]
        self.report({"INFO"}, f"{pm.SPEC[g.material][1]} on {len(roots)} planter(s)")
        return {"FINISHED"}


class PLANTERGEN_OT_size(Operator):
    bl_idname = "planter_gen.size"
    bl_label = "Size"
    bl_description = "A usual size for this shape"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty()

    def execute(self, context):
        g = _settings(context)
        a, b, h = SIZES[g.shape][self.index]
        if g.shape == "TROUGH":
            g.length, g.width = a, b
        else:
            g.size = a
        g.height = h
        return {"FINISHED"}


def draw(layout, context):
    """The Planter piece's panel (drawn by Props > Planters & Pots in place of the Add button)."""
    g = _settings(context)
    layout.prop(g, "shape")
    row = layout.row(align=True)
    for i, label in enumerate(("S", "M", "L", "XL")):
        row.operator("planter_gen.size", text=label).index = i
    c = layout.column(align=True)
    if g.shape == "TROUGH":
        c.prop(g, "length")
        c.prop(g, "width")
    else:
        c.prop(g, "size", text="Side (m)" if g.shape in ("CUBE", "TAPER") else "Diameter (m)")
    c.prop(g, "height")
    c = layout.column(align=True)
    c.prop(g, "material")
    if g.material in pm.COLOURED:
        c.prop(g, "color")
    layout.row(align=True).prop(g, "foot", expand=True)
    if g.foot == "LEGS":
        c = layout.column(align=True)
        c.prop(g, "leg_height")
        c.row(align=True).prop(g, "leg_material", expand=True)
    layout.prop(g, "top")
    c = layout.column(align=True)
    c.prop(g, "plant")
    if g.plant != "NONE":
        c.prop(g, "plant_size")
    layout.prop(g, "seed")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("planter_gen.generate", icon="ADD")
    root = selected_planter(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("planter_gen.rebuild", icon="FILE_REFRESH")
        row.operator("planter_gen.load", icon="IMPORT")
    if selected_planters(context):
        layout.operator("planter_gen.material", icon="MATERIAL")
    gen.draw_lods(layout, context, root)


classes = (PLANTERGEN_Settings, PLANTERGEN_OT_generate, PLANTERGEN_OT_rebuild, PLANTERGEN_OT_load,
           PLANTERGEN_OT_material, PLANTERGEN_OT_size)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_planter = PointerProperty(type=PLANTERGEN_Settings)


def unregister():
    del bpy.types.Scene.cs_planter
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
