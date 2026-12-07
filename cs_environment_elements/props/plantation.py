"""Plantation (user, 2026-11-29: "plantation-section / -tent / -boxes ... with flexible sizes"): three generators
shown in Props > Plantation as pieces (the catalog item's panel is a draw function here), each built to the sizes set:

  Greenhouse          a gable greenhouse in polycarbonate, solar panels on its roof, beds inside (greenhouse_build)
  Lean-To Greenhouse  a glass lean-to against a wall, shelves of seed trays (leanto_build)
  Raised Beds         one bed or a kitchen garden of them, planted, stepping stones between (plantation_beds)

Each is a root empty named greenhouse-gable-<n> / greenhouse-leanto-<n> / bed-raised-<n> / beds-raised-garden-<n>
(origin on the ground in the middle; the front faces -Y) in its own collection under "Props", with LOD1-3:
the panels turn into an opaque far material (lod.py lod_mat), the plants give way to a green mound from LOD2.
Generate = a new one at the 3D cursor; Rebuild Selected = the selected one again with the panel's settings, where it
stands; Load Settings = its settings back into the panel.
"""

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Operator, PropertyGroup

from . import generated as gen
from . import plantation_mats as pm

TAG, KEY, KIND = "plantation_gen", "plantation_settings", "plantation_kind"
KINDS = ("GREENHOUSE", "LEANTO", "BEDS")
CROP_ITEMS = [("MIXED", "Mixed", "A different crop in each bed"), ("LETTUCE", "Lettuce", "Rows of lettuce"),
              ("GREENS", "Chard & Kale", "Upright leafy greens"),
              ("FLOWERS", "Marigolds", "Yellow and orange marigolds"),
              ("ONIONS", "Onions", "Close rows of onions"), ("EMPTY", "Soil Only", "Freshly dug, nothing planted")]
# Quick picks for the beds: (label, length, width, height, rows, columns)
BED_PRESETS = (("Single Bed", 2.4, 1.2, 0.3, 1, 1), ("Kitchen Garden", 2.4, 1.2, 0.3, 4, 2),
               ("Tall Bed", 1.8, 0.9, 0.75, 1, 1))


