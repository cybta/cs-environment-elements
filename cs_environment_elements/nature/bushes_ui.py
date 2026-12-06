"""Bushes panel (Nature section, user 2026-11-30: "a section in nature called bushes"). Type row at the top, then that
type's settings:

  Grass           a tuft of 10 triangles that sways in the wind (nature/grass.py)
  Fern            a clump of frond cards, 40 x 20 cm by default, swaying (nature/fern.py)
  Flowering Bush  the Tree Generator's bush (species BUSH: leaf and flower cards, its LODs and export there too);
                  with one selected, its settings here change it at once, as in the Tree Generator
  Grass Cards     the cheapest grass: 1-4 crossed cards a clump, one clump or a patch of them (nature/grass_cards.py)
  Flowers         tulips, hibiscus, petunias: one plant or a bed, with LODs (nature/flowers.py)
  Meadow          Poly Haven's scanned grass tufts, meadow shrubs and moss: one or a patch (nature/meadow.py)

Grass, fern, grass cards, meadow: Generate = a new one at the 3D cursor (grass-<n>, fern-<n>, grass-cards-<n>,
meadow-<n>); Rebuild
Selected = the selected one again with the panel's settings, where it stands; Load Settings = its settings back into
the panel. Space plays the sway.
Flowering bush: Generate = bush-flowering-<n> at the 3D cursor.
"""

import json
import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup

from ..core import ui as cs_ui
from . import grass

NAMES = {"GRASS": "grass", "FERN": "fern", "CARDS": "grass-cards", "MEADOW": "meadow"}
LABELS = {"GRASS": "Grass", "FERN": "Fern", "FLOWERING": "Flowering Bush", "CARDS": "Grass Cards",
          "MEADOW": "Meadow"}


