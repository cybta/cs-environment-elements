"""Pergola panel (under Props): a free-standing garden pergola built to the sides, diameter, height, top (oak slats or
a pitched roof in any of the houses' roof materials) and roof pitch set here (props/pergola_build.py), with LOD1-3.

The catalog's Pergolas (Props > Pergolas) are the same pergolas at fixed sizes; this one takes any size. A pergola
is a root empty named pergola-new-<shape>-<n> (origin in the middle, on the ground; a side faces -Y) in its own
collection under "Props". Generate = a new one at the 3D cursor; Rebuild Selected = the selected one again with the
panel's settings, where it stands (renamed if its shape changed); Load Settings = its settings back into the panel.
"""

import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from ..core import ui as cs_ui
from . import generated as gen

TAG, KEY = "pergola_gen", "pergola_settings"
SHAPES = {4: "square", 5: "pentagon", 6: "hexagon", 7: "heptagon", 8: "octagon"}
# Quick picks: (label, sides, diameter across the corners, top) -- the catalog's three
PRESETS = (("Square 3.6", 4, round(3.6 * math.sqrt(2), 3), "SLATS"), ("Pentagon", 5, 4.2, "ROOF"),
           ("Hexagon", 6, 4.2, "ROOF"))


def _roof_items(self, context):
    from . import pergola_build as pb
    return [(k, label, m) for k, label, m in pb.roofs()]


class PERGOLAGEN_Settings(PropertyGroup):
    sides: IntProperty(name="Sides", default=6, min=4, max=12,
                       description="Sides of the pergola's plan (4 = square); a post stands under every corner")
    diameter: FloatProperty(name="Diameter (m)", default=4.2, min=1.5, max=12.0, step=10, precision=2,
                            description="Across the corners of the frame (the widest way); sides longer than 4 m "
                                        "get posts between the corners")
    clear: FloatProperty(name="Clear Height (m)", default=2.5, min=2.0, max=4.0, step=5, precision=2,
                         description="Underside of the frame above the ground")
    top: EnumProperty(name="Top", default="ROOF", items=[
        ("ROOF", "Roof", "A pitched roof like the houses' hip roofs, one face per side up to a peak"),
        ("SLATS", "Slats", "Open oak slats on edge, flush with the top of the frame"),
    ])
    roof: EnumProperty(name="Roof", items=_roof_items, description="The houses' roof materials")
    pitch: FloatProperty(name="Roof Pitch (°)", default=30.0, min=10.0, max=45.0, step=100)
    platform: BoolProperty(name="Wooden Platform", default=False,
                           description="An oak deck under the pergola (25 cm past the frame) with steps down from it")
    platform_h: FloatProperty(name="Height (m)", default=0.6, min=0.1, max=1.5, step=5, precision=2)
    steps: IntProperty(name="Steps", default=3, min=1, max=10,     # 3 steps + the deck (user, 2026-11-29)
                       description="Steps below the deck; the rise is the height split evenly over steps + 1")
    stairs: EnumProperty(name="Stairs", default="AUTO", items=[
        ("AUTO", "Auto", "Across the front on a square, along every side with 5 sides or more"),
        ("FRONT", "Front", "One flight across the front (-Y) side, as wide as it"),
        ("ALL", "All Sides", "A ring of steps along every side"),
    ])