class PLANTATION_Settings(PropertyGroup):
    seed: IntProperty(name="Seed", default=1, min=1, description="Which boards, which crops, where each plant grows")
    crop: EnumProperty(name="Crop", items=CROP_ITEMS, default="MIXED")
    # raised beds
    bed_length: FloatProperty(name="Length (m)", default=2.4, min=0.6, max=6.0, step=10, precision=2)
    bed_width: FloatProperty(name="Width (m)", default=1.2, min=0.4, max=2.0, step=5, precision=2)
    bed_wood: EnumProperty(name="Wood", default="OAK", items=[
        ("OAK", "Oak", "Warm new oak boards"),
        ("OLD", "Old Planks", "The old fences' weathered grey planks (the old neighbourhood's yards)")])
    bed_height: FloatProperty(name="Height (m)", default=0.3, min=0.15, max=1.0, step=5, precision=2,
                              description="Boards about 15 cm high, stacked on edge to this height")
    bed_rows: IntProperty(name="Rows", default=1, min=1, max=12, description="Beds one behind another (along Y)")
    bed_cols: IntProperty(name="Columns", default=1, min=1, max=6, description="Beds side by side (along X)")
    bed_gap_rows: FloatProperty(name="Gap Between Rows (m)", default=0.8, min=0.3, max=4.0, step=10, precision=2)
    bed_gap_cols: FloatProperty(name="Path Between Columns (m)", default=1.2, min=0.3, max=4.0, step=10, precision=2)
    bed_stones: BoolProperty(name="Stepping Stones", default=True,
                             description="Square stones down the middle of each path between columns (paths of 52 cm "
                                         "or more)")
    # gable greenhouse
    gh_width: FloatProperty(name="Width (m)", default=3.0, min=1.8, max=6.0, step=10, precision=2,
                            description="Across the gables (X)")
    gh_length: FloatProperty(name="Length (m)", default=4.2, min=1.8, max=12.0, step=10, precision=2,
                             description="Along the ridge (Y); posts and rafters at most 1 m apart")
    gh_wall: FloatProperty(name="Wall Height (m)", default=1.8, min=1.4, max=2.6, step=5, precision=2,
                           description="Up to the eaves")
    gh_pitch: FloatProperty(name="Roof Pitch (°)", default=32.0, min=20.0, max=45.0, step=100)
    gh_base: FloatProperty(name="Knee Wall (m)", default=0.3, min=0.1, max=0.9, step=5, precision=2,
                           description="Oak boards round the bottom up to this height, the panels above (0.1 = just "
                                       "the sill)")
    gh_solar: BoolProperty(name="Solar Panels", default=True,
                           description="As many 60-cell panels (0.99 x 1.65 m) as fit on one side of the roof")
    gh_solar_side: EnumProperty(name="Side", default="LEFT", items=[
        ("LEFT", "Left (-X)", "On the roof's -X side"), ("RIGHT", "Right (+X)", "On the roof's +X side")])
    gh_beds: BoolProperty(name="Beds Inside", default=True,
                          description="40 cm raised beds along both long walls, a path between them to the door")
    # lean-to greenhouse
    lt_length: FloatProperty(name="Length (m)", default=3.6, min=1.2, max=8.0, step=10, precision=2,
                             description="Along the wall it stands against (X)")
    lt_depth: FloatProperty(name="Depth (m)", default=1.4, min=0.8, max=3.0, step=5, precision=2,
                            description="Out from the wall (Y)")
    lt_back: FloatProperty(name="Back Height (m)", default=2.5, min=1.9, max=3.4, step=5, precision=2)
    lt_front: FloatProperty(name="Front Height (m)", default=2.0, min=1.7, max=3.0, step=5, precision=2,
                            description="Up to the eaves at the front (at least 10 cm under the back)")
    lt_back_wall: EnumProperty(name="Back", default="BOARDS", items=[
        ("BOARDS", "Boards", "Upright oak boards"), ("GLASS", "Glass", "Glazed like the rest"),
        ("OPEN", "Open", "Nothing: it stands against a wall or fence of yours")])
    lt_door: EnumProperty(name="Door", default="FRONT", items=[
        ("FRONT", "Front", "In the front wall, its +X end bay"), ("END", "End", "In the +X end wall"),
        ("NONE", "None", "No door")])
    lt_shelves: IntProperty(name="Shelves", default=3, min=0, max=5,
                            description="Along the back: the bottom one a deeper bench on legs (72 cm), the rest every "
                                        "45 cm above it (closer if the greenhouse is low)")
    lt_shelf_depth: FloatProperty(name="Shelf Depth (m)", default=0.4, min=0.25, max=0.7, step=5, precision=2,
                                  description="Kept to leave a 45 cm path in front of them")
    lt_seedlings: BoolProperty(name="Seed Trays & Pots", default=True,
                               description="Seed trays of seedlings on the shelves, pots and trays on the bench")


KEYS = list(PLANTATION_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_plantation


def selected_root(context):
    return gen.selected(context, TAG)


def prefix(kind, g):
    if kind == "GREENHOUSE":
        return "greenhouse-gable"
    if kind == "LEANTO":
        return "greenhouse-leanto"
    return "bed-raised" if g.bed_rows * g.bed_cols == 1 else "beds-raised-garden"


def build(context, g, kind, name=None, root=None):
    """(Re)build one plantation piece -> (root, summary). With `root` it is rebuilt in place."""
    from ..core import neighborhood_materials as nm
    if kind == "GREENHOUSE":
        from .greenhouse_build import build as make
    elif kind == "LEANTO":
        from .leanto_build import build as make
    else:
        from .plantation_beds import build as make
    K, info = make(g)
    objects = K.objects()
    names = pm.compact([P for _l, P, _p in objects])
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, objects, [nm.ensure(n) for n in names])
    gen.store(root, TAG, KEY, g, KEYS)
    root[KIND] = kind
    return root, info


class PLANTATION_OT_generate(Operator):
    bl_idname = "plantation_gen.generate"
    bl_label = "Generate"
    bl_description = "Build a new one at the 3D cursor with the settings shown"
    bl_options = {"REGISTER", "UNDO"}

    kind: StringProperty(default="BEDS")

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        root, info = build(context, g, self.kind, name=naming.next_name(prefix(self.kind, g)))
        return gen.finish(self, context, root, info)


class PLANTATION_OT_rebuild(Operator):
    bl_idname = "plantation_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected greenhouse or beds with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_root(context) is not None

    def execute(self, context):
        from ..core import naming
        g = _settings(context)
        root = selected_root(context)
        kind = root.get(KIND, "BEDS")
        root, info = build(context, g, kind, name=naming.keep_or_next(root.name, prefix(kind, g)), root=root)
        return gen.finish(self, context, root, info)