class BUSHES_Settings(PropertyGroup):
    kind: EnumProperty(name="Type", default="GRASS", items=[
        ("GRASS", "Grass", "A tuft of upright blades, 2 triangles each, swaying in the wind"),
        ("FERN", "Fern", "A clump of fern fronds fanning out and arching over, swaying in the wind"),
        ("FLOWERING", "Flowering Bush", "Leaves close together at the ground opening up at the top, with flowers"),
        ("CARDS", "Grass Cards", "The cheapest grass: crossed cards with a picture of a clump, 2 triangles a card"),
        ("HEDGE", "Hedge", "A clipped hedge built to size: a leafy box with sprigs sticking out"),
        ("SHRUB", "Shrub", "A realistic leafy shrub or a slim cypress, in leaf cards with LODs"),
        ("FLOWERS", "Flowers", "Tulips, hibiscus and petunias: one plant or a bed, with LODs"),
        ("MEADOW", "Meadow", "Scanned grass tufts, meadow shrubs and moss (Poly Haven, CC0): one or a patch")])
    seed: IntProperty(name="Seed", default=1, min=1, description="Which way each blade or frond points")
    # grass
    height: FloatProperty(name="Height (m)", default=0.34, min=0.08, max=0.9, step=2, precision=2,
                          description="How tall the tuft stands")
    blades: IntProperty(name="Blades", default=5, min=3, max=8,
                        description="Blades in the tuft, 2 triangles each (5 = 10 triangles)")
    lean: FloatProperty(name="Spread", default=1.0, min=0.0, max=2.0, step=10, precision=2,
                        description="How far the blades fan out from upright")
    dry: FloatProperty(name="Dry Blades", default=0.15, min=0.0, max=1.0, step=5, precision=2,
                       subtype="FACTOR",
                       description="The share of dry blades (the yellow and brown blades of the grass picture)")
    # fern
    fern_diameter: FloatProperty(name="Diameter (m)", default=0.4, min=0.15, max=1.5, step=5, precision=2,
                                 description="Across the clump, tip to tip")
    fern_height: FloatProperty(name="Height (m)", default=0.2, min=0.08, max=0.8, step=2, precision=2)
    fern_fronds: IntProperty(name="Fronds", default=18, min=6, max=32,
                             description="A third stand up in the middle, the rest fan out round them; 16 triangles "
                                         "each")
    fern_droop: FloatProperty(name="Droop", default=1.0, min=0.0, max=2.0, step=10, precision=2,
                              description="How far the fronds arch over (0 = straight)")
    # grass cards
    cc_cards: IntProperty(name="Cards", default=2, min=1, max=4,
                          description="Cards a clump, 1 = a single card, 2 = an X, 3 or more = leaning outward "
                                      "all round (Tilt, Off Center); 2 triangles each")
    cc_tilt: FloatProperty(name="Tilt", default=math.radians(10.0), min=0.0, max=math.radians(45.0), step=100,
                           precision=1, subtype="ANGLE",
                           description="3 cards or more: how far each leans outward, so the grass is seen from above "
                                       "too (0 = upright)")
    cc_offset: FloatProperty(name="Off Center", default=0.06, min=0.0, max=0.5, step=2, precision=2,
                             description="3 cards or more: how far each stands off the middle, as a share of the "
                                         "width, so they don't all cross at one point (0 = through the middle)")
    cc_height: FloatProperty(name="Height (m)", default=0.35, min=0.08, max=1.2, step=2, precision=2)
    cc_width: FloatProperty(name="Width (m)", default=0.35, min=0.08, max=1.2, step=2, precision=2,
                            description="Across a card (the picture is square)")
    cc_count: IntProperty(name="Clumps", default=1, min=1, max=1000,
                          description="1 = one clump; more = a patch scattered over the radius, all one mesh")
    cc_radius: FloatProperty(name="Radius (m)", default=0.6, min=0.05, max=20.0, step=10, precision=2,
                             description="The patch's radius")
    # meadow (nature/meadow.py)
    mp_plant: EnumProperty(name="Plant", default="GRASS", items=[
        ("GRASS", "Grass", "A tuft of real grass blades, 12-40 cm"),
        ("SHRUB", "Shrub", "A slim meadow plant with paired leaves and seed spikes, 25-40 cm"),
        ("MOSS", "Moss", "A patch of moss: tiny strands scattered thickly over the radius")])
    mp_variant: EnumProperty(name="Variant", default="MIX", items=[
        ("MIX", "Mixed", "Each one picked at random"),
        ("A", "A", "Grass: the smallest tuft (12 cm). Shrub: the tallest (40 cm)"),
        ("B", "B", ""), ("C", "C", ""), ("D", "D", ""),
        ("E", "E", "Grass: the biggest tuft (40 cm). Shrub: there are 4, so its D")])
    mp_detail: EnumProperty(name="Detail", default="LIGHT", items=[
        ("LIGHT", "Light", "Game-ready: grass decimated to 30 %, the shrub's and moss's lighter LODs"),
        ("HIGH", "High Detail", "Poly Haven's full meshes, kept just in case")])
    mp_size: FloatProperty(name="Size", default=1.0, min=0.3, max=3.0, step=5, precision=2,
                           description="Scale of every piece (1 = Poly Haven's real size)")
    mp_count: IntProperty(name="Clumps", default=1, min=1, max=500,
                          description="1 = one plant; more = a patch scattered over the radius, all one mesh")
    mp_strands: IntProperty(name="Strands", default=2000, min=10, max=40000,
                            description="Moss strands over the radius, 2-8 triangles each (light); about 10,000 a "
                                        "square metre makes a thick carpet")
    mp_radius: FloatProperty(name="Radius (m)", default=0.25, min=0.03, max=20.0, step=5, precision=2,
                             description="The patch's radius")
    # wind (grass, fern, grass cards, meadow)
    animate: BoolProperty(name="Wind Animation", default=True,
                          description="Shape keys + a looping action: the blades / fronds sway on their own, gusts "
                                      "lean them all (+X); exported as glTF morph targets")
    strength: FloatProperty(name="Strength", default=0.5, min=0.05, max=1.5, step=5, precision=2,
                            description="How far the tips swing")
    loop: FloatProperty(name="Loop (s)", default=4.0, min=1.0, max=12.0, step=50, precision=1,
                        description="The animation's length; it repeats seamlessly")
    # flowering bush (a new one; a selected one is edited through its own Tree Generator settings)
    fb_height: FloatProperty(name="Height", default=0.5, min=0.2, soft_max=3.0, unit="LENGTH")
    fb_width: FloatProperty(name="Width", default=0.6, min=0.2, soft_max=4.0, unit="LENGTH")
    fb_density: FloatProperty(name="Leaf Density", default=1.0, min=0.3, max=2.5)
    fb_leaf_scale: FloatProperty(name="Leaf Scale", default=1.0, min=0.1, soft_max=3.0)
    fb_flowers: IntProperty(name="Flowers", default=12, min=0, soft_max=60,
                            description="Number of flowers. 0 gives a plain leafy bush")


