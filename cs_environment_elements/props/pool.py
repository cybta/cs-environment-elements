"""Swimming Pool panel (under Props): an Intex-style above-ground frame pool built to the sides, diameter, depth and
fabric colour set here (props/pool_build.py), with LOD1-3 like the buildings.

A pool is a root empty named pool-intex-<n> (origin in the middle, on the ground) in its own collection under
"Props" (tagged roomgen_prop, so the LOD tools treat it like a building), its meshes under it. Generate = a new
pool at the 3D cursor; Rebuild Selected = the selected one again with the panel's settings, where it stands;
Load Settings = the selected pool's settings back into the panel.
"""

import bpy
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from ..core import ui as cs_ui
from . import generated as gen

PREFIX = "pool-intex"
TAG, KEY = "pool_gen", "pool_settings"
# Intex frame pool sizes: (label, diameter m, wall height m)
SIZES = (("10'", 3.05, 0.76), ("12'", 3.66, 0.84), ("15'", 4.57, 1.07), ("16'", 4.88, 1.22), ("18'", 5.49, 1.32),
         ("20'", 6.10, 1.32))


class POOLGEN_Settings(PropertyGroup):
    sides: IntProperty(name="Sides", default=8, min=5, max=16,
                       description="Sides of the pool's plan (8 = octagon); a leg stands at every corner")
    diameter: FloatProperty(name="Diameter (m)", default=4.88, min=1.8, max=10.0, step=10, precision=2,
                            description="Across the corners (the widest way); the panel shows the width across the "
                                        "sides too")
    wall_height: FloatProperty(name="Wall Height (m)", default=1.22, min=0.5, max=1.6, step=5, precision=2)
    fabric_color: FloatVectorProperty(name="Fabric", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0,
                                      default=(0.09, 0.36, 0.72),
                                      description="Colour of the PVC wall and the rail sleeves; the inside "
                                                  "liner is a lighter tint of it")
    bulge: FloatProperty(name="Bulge (m)", default=0.03, min=0.0, max=0.1, step=0.5,
                         description="How far the filled wall bows out between the legs")
    water: BoolProperty(name="Water", default=True)
    fill: FloatProperty(name="Fill", default=0.85, min=0.1, max=0.95, subtype="FACTOR",
                        description="Water level, as a share of the wall height")
    ladder: BoolProperty(name="Ladder", default=True, description="An A-frame ladder over the wall on the -Y side")
    pump: BoolProperty(name="Filter Pump", default=True, description="A cartridge filter pump with two hoses")
    ground_cloth: BoolProperty(name="Ground Cloth", default=True,
                               description="A dark ground cloth 30 cm past the corners; the pool stands on it")


KEYS = [k for k in POOLGEN_Settings.__annotations__]


def _settings(context):
    return context.scene.cs_pool


def selected_pool(context):
    return gen.selected(context, TAG)


def build(context, g, name=None, root=None):
    """(Re)build a pool -> (root, summary). With `root` it is rebuilt in place."""
    from . import pool_build
    root = gen.root_for(context, name, root)
    p = pool_build.build(g)
    gen.add_meshes(root, p.objects, pool_build.materials(tuple(g.fabric_color)))
    gen.store(root, TAG, KEY, g, KEYS)
    return root, p.summary()


class POOLGEN_OT_generate(Operator):
    bl_idname = "pool_gen.generate"
    bl_label = "Generate Pool"
    bl_description = "Build a new pool at the 3D cursor, named pool-intex-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root, info = build(context, _settings(context), name=naming.next_name(PREFIX))
        return gen.finish(self, context, root, info)


class POOLGEN_OT_rebuild(Operator):
    bl_idname = "pool_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected pool with the settings shown, where it stands, keeping its name"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_pool(context) is not None

    def execute(self, context):
        root, info = build(context, _settings(context), root=selected_pool(context))
        return gen.finish(self, context, root, info)


class POOLGEN_OT_load(Operator):
    bl_idname = "pool_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected pool's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_pool(context) is not None

    def execute(self, context):
        gen.load(selected_pool(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class POOLGEN_OT_size(Operator):
    bl_idname = "pool_gen.size"
    bl_label = "Pool Size"
    bl_description = "A standard frame-pool size: diameter and wall height"
    bl_options = {"REGISTER", "UNDO"}

    diameter: FloatProperty()
    height: FloatProperty()

    def execute(self, context):
        g = _settings(context)
        g.diameter, g.wall_height = self.diameter, self.height
        return {"FINISHED"}


class POOLGEN_PT_panel(Panel):
    bl_label = "Swimming Pool"
    bl_options = {"DEFAULT_CLOSED"}        # every collapsible panel starts closed (user, 2026-11-29)
    bl_idname = "POOLGEN_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = cs_ui.CATEGORY
    bl_parent_id = "CSENV_PT_props"

    @classmethod
    def poll(cls, context):
        st = getattr(context.scene, "cs_props", None)          # a modern generator: under Props > New only
        return st is None or st.style == "NEW"

    def draw(self, context):
        import math
        g = _settings(context)
        layout = self.layout
        layout.label(text="Intex-style frame pool", icon="MOD_FLUIDSIM")
        row = layout.row(align=True)
        for label, d, h in SIZES:
            op = row.operator("pool_gen.size", text=label)
            op.diameter, op.height = d, h
        c = layout.column(align=True)
        c.prop(g, "sides")
        c.prop(g, "diameter")
        c.prop(g, "wall_height")
        across = g.diameter * math.cos(math.pi / g.sides)
        layout.label(text=f"{across:.2f} m across the sides", icon="INFO")
        layout.prop(g, "fabric_color")
        layout.prop(g, "bulge")
        row = layout.row(align=True)
        row.prop(g, "water")
        sub = row.row(align=True)
        sub.enabled = g.water
        sub.prop(g, "fill", slider=True)
        row = layout.row(align=True)
        row.prop(g, "ladder", toggle=True)
        row.prop(g, "pump", toggle=True)
        row.prop(g, "ground_cloth", toggle=True)
        big = layout.row()
        big.scale_y = 1.5
        big.operator("pool_gen.generate", icon="ADD")
        root = selected_pool(context)
        if root is not None:
            row = layout.row(align=True)
            row.operator("pool_gen.rebuild", icon="FILE_REFRESH")
            row.operator("pool_gen.load", icon="IMPORT")
        gen.draw_lods(layout, context, root)


classes = (POOLGEN_Settings, POOLGEN_OT_generate, POOLGEN_OT_rebuild, POOLGEN_OT_load, POOLGEN_OT_size,
           POOLGEN_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_pool = PointerProperty(type=POOLGEN_Settings)


def unregister():
    del bpy.types.Scene.cs_pool
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