class PLANTATION_OT_load(Operator):
    bl_idname = "plantation_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected greenhouse's or beds' settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_root(context) is not None

    def execute(self, context):
        gen.load(selected_root(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class PLANTATION_OT_bed_preset(Operator):
    bl_idname = "plantation_gen.bed_preset"
    bl_label = "Beds"
    bl_description = "Bed size and layout"
    bl_options = {"REGISTER", "UNDO"}

    length: FloatProperty()
    width: FloatProperty()
    height: FloatProperty()
    rows: IntProperty()
    cols: IntProperty()

    def execute(self, context):
        g = _settings(context)
        g.bed_length, g.bed_width, g.bed_height = self.length, self.width, self.height
        g.bed_rows, g.bed_cols = self.rows, self.cols
        return {"FINISHED"}


def _buttons(layout, context, kind):
    big = layout.row()
    big.scale_y = 1.5
    big.operator("plantation_gen.generate", icon="ADD").kind = kind
    root = selected_root(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("plantation_gen.rebuild", icon="FILE_REFRESH")
        row.operator("plantation_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


def draw_greenhouse(layout, context):
    from .greenhouse_build import ridge_height
    g = _settings(context)
    c = layout.column(align=True)
    c.prop(g, "gh_width")
    c.prop(g, "gh_length")
    c.prop(g, "gh_wall")
    c.prop(g, "gh_pitch")
    c.prop(g, "gh_base")
    layout.label(text=f"Ridge {ridge_height(g):.2f} m", icon="INFO")
    row = layout.row(align=True)
    row.prop(g, "gh_solar")
    sub = row.row(align=True)
    sub.enabled = g.gh_solar
    sub.prop(g, "gh_solar_side", text="")
    row = layout.row(align=True)
    row.prop(g, "gh_beds")
    sub = row.row(align=True)
    sub.enabled = g.gh_beds
    sub.prop(g, "crop", text="")
    layout.prop(g, "seed")
    _buttons(layout, context, "GREENHOUSE")


def draw_leanto(layout, context):
    g = _settings(context)
    c = layout.column(align=True)
    c.prop(g, "lt_length")
    c.prop(g, "lt_depth")
    c.prop(g, "lt_back")
    c.prop(g, "lt_front")
    layout.row(align=True).prop(g, "lt_back_wall", expand=True)
    layout.row(align=True).prop(g, "lt_door", expand=True)
    c = layout.column(align=True)
    c.prop(g, "lt_shelves")
    sub = c.column(align=True)
    sub.enabled = g.lt_shelves > 0
    sub.prop(g, "lt_shelf_depth")
    sub.prop(g, "lt_seedlings")
    layout.prop(g, "seed")
    _buttons(layout, context, "LEANTO")


def draw_beds(layout, context):
    g = _settings(context)
    row = layout.row(align=True)
    for label, L, W, H, r, cl in BED_PRESETS:
        op = row.operator("plantation_gen.bed_preset", text=label)
        op.length, op.width, op.height, op.rows, op.cols = L, W, H, r, cl
    c = layout.column(align=True)
    c.prop(g, "bed_length")
    c.prop(g, "bed_width")
    c.prop(g, "bed_height")
    row = layout.row(align=True)
    row.prop(g, "bed_rows")
    row.prop(g, "bed_cols")
    if g.bed_rows > 1 or g.bed_cols > 1:
        c = layout.column(align=True)
        if g.bed_rows > 1:
            c.prop(g, "bed_gap_rows")
        if g.bed_cols > 1:
            c.prop(g, "bed_gap_cols")
            c.prop(g, "bed_stones")
    layout.prop(g, "bed_wood")
    layout.prop(g, "crop")
    layout.prop(g, "seed")
    n = g.bed_rows * g.bed_cols
    tx = g.bed_cols * g.bed_length + (g.bed_cols - 1) * g.bed_gap_cols
    ty = g.bed_rows * g.bed_width + (g.bed_rows - 1) * g.bed_gap_rows
    layout.label(text=f"{n} bed{'s' if n > 1 else ''}, {tx:.2f} x {ty:.2f} m in all", icon="INFO")
    _buttons(layout, context, "BEDS")


classes = (PLANTATION_Settings, PLANTATION_OT_generate, PLANTATION_OT_rebuild, PLANTATION_OT_load,
           PLANTATION_OT_bed_preset)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_plantation = PointerProperty(type=PLANTATION_Settings)


def unregister():
    del bpy.types.Scene.cs_plantation
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