KEYS = list(PERGOLAGEN_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_pergola


def selected_pergola(context):
    return gen.selected(context, TAG)


def prefix(g):
    from ..core import naming
    return naming.slug("pergola", "new", SHAPES.get(g.sides, f"{g.sides}-sided"))


def build(context, g, name=None, root=None):
    """(Re)build a pergola -> (root, summary). With `root` it is rebuilt in place."""
    from ..core import neighborhood_materials as nm
    from . import pergola_build as pb
    roof_mat = dict((k, m) for k, _l, m in pb.roofs()).get(g.roof, "C_roof_red")
    P, names = pb.build(g.sides, g.diameter, g.clear, g.top, roof_mat, g.pitch, seed=g.sides,
                        platform=g.platform_h if g.platform else 0.0, steps=g.steps, stairs=g.stairs)
    if g.top == "SLATS":
        names = names[:2]
    root = gen.root_for(context, name, root)
    # every part kept at every level: the posts are thin enough for LOD3 to drop and leave the top floating
    gen.add_meshes(root, [("Pergola", P, {"lod_keep": True})], [nm.ensure(n) for n in names])
    gen.store(root, TAG, KEY, g, KEYS)
    side = pb.side_length(g.sides, g.diameter)
    return root, (f"{g.sides} sides of {side:.2f} m, {g.diameter:.2f} m across the corners "
                  f"({g.diameter * math.cos(math.pi / g.sides):.2f} m across the sides)")


class PERGOLAGEN_OT_generate(Operator):
    bl_idname = "pergola_gen.generate"
    bl_label = "Generate Pergola"
    bl_description = "Build a new pergola at the 3D cursor, named pergola-new-<shape>-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        root, info = build(context, g, name=naming.next_name(prefix(g)))
        return gen.finish(self, context, root, info)


class PERGOLAGEN_OT_rebuild(Operator):
    bl_idname = "pergola_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected pergola with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_pergola(context) is not None

    def execute(self, context):
        from ..core import naming
        g = _settings(context)
        root = selected_pergola(context)
        root, info = build(context, g, name=naming.keep_or_next(root.name, prefix(g)), root=root)
        return gen.finish(self, context, root, info)


class PERGOLAGEN_OT_load(Operator):
    bl_idname = "pergola_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected pergola's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_pergola(context) is not None

    def execute(self, context):
        gen.load(selected_pergola(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class PERGOLAGEN_OT_preset(Operator):
    bl_idname = "pergola_gen.preset"
    bl_label = "Pergola Shape"
    bl_description = "One of the catalog's pergolas: sides, diameter and top"
    bl_options = {"REGISTER", "UNDO"}

    sides: IntProperty()
    diameter: FloatProperty()
    top: EnumProperty(items=[("ROOF", "Roof", ""), ("SLATS", "Slats", "")])

    def execute(self, context):
        g = _settings(context)
        g.sides, g.diameter, g.top = self.sides, self.diameter, self.top
        return {"FINISHED"}


class PERGOLAGEN_PT_panel(Panel):
    bl_label = "Pergola"
    bl_options = {"DEFAULT_CLOSED"}        # every collapsible panel starts closed (user, 2026-11-29)
    bl_idname = "PERGOLAGEN_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = cs_ui.CATEGORY
    bl_parent_id = "CSENV_PT_props"

    @classmethod
    def poll(cls, context):
        st = getattr(context.scene, "cs_props", None)          # a modern generator: under Props > New only
        return st is None or st.style == "NEW"

    def draw(self, context):
        from . import pergola_build as pb
        g = _settings(context)
        layout = self.layout
        row = layout.row(align=True)
        for label, n, d, top in PRESETS:
            op = row.operator("pergola_gen.preset", text=label)
            op.sides, op.diameter, op.top = n, d, top
        c = layout.column(align=True)
        c.prop(g, "sides")
        c.prop(g, "diameter")
        c.prop(g, "clear")
        side = pb.side_length(g.sides, g.diameter)
        posts = g.sides * max(1, math.ceil((side - 0.12) / pb.MAX_SPAN - 1e-6))
        layout.label(text=f"Sides {side:.2f} m, {g.diameter * math.cos(math.pi / g.sides):.2f} m across them, "
                          f"{posts} posts", icon="INFO")
        layout.row(align=True).prop(g, "top", expand=True)
        if g.top == "ROOF":
            c = layout.column(align=True)
            c.prop(g, "roof")
            c.prop(g, "pitch")
        box = layout.box()
        box.prop(g, "platform")
        if g.platform:
            c = box.column(align=True)
            c.prop(g, "platform_h")
            c.prop(g, "steps")
            box.row(align=True).prop(g, "stairs", expand=True)
            rise = g.platform_h / (g.steps + 1)
            box.label(text=f"Rise {rise * 100:.0f} cm, steps {pb.TREAD * 100:.0f} cm deep", icon="INFO")
        big = layout.row()
        big.scale_y = 1.5
        big.operator("pergola_gen.generate", icon="ADD")
        root = selected_pergola(context)
        if root is not None:
            row = layout.row(align=True)
            row.operator("pergola_gen.rebuild", icon="FILE_REFRESH")
            row.operator("pergola_gen.load", icon="IMPORT")
        gen.draw_lods(layout, context, root)


classes = (PERGOLAGEN_Settings, PERGOLAGEN_OT_generate, PERGOLAGEN_OT_rebuild, PERGOLAGEN_OT_load,
           PERGOLAGEN_OT_preset, PERGOLAGEN_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_pergola = PointerProperty(type=PERGOLAGEN_Settings)


def unregister():
    del bpy.types.Scene.cs_pergola
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
