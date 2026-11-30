"""The garden table, built to size (user, 2026-11-29): shown in Props > New > Yard Furniture as the "Table" piece (the
catalog item's panel is draw() here). Coffee or dining, in the garden furniture's look (props/furniture_geom.
garden_table): the chairs' steel loops at the ends, the top a slat panel in the thick oak border; a round dining table
stands on a steel pedestal with a cross foot.

  Coffee   40 cm high; length and width 0.70 - 1.30 m
  Dining   75 cm high; rectangular, square or round, sized for 4 / 6 / 8 / 10-12 people (the user's chart):
             people   rectangular L x W     round D      square
             4        1.20-1.40 x 0.80-0.90  0.90-1.10   0.90-1.10
             6        1.60-1.80 x 0.90-1.00  1.20-1.40   1.35-1.50
             8        2.00-2.40 x 0.95-1.05  1.50-1.70   1.50-1.65
             10-12    2.60-3.00+ x 1.00-1.10 1.80+       -

A table is a root empty named table-garden-coffee-<n> / table-garden-dining-<n> (origin on the floor in the middle, length
along X) in its own collection under "Props", with LODs (every part kept).
"""

import random

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup

from . import generated as gen

TAG, KEY = "table_gen", "table_settings"
MAT_NAMES = ["C_villa_trim", "C_villa_cladding", "C_oak_slats"]
HEIGHTS = {"COFFEE": 0.40, "DINING": 0.75}
# the middle of each range in the user's chart: people -> rectangular (L, W) / square side / round diameter
BY_PEOPLE = {
    "RECT": {4: (1.30, 0.85), 6: (1.70, 0.95), 8: (2.20, 1.00), 12: (2.80, 1.05)},
    "SQUARE": {4: 1.00, 6: 1.42, 8: 1.58},
    "ROUND": {4: 1.00, 6: 1.30, 8: 1.60, 12: 1.85},
}
PEOPLE_LABEL = {4: "4", 6: "6", 8: "8", 12: "10-12"}


class TABLEGEN_Settings(PropertyGroup):
    kind: EnumProperty(name="Table", default="COFFEE", items=[
        ("COFFEE", "Coffee", "A low table, 40 cm high"), ("DINING", "Dining", "A dining table, 75 cm high")])
    shape: EnumProperty(name="Shape", default="RECT", items=[
        ("RECT", "Rectangular", "Length and width"), ("SQUARE", "Square", "One side"),
        ("ROUND", "Round", "A diameter, on a steel pedestal")])
    coffee_length: FloatProperty(name="Length (m)", default=1.1, min=0.7, max=1.3, step=5, precision=2)
    coffee_width: FloatProperty(name="Width (m)", default=0.7, min=0.7, max=1.3, step=5, precision=2)
    length: FloatProperty(name="Length (m)", default=1.7, min=1.2, max=3.2, step=5, precision=2)
    width: FloatProperty(name="Width (m)", default=0.95, min=0.8, max=1.1, step=5, precision=2)
    side: FloatProperty(name="Side (m)", default=1.42, min=0.9, max=1.65, step=5, precision=2)
    diameter: FloatProperty(name="Diameter (m)", default=1.3, min=0.9, max=2.0, step=5, precision=2)


