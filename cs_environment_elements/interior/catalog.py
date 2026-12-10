"""Furniture pieces, by kind and style.

Old = the worn set from the user's "old furniture" folder (assets/old), plus the code-built old room pieces
(beds, storage, kitchen units, rugs...: tools/furniture/old/make_room_set.py writes their .blends).
New = the modern set from carpentry simulator/ref/3D Models/furniture (assets/new).
Add a piece: drop its .blend (and textures, in that style's textures/) into the folder
and add an Item below. `objects` names the file's top-level objects to use when the
file holds more than the piece. `name` is what copies are called: <name>-1, <name>-2...
(thing-style-variant). A piece with variants names its default one in `objects` too (Add All places that).
"""

from ..core.library import KEEP, Item

KITCHEN = "old/kitchen_units_old.blend"        # the old worn-wood kitchen units, one object each

# New kinds go at the end: the panel stores a kind by its number in this list.
KINDS = [
    ("SOFA", "Sofa", "OUTLINER_OB_POINTCLOUD", {
        "OLD": [Item("old_armchair", "Wingback Armchair", "old/sofa_1_seater.blend", name="armchair-old-wingback"),
                Item("old_sofa_2", "Sofa, 2 Seater", "old/sofa_2_seater.blend", name="sofa-old-2seat"),
                Item("old_sofa_3", "Sofa, 3 Seater", "old/sofa_3_seater.blend", name="sofa-old-3seat")],
        "NEW": [Item("new_couch", "Couch", "new/couch.blend", name="sofa-new-couch")],
    }),
    ("CHAIR", "Chair", "OUTLINER_OB_ARMATURE", {
        "OLD": [Item("old_bentwood_chair", "Bentwood Chair", "old/old_bentwood_chair.blend",
                     name="chair-old-bentwood"),
                Item("old_bar_stool", "Bentwood Bar Stool", "old/old_bentwood_bar_stool.blend",
                     name="stool-old-bentwood")],
        "NEW": [Item("new_chair", "Chair", "new/chair.blend", name="chair-new")],
    }),
    ("TABLE", "Table", "MESH_PLANE", {
        "OLD": [Item("old_bentwood_table", "Bentwood Table", "old/old_bentwood_table.blend",
                     name="table-old-bentwood"),
                Item("old_desk", "Writing Desk", "old/desk_old.blend", name="desk-old")],
        "NEW": [Item("new_table", "Dining Table", "new/table.blend", name="table-new-dining"),
                Item("new_coffee_table", "Coffee Table", "new/coffee-table.blend", name="table-new-coffee")],
    }),
    ("BED", "Bed", "MESH_CUBE", {
        "OLD": [Item("old_bed", "Wooden Bed (made up)", "old/bed_old.blend", ["BedOld140"], name="bed-old",
                     variant_label="Size",
                     variants=[("DOUBLE", "Double 140", ["BedOld140"]), ("SINGLE", "Single 90", ["BedOld90"]),
                               ("BROKEN", "Broken Frame 140 (no bedding)", ["BedOldBroken140"])])],
        "NEW": [Item("new_bed", "Bed (with pillows and throw)", "new/bed.blend", name="bed-new"),
                Item("new_mattress_single", "Mattress, Single 90x200", "new/mattress-single.blend",
                     name="mattress-new-single"),
                Item("new_mattress_double", "Mattress, Double 140x200", "new/mattress-double.blend",
                     name="mattress-new-double"),
                Item("new_mattress_queen", "Mattress, Queen 160x200", "new/mattress-queen.blend",
                     name="mattress-new-queen"),
                Item("new_mattress_king", "Mattress, King 180x200", "new/mattress-king.blend",
                     name="mattress-new-king"),
                Item("new_pillow", "Pillow", "new/pillow.blend", name="pillow-new")],
    }),
    ("KITCHEN", "Kitchen", "OUTLINER_OB_GREASEPENCIL", {
        "OLD": [Item("old_fridge", "Fridge (50s)", "old/fridge_50s.blend", name="fridge-old-50s"),
                Item("old_gas_stove", "Gas Stove (80s)", "old/gas_stove_80s.blend", name="stove-old-gas-80s"),
                Item("old_fridge_dirty", "Fridge (50s), Dirty", "old/fridge_50s_dirty.blend",
                     name="fridge-old-50s-dirty"),
                Item("old_gas_stove_dirty", "Gas Stove (80s), Dirty", "old/gas_stove_80s_dirty.blend",
                     name="stove-old-gas-80s-dirty"),
                Item("old_kitchen_unit", "Kitchen Unit 60 (with worktop)", KITCHEN, ["KitchenOldDrawers60"],
                     name="kitchen-old",
                     variant_label="Front", variants=[("DRAWERS", "Three Drawers", ["KitchenOldDrawers60"]),
                                                      ("CUPBOARD", "Door", ["KitchenOldCupboard60"]),
                                                      ("DRAWER_DOOR", "Drawer over Door", ["KitchenOldDrawerDoor60"]),
                                                      ("SINK", "Belfast Sink + Taps", ["KitchenOldSink60"]),
                                                      ("SINK_DIRTY", "Belfast Sink + Taps, Dirty",
                                                       ["KitchenOldSink60Dirty"])]),
                Item("old_kitchen_wall", "Kitchen Wall Cupboard 60", KITCHEN, ["KitchenOldWallCupboard60"],
                     mount=KEEP, note="Cursor = wall, under the cupboard's back (about 1.45 m up)",
                     name="kitchen-old-wall-cupboard"),
                Item("old_pantry", "Larder Cupboard 75", KITCHEN, ["KitchenOldPantry75"], name="kitchen-old-pantry")],
        "NEW": [Item("new_kitchen_sink", "Kitchen Sink + Tap", "new/kitchen-sink.blend", mount=KEEP,
                     note="Cursor = worktop surface (the basin sits into it)", name="sink-new-kitchen")],
    }),
    ("BATHROOM", "Bathroom", "MOD_FLUIDSIM", {
        "OLD": [],
        "NEW": [Item("new_toilet", "Toilet", "new/toilet.blend", name="toilet-new"),
                Item("new_sink", "Wash Basin + Tap", "new/sink.blend", mount=KEEP,
                     note="Cursor = basin rim on the wall", name="sink-new-basin"),
                Item("new_shower", "Shower Head", "new/douche.blend", mount=KEEP,
                     note="Cursor = wall fixing point", name="shower-new-head")],
    }),
    ("HEATING", "Heating", "LIGHT_SUN", {
        "OLD": [],
        "NEW": [Item("new_radiator", "Radiator", "new/radiator.blend", mount=KEEP,
                     note="Cursor = the model's wall fixing point", name="radiator-new")],
    }),
    ("LIGHTING", "Lighting", "LIGHT_POINT", {
        "OLD": [Item("old_pendant_lamp", "Pendant Lamp (80s)", "old/pendant_lamp_80s.blend", mount=KEEP,
                     note="Cursor = ceiling (the lamp hangs below it)", name="lamp-old-pendant-80s"),
                Item("old_pendant_lamp_short", "Pendant Lamp (80s), Short Cord", "old/pendant_lamp_80s_short.blend",
                     mount=KEEP, note="Cursor = ceiling (hangs 56 cm below it)", name="lamp-old-pendant-80s-short")],
        "NEW": [],
    }),
    ("WORKSHOP", "Workshop", "TOOL_SETTINGS", {
        "ANY": [Item("workbench", "Workbench", "new/workbench.blend", name="workbench"),
                Item("desk_workshop", "Workshop Desk", "new/desk-workshop.blend", name="desk-workshop")],
    }),
    ("STORAGE", "Storage", "PACKAGE", {
        "OLD": [Item("old_wardrobe", "Wardrobe", "old/wardrobe_old.blend", ["WardrobeOld"],
                     name="wardrobe-old", variant_label="Finish",
                     variants=[("WOOD", "Worn Wood", ["WardrobeOld"]), ("PAINTED", "Painted", ["WardrobeOldPainted"])]),
                Item("old_dresser", "Chest of Drawers", "old/dresser_old.blend", ["DresserOld"], name="dresser-old",
                     variant_label="Finish",
                     variants=[("WOOD", "Worn Wood", ["DresserOld"]), ("PAINTED", "Painted", ["DresserOldPainted"])]),
                Item("old_nightstand", "Nightstand", "old/nightstand_old.blend", name="nightstand-old"),
                Item("old_bookshelf", "Bookshelf (with books)", "old/bookshelf_old.blend", name="bookshelf-old"),
                Item("old_trunk", "Trunk", "old/trunk_old.blend", name="trunk-old"),
                Item("old_suitcase", "Suitcase", "old/suitcases_old.blend", ["SuitcaseOldBrown"],
                     name="suitcase-old", variant_label="Colour",
                     variants=[("BROWN", "Brown", ["SuitcaseOldBrown"]), ("RED", "Red", ["SuitcaseOldRed"])]),
                Item("old_box", "Cardboard Box", "old/boxes_old.blend", ["BoxOldClosed"],
                     name="box-cardboard", variant_label="Box",
                     variants=[("CLOSED", "Closed", ["BoxOldClosed"]), ("SMALL", "Small", ["BoxOldSmall"]),
                               ("OPEN", "Open Flaps", ["BoxOldOpen"])])],
        "NEW": [],
    }),
    ("DECOR", "Rugs & Pictures", "IMAGE_DATA", {
        "OLD": [Item("old_rug", "Rag Rug", "old/rugs_old.blend", ["RugOldOval"],
                     name="rug-old-rag", variant_label="Shape",
                     variants=[("OVAL", "Oval 140x85", ["RugOldOval"]), ("RECT", "Runner 130x60", ["RugOldRect"])]),
                Item("old_rug_rolled", "Rolled-up Rug", "old/rugs_old.blend", ["RugOldRolled"], name="rug-old-rolled"),
                Item("old_picture", "Framed Picture", "old/picture_old.blend", mount=KEEP,
                     note="Cursor = wall, at the picture's centre", name="picture-old")],
        "NEW": [],
    }),
]