KEYS = list(BUSHES_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_bushes


def kind_of(ob):
    """GRASS / FERN / CARDS for a generated tuft, fern or grass cards (ONION: grass made before the rename),
    FLOWERING for a TreeGen bush, else None."""
    if ob is None:
        return None
    k = ob.get(grass.TAG)
    if k in grass.KINDS:
        return "GRASS"
    if k in ("FERN", "CARDS", "MEADOW"):
        return k
    from . import core
    from .species import SPECIES
    if core.is_tree(ob) and SPECIES[ob.treegen.species].get("bush"):
        return "FLOWERING"
    return None


def _module(kind):
    if kind == "FERN":
        from . import fern
        return fern
    if kind == "CARDS":
        from . import grass_cards
        return grass_cards
    if kind == "MEADOW":
        from . import meadow
        return meadow
    return grass


def _select(context, ob):
    for o in context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob


def _flowering(context, g):
    """A new flowering bush: the scene's Tree Generator values, the bush's starting sizes, then the panel's."""
    from . import core
    from .species import budget, start_values
    base = context.scene.treegen
    values = {k: getattr(base, k) for k in core.COPIED_PROPS}
    values.update(start_values("BUSH", False))
    values["tri_min"], values["tri_max"] = budget("BUSH", False)
    values.update(species="BUSH", hero=False, height=g.fb_height, canopy=g.fb_width, density=g.fb_density,
                  leaf_scale=g.fb_leaf_scale, flowers=g.fb_flowers, seed=g.seed)
    return core.create_tree(context, values, context.scene.cursor.location.copy())


class BUSHES_OT_generate(Operator):
    bl_idname = "bushes_gen.generate"
    bl_label = "Generate"
    bl_description = "Build a new one of the type shown at the 3D cursor"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        if g.kind == "FLOWERING":
            ob = _flowering(context, g)
            info = f"{ob.treegen.tri_count:,} triangles"
        else:
            ob, info = _module(g.kind).build(context, g, name=naming.next_name(NAMES[g.kind]))
        _select(context, ob)
        self.report({"INFO"}, f"{ob.name}: {info}")
        return {"FINISHED"}


class BUSHES_OT_rebuild(Operator):
    bl_idname = "bushes_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected grass, fern, grass cards or meadow with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return kind_of(context.active_object) in NAMES and context.mode == "OBJECT"

    def execute(self, context):
        ob = context.active_object
        ob, info = _module(kind_of(ob)).build(context, _settings(context), ob=ob)
        self.report({"INFO"}, f"{ob.name}: {info}")
        return {"FINISHED"}


class BUSHES_OT_load(Operator):
    bl_idname = "bushes_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected grass, fern, grass cards or meadow's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return kind_of(context.active_object) in NAMES

    def execute(self, context):
        g = _settings(context)
        ob = context.active_object
        stored = ob.get(grass.KEY) or ob.get("onion_settings", "{}")     # made before the rename
        for k, v in json.loads(stored).items():
            if k in KEYS:
                try:
                    setattr(g, k, v)
                except (TypeError, ValueError):
                    pass
        g.kind = kind_of(ob)
        return {"FINISHED"}


def _draw_wind(layout, g):
    box = layout.box()
    box.prop(g, "animate")
    if g.animate:
        c = box.column(align=True)
        c.prop(g, "strength")
        c.prop(g, "loop")


class BUSHES_PT_panel(Panel):
    bl_label = "Bushes"
    bl_options = {"DEFAULT_CLOSED"}        # every collapsible panel starts closed (user, 2026-11-29)
    bl_idname = "BUSHES_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = cs_ui.CATEGORY

    @classmethod
    def poll(cls, context):
        return cs_ui.in_section(context, "NATURE")

    def draw(self, context):
        g = _settings(context)
        layout = self.layout
        layout.grid_flow(columns=2, even_columns=True, align=True).prop(g, "kind", expand=True)
        if g.kind == "HEDGE":                # its own settings, buttons and LODs
            from . import hedge
            hedge.draw(layout, context)
            return
        if g.kind == "SHRUB":
            from . import shrubs
            shrubs.draw(layout, context)
            return
        if g.kind == "FLOWERS":
            from . import flowers
            flowers.draw(layout, context)
            return
        sel = context.active_object
        sel_kind = kind_of(sel)
        if g.kind == "FLOWERING" and sel_kind == "FLOWERING":
            self.draw_selected_bush(layout, sel)
        else:
            c = layout.column(align=True)
            if g.kind == "MEADOW":
                from . import meadow
                meadow.draw(c, g)
            elif g.kind == "GRASS":
                c.prop(g, "height")
                c.prop(g, "blades")
                c.prop(g, "lean")
                c.prop(g, "dry")
            elif g.kind == "FERN":
                c.prop(g, "fern_diameter")
                c.prop(g, "fern_height")
                c.prop(g, "fern_fronds")
                c.prop(g, "fern_droop")
            elif g.kind == "CARDS":
                c.prop(g, "cc_cards")
                sub = c.column(align=True)
                sub.enabled = g.cc_cards >= 3
                sub.prop(g, "cc_tilt")
                sub.prop(g, "cc_offset")
                c.prop(g, "cc_height")
                c.prop(g, "cc_width")
                c.prop(g, "dry")
                c = layout.column(align=True)
                c.prop(g, "cc_count")
                sub = c.column(align=True)
                sub.enabled = g.cc_count > 1
                sub.prop(g, "cc_radius")
            else:
                c.prop(g, "fb_height")
                c.prop(g, "fb_width")
                c.prop(g, "fb_density")
                c.prop(g, "fb_leaf_scale")
                c.prop(g, "fb_flowers")
            if g.kind != "MEADOW":            # meadow.draw puts it under its count
                c.prop(g, "seed")
            if g.kind == "MEADOW":
                from . import meadow
                if g.mp_plant != "MOSS":
                    _draw_wind(layout, g)
                tris, _n = meadow.estimate(g)
                sway = g.animate and g.mp_plant != "MOSS"
                keys = min(meadow.GROUPS, g.mp_count if g.mp_count > 1 else meadow.GROUPS) + 1
                text = f"about {tris:,} triangles" + (f", {keys} shape keys (Space plays)" if sway else "")
            elif g.kind != "FLOWERING":
                _draw_wind(layout, g)
                tris = {"GRASS": g.blades * 2, "FERN": g.fern_fronds * 16,
                        "CARDS": g.cc_cards * 2 * g.cc_count}[g.kind]
                keys = {"GRASS": g.blades + 1, "FERN": 5,
                        "CARDS": min(4, g.cc_count if g.cc_count > 1 else g.cc_cards) + 1}[g.kind]
                text = f"{tris} triangles" + (f", {keys} shape keys (Space plays)" if g.animate else "")
            else:
                text = "LODs and export: Tree Generator panel"
            layout.label(text=text, icon="INFO")
        big = layout.row()
        big.scale_y = 1.5
        big.operator("bushes_gen.generate", text=f"Generate {LABELS[g.kind]}", icon="ADD")
        if sel_kind in NAMES and sel_kind == g.kind:
            row = layout.row(align=True)
            row.operator("bushes_gen.rebuild", icon="FILE_REFRESH")
            row.operator("bushes_gen.load", icon="IMPORT")

    def draw_selected_bush(self, layout, ob):
        s = ob.treegen
        layout.label(text=f"Editing: {ob.name}", icon="OUTLINER_OB_MESH")
        c = layout.column(align=True)
        c.prop(s, "height", text="Height")
        c.prop(s, "canopy", text="Width")
        c.prop(s, "density", text="Leaf Density")
        c.prop(s, "leaf_scale")
        c.prop(s, "flowers")
        c.prop(s, "seed")
        layout.label(text=f"{s.tri_count:,} triangles; LODs and export: Tree Generator", icon="INFO")


classes = (BUSHES_Settings, BUSHES_OT_generate, BUSHES_OT_rebuild, BUSHES_OT_load, BUSHES_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_bushes = PointerProperty(type=BUSHES_Settings)


def unregister():
    del bpy.types.Scene.cs_bushes
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