KEYS = list(TABLEGEN_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_table


def size(g):
    """-> (shape, length, width, height) of the table the settings describe."""
    if g.kind == "COFFEE":
        return "RECT", g.coffee_length, g.coffee_width, HEIGHTS["COFFEE"]
    if g.shape == "SQUARE":
        return "SQUARE", g.side, g.side, HEIGHTS["DINING"]
    if g.shape == "ROUND":
        return "ROUND", g.diameter, g.diameter, HEIGHTS["DINING"]
    return "RECT", g.length, g.width, HEIGHTS["DINING"]


def people(g):
    """How many sit at the dining table (the user's chart), or None for a coffee table."""
    if g.kind == "COFFEE":
        return None
    s = {"RECT": g.length, "SQUARE": g.side, "ROUND": g.diameter}[g.shape]
    steps = {"RECT": (1.45, 1.9, 2.5), "SQUARE": (1.2, 1.5, 9.9), "ROUND": (1.15, 1.45, 1.75)}[g.shape]
    return next((p for p, top in zip((4, 6, 8), steps) if s <= top), 12)


def selected_table(context):
    return gen.selected(context, TAG)


def build(context, g, name=None, root=None):
    from ..buildings import fence_geom
    from ..core import neighborhood_materials as nm
    from .furniture_geom import garden_table
    shape, L, W, H = size(g)
    P = fence_geom.Parts(random.Random(7))
    P.smooth = []
    garden_table(P, random.Random(11), shape, L, W, H, slat_mat=2)
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, [("Table", P, {"lod_keep": True})], [nm.ensure(n) for n in MAT_NAMES])
    gen.store(root, TAG, KEY, g, KEYS)
    p = people(g)
    dims = f"{L:.2f} m round" if shape == "ROUND" else f"{L:.2f} x {W:.2f} m"
    return root, f"{dims}, {H * 100:.0f} cm high" + (f", seats {PEOPLE_LABEL[p]}" if p else "")


def prefix(g):
    return "table-garden-coffee" if g.kind == "COFFEE" else "table-garden-dining"


class TABLEGEN_OT_generate(Operator):
    bl_idname = "table_gen.generate"
    bl_label = "Generate Table"
    bl_description = "Build a new table at the 3D cursor, named table-garden-coffee-<n> / table-garden-dining-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        root, info = build(context, g, name=naming.next_name(prefix(g)))
        return gen.finish(self, context, root, info)


class TABLEGEN_OT_rebuild(Operator):
    bl_idname = "table_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected table with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_table(context) is not None

    def execute(self, context):
        from ..core import naming
        g = _settings(context)
        root = selected_table(context)
        root, info = build(context, g, name=naming.keep_or_next(root.name, prefix(g)), root=root)
        return gen.finish(self, context, root, info)


class TABLEGEN_OT_load(Operator):
    bl_idname = "table_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected table's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_table(context) is not None

    def execute(self, context):
        gen.load(selected_table(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class TABLEGEN_OT_people(Operator):
    bl_idname = "table_gen.people"
    bl_label = "Seats"
    bl_description = "The size for this many people (the middle of the chart's range for the shape)"
    bl_options = {"REGISTER", "UNDO"}

    people: IntProperty()

    def execute(self, context):
        g = _settings(context)
        v = BY_PEOPLE[g.shape].get(self.people)
        if v is None:
            return {"CANCELLED"}
        if g.shape == "RECT":
            g.length, g.width = v
        elif g.shape == "SQUARE":
            g.side = v
        else:
            g.diameter = v
        return {"FINISHED"}


def draw(layout, context):
    """The Table piece's panel (drawn by Props > Yard Furniture in place of the Add button)."""
    g = _settings(context)
    layout.row(align=True).prop(g, "kind", expand=True)
    if g.kind == "COFFEE":
        c = layout.column(align=True)
        c.prop(g, "coffee_length")
        c.prop(g, "coffee_width")
    else:
        layout.row(align=True).prop(g, "shape", expand=True)
        row = layout.row(align=True)
        row.label(text="People:")
        for p in (4, 6, 8, 12):
            sub = row.row(align=True)
            sub.enabled = p in BY_PEOPLE[g.shape]
            sub.operator("table_gen.people", text=PEOPLE_LABEL[p]).people = p
        c = layout.column(align=True)
        if g.shape == "RECT":
            c.prop(g, "length")
            c.prop(g, "width")
        else:
            c.prop(g, "side" if g.shape == "SQUARE" else "diameter")
    p = people(g)
    layout.label(text=f"{HEIGHTS[g.kind] * 100:.0f} cm high" + (f", seats {PEOPLE_LABEL[p]}" if p else ""),
                 icon="INFO")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("table_gen.generate", icon="ADD")
    root = selected_table(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("table_gen.rebuild", icon="FILE_REFRESH")
        row.operator("table_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


classes = (TABLEGEN_Settings, TABLEGEN_OT_generate, TABLEGEN_OT_rebuild, TABLEGEN_OT_load, TABLEGEN_OT_people)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_table = PointerProperty(type=TABLEGEN_Settings)


def unregister():
    del bpy.types.Scene.cs_table
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
