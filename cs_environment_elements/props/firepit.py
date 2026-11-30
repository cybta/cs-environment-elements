"""Fire Pit Lounge panel (under Props): a stone-paved patio corner with built-in stone and oak benches, a stacked-stone
fire pit and modern armchairs (ref: the user's picture, 2026-11-29), built to the sizes and choices set here
(props/firepit_build.py), with LOD1-3.

A lounge is a root empty named firepit-lounge-<n> (origin: the patio's middle, on the ground; benches along +Y) in its
own collection under "Props". Generate = a new one at the 3D cursor; Rebuild Selected = the selected one again with
the panel's settings, where it stands; Load Settings = its settings back into the panel.
"""

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from ..core import ui as cs_ui
from . import firepit_build as fb
from . import generated as gen

PREFIX = "firepit-lounge"
TAG, KEY = "firepit_gen", "firepit_settings"


class FIREPIT_Settings(PropertyGroup):
    patio: BoolProperty(name="Patio", default=True, description="A raised paved slab (12 cm) under everything")
    width: FloatProperty(name="Width (m)", default=5.4, min=2.5, max=15.0, step=10, precision=2)
    depth: FloatProperty(name="Depth (m)", default=5.4, min=2.5, max=15.0, step=10, precision=2)
    paving: EnumProperty(name="Paving", items=[(k, label, m) for k, label, m in fb.PAVINGS], default="STONE")
    layout: EnumProperty(name="Benches", default="L", items=[
        ("L", "L", "Along the back and down the left side"),
        ("U", "U", "Along the back and down both sides"),
        ("STRAIGHT", "Straight", "Along the back only"),
        ("NONE", "None", "No benches")])
    side_len: FloatProperty(name="Side Length (m)", default=3.8, min=1.5, max=15.0, step=10, precision=2,
                            description="How far the side benches run forward from the back")
    stone: EnumProperty(name="Stone", items=[(k, label, m) for k, label, m in fb.STONES], default="STACKED",
                        description="The walls, pillars and fire pit")
    lights: BoolProperty(name="Pillar Lights", default=True, description="A step light under each pillar's cap")
    pit: BoolProperty(name="Fire Pit", default=True)
    pit_size: FloatProperty(name="Pit Size (m)", default=1.1, min=0.7, max=2.5, step=5, precision=2)
    pit_height: FloatProperty(name="Pit Height (m)", default=0.42, min=0.25, max=0.8, step=5, precision=2)
    flames: BoolProperty(name="Flames", default=True, description="Flame cards over the lava rocks (emissive)")
    chairs: IntProperty(name="Armchairs", default=2, min=0, max=4, description="Armchairs facing the pit")
    seed: IntProperty(name="Seed", default=1, min=0, description="Slat grain, rocks and flames")


KEYS = list(FIREPIT_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_firepit


def selected_lounge(context):
    return gen.selected(context, TAG)


def build(context, g, name=None, root=None):
    from ..core import neighborhood_materials as nm
    root = gen.root_for(context, name, root)
    lounge = fb.build(g)
    gen.add_meshes(root, lounge.objects, [nm.ensure(n) for n in fb.mat_names(g.stone, g.paving)])
    gen.store(root, TAG, KEY, g, KEYS)
    benches = {"L": "L benches", "U": "U benches", "STRAIGHT": "a straight bench", "NONE": "no benches"}[g.layout]
    return root, f"{g.width:.1f} x {g.depth:.1f} m, {benches}, {g.chairs} armchair(s)"


class FIREPIT_OT_generate(Operator):
    bl_idname = "firepit_gen.generate"
    bl_label = "Generate Lounge"
    bl_description = "Build a new fire pit lounge at the 3D cursor, named firepit-lounge-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root, info = build(context, _settings(context), name=naming.next_name(PREFIX))
        return gen.finish(self, context, root, info)


class FIREPIT_OT_rebuild(Operator):
    bl_idname = "firepit_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected lounge with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_lounge(context) is not None

    def execute(self, context):
        root, info = build(context, _settings(context), root=selected_lounge(context))
        return gen.finish(self, context, root, info)


class FIREPIT_OT_load(Operator):
    bl_idname = "firepit_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected lounge's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_lounge(context) is not None

    def execute(self, context):
        gen.load(selected_lounge(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class FIREPIT_PT_panel(Panel):
    bl_label = "Fire Pit Lounge"
    bl_idname = "FIREPIT_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = cs_ui.CATEGORY
    bl_parent_id = "CSENV_PT_props"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        st = getattr(context.scene, "cs_props", None)          # a modern generator: under Props > New only
        return st is None or st.style == "NEW"

    def draw(self, context):
        g = _settings(context)
        layout = self.layout
        box = layout.box()
        box.prop(g, "patio")
        c = box.column(align=True)
        c.prop(g, "width")
        c.prop(g, "depth")
        if g.patio:
            box.prop(g, "paving")
        box = layout.box()
        box.label(text="Benches")
        box.row(align=True).prop(g, "layout", expand=True)
        if g.layout in ("L", "U"):
            box.prop(g, "side_len")
        box.prop(g, "stone")
        if g.layout != "NONE":
            box.prop(g, "lights")
        box = layout.box()
        box.prop(g, "pit")
        if g.pit:
            c = box.column(align=True)
            c.prop(g, "pit_size")
            c.prop(g, "pit_height")
            box.prop(g, "flames")
        layout.prop(g, "chairs")
        row = layout.row(align=True)
        row.prop(g, "seed")
        big = layout.row()
        big.scale_y = 1.5
        big.operator("firepit_gen.generate", icon="ADD")
        root = selected_lounge(context)
        if root is not None:
            row = layout.row(align=True)
            row.operator("firepit_gen.rebuild", icon="FILE_REFRESH")
            row.operator("firepit_gen.load", icon="IMPORT")
        gen.draw_lods(layout, context, root)


classes = (FIREPIT_Settings, FIREPIT_OT_generate, FIREPIT_OT_rebuild, FIREPIT_OT_load, FIREPIT_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_firepit = PointerProperty(type=FIREPIT_Settings)


def unregister():
    del bpy.types.Scene.cs_firepit
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
