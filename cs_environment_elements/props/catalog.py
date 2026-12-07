"""Outdoor props, by kind and style. Old = the user's old playground set (assets/playground).
Copies are named <name>-1, <name>-2... (thing-style-variant).
"""

from ..core.library import KEEP, Item

_PG = "playground/playground_"
_POLE = "poles/electric_pole_old.blend"          # tools/props/build_electric_pole.py
_RUBBLE = "rubble/gravel_rubble.blend"
_BIN = "bins/wheelie_bin.blend"
_GARDEN = "garden/garden_set.blend"
_YARD = "garden/yard_furniture.blend"
_LAUNDRY = "garden/clothesline.blend"
_WOODSHED = "garden/woodshed.blend"
_LAMPS = "lamps/street_lamps.blend"              # tools/props/build_street_lamps.py (the bridge's lamp)
_PERGOLAS = "garden/pergolas.blend"              # tools/props/build_pergolas.py
_KIDS = "garden/kids_house.blend"                 # tools/props/build_kids_house.py
_ARCHES = "garden/garden_arches.blend"            # tools/props/build_garden_arches.py
_DOG = "garden/dog_house.blend"                    # tools/props/build_dog_house.py
_OUTHOUSE = "garden/outhouse.blend"                # tools/props/build_outhouse.py
_DOG_OLD = "garden/dog_house_old.blend"            # tools/props/build_dog_house_old.py
_CAMPFIRE = "garden/campfire.blend"                 # tools/props/build_campfire.py
_GARAGE_OLD = "garden/garage_old.blend"             # tools/props/build_garage_old.py
_LIGHT = "garden/garden_light.blend"              # tools/props/build_garden_light.py
_MODERN = "garden/modern_furniture.blend"        # tools/props/build_modern_furniture.py
_STREET = "street/old_street_props.blend"        # tools/props/build_old_props.py (sacks, drums, trash cans)
_PALLETS = "street/old_yard_props.blend"         # tools/props/build_pallets_tyres.py (pallets, tyres)
# Light versions (user, 2026-11-30; tools/props/build_light_props.py): the normal pieces; the originals stay as the
# "(High Detail)" pieces, last in their lists so the pieces before keep their places in saved files
_HOSE_LIGHT = "garden/hose_light.blend"
_WOODSHED_LIGHT = "garden/woodshed_light.blend"
_BIN_LIGHT = "bins/wheelie_bin_light.blend"


_LAMP = Item("pole_old_lamp_kit", "Street Lamp", _POLE, ["ElectricPoleOldLampKit"], mount=KEEP,
             name="lamp-old-street")       # 2 hook insulators + lamp, fits every old pole


def _roofs(shape):
    """The roofed pergolas come in every roof of the houses (build_pergolas.py: <shape>_<Key>)."""
    from ..core import neighborhood_materials as nm
    return [(k, label, [f"{shape}_{k.title()}"]) for k, label, _m in nm.ROOFS + nm.SHINGLES + nm.METAL_ROOFS]


def _table_panel(layout, context):
    from . import table
    table.draw(layout, context)


def _planter_panel(layout, context):
    from . import planter
    planter.draw(layout, context)


def _bed_panel(layout, context):
    from ..nature import flower_bed
    flower_bed.draw(layout, context)


def _mailbox_panel(layout, context):
    from . import mailbox
    mailbox.draw(layout, context)


def _plantation(fn):
    """The panel of one of props/plantation.py's generators."""
    def draw(layout, context):
        from . import plantation
        getattr(plantation, fn)(layout, context)
    return draw


_HOSE_HIGH = Item("garden_hose_high", "Hose (High Detail)", _GARDEN, ["GardenHose"], name="hose-old-high", spare=True,
                  note="5,176 triangles (the normal one: 1,480)")


def _play(key, label, obj, note):
    """A piece of the modern playground (tools/props/build_playground_new.py)."""
    return Item("new_" + key, label, _PG + "new.blend", [obj], mount=KEEP, name="playground-new-" + key, lods=True, note=note)


def _pole(key, label, obj):
    return Item(key, label, _POLE, [obj], mount=KEEP, name="pole-old-electric-" + key.split("_", 2)[2],
                extra=_LAMP)

KINDS = [
    ("PLAYGROUND", "Playground", "OUTLINER_OB_FORCE_FIELD", {
        "OLD": [Item("old_swing", "Swing Set", _PG + "swing_set.blend", name="playground-old-swing"),
                Item("old_slide", "Slide", _PG + "slide.blend", name="playground-old-slide"),
                Item("old_seesaw", "Seesaw", _PG + "seesaw.blend", name="playground-old-seesaw"),
                Item("old_merry", "Merry-Go-Round", _PG + "merry_go_round.blend",
                     name="playground-old-merry-go-round"),
                Item("old_bench", "Bench", _PG + "bench_bin.blend", ["PlaygroundBench"],
                     name="bench-old-playground"),
                Item("old_bin", "Bin", _PG + "bench_bin.blend", ["PlaygroundBin"], name="bin-old-playground"),
                Item("old_sandbox", "Sandbox", _PG + "sandbox.blend", name="playground-old-sandbox",
                     note="2.4 m of sand edged with 20 cm logs")],     # tools/props/build_sandbox.py
        "NEW": [_play("tower", "Play Tower", "PlayTowerNew", "5.7 x 3 m, 4 m high: spiral slide, double slide, climber, steps"),
                _play("swing", "Swing Set", "SwingSetNew", "Two seats; each swings about its local X"),
                _play("merry_go_round", "Merry-Go-Round", "MerryGoRoundNew", "Its rotor turns about Z"),
                _play("spring_rider", "Spring Rider", "SpringRiderNew", "Facing -Y; the rider rocks about its spring's foot"),
                _play("slide", "Slide", "SlideNew", "Down to -Y, its floor 1.45 m high"),
                _play("seesaw", "Seesaw", "SeesawNew", "Along X; its beam tilts about local Y"),
                _play("monkey_bars", "Monkey Bars", "MonkeyBarsNew", "3 m along X, bars 2.05 m high"),
                _play("climbing_dome", "Climbing Dome", "ClimbingDomeNew", "3.25 m across, 1.6 m high"),
                _play("sandbox", "Sandbox", "SandboxNew", "2.7 m square, 2.4 m of sand in a rounded blue curb, no logs; origin at the middle")],
    }),
    ("POLES", "Electric Poles", "LIGHT", {
        "OLD": [_pole("pole_old_3arm", "3 Crossarms", "ElectricPoleOld3Arm"),
                _pole("pole_old_2arm_double", "2 Double Crossarms", "ElectricPoleOld2ArmDouble"),
                _pole("pole_old_2arm", "2 Crossarms", "ElectricPoleOld2Arm"),
                _pole("pole_old_1arm", "1 Crossarm", "ElectricPoleOld1Arm")],
        "NEW": [],
    }),
    ("LAMPS", "Street Lamps", "OUTLINER_OB_LIGHT", {
        "OLD": [],
        "NEW": [Item("street_lamp_bridge", "Bridge Lamp", _LAMPS, ["StreetLampBridge"], mount=KEEP,
                     name="lamp-new-street", note="The modern bridge's lamp: 8 m steel pole, arm 2 m out to -Y"),
                Item("street_lamp_bridge_double", "Bridge Lamp, Double Arm", _LAMPS, ["StreetLampBridgeDouble"],
                     mount=KEEP, name="lamp-new-street-double",
                     note="The bridge's lamp with arms to -Y and +Y (medians, plazas)")],
    }),
    ("PERGOLAS", "Pergolas", "MESH_CONE", {
        "OLD": [],
        "NEW": [Item("pergola_square", "Square", _PERGOLAS, ["PergolaSquare"], mount=KEEP, name="pergola-new-square",
                     note="3.6 x 3.6 m, black steel and oak slats, 2.5 m clear"),
                Item("pergola_pentagon", "Pentagon (5 Sides)", _PERGOLAS, ["PergolaPentagon_Red"], mount=KEEP,
                     name="pergola-new-pentagon", note="Sides 2.47 m, a side to -Y, 2.5 m clear, 30 deg roof",
                     variants=_roofs("PergolaPentagon"), variant_label="Roof"),
                Item("pergola_hexagon", "Hexagon (6 Sides)", _PERGOLAS, ["PergolaHexagon_Red"], mount=KEEP,
                     name="pergola-new-hexagon", note="Sides 2.1 m (4.2 m across), a side to -Y, 30 deg roof",
                     variants=_roofs("PergolaHexagon"), variant_label="Roof")],
    }),
    ("GARDEN", "Garden & Yard", "MOD_FLUIDSIM", {                 # tools/props/build_garden_set.py
        "ANY": [Item("garden_shovel", "Shovel", _GARDEN, ["GardenShovel"], name="shovel-old",
                     note="Standing upright on its point, 1.1 m"),
                Item("garden_fork", "Digging Fork", _GARDEN, ["GardenFork"], name="fork-old",
                     note="Standing upright on its tines, 1.1 m"),
                Item("garden_hose", "Hose", _HOSE_LIGHT, ["GardenHose"], name="hose-old"),
                Item("wheelbarrow", "Wheelbarrow", _GARDEN, ["Wheelbarrow"], name="wheelbarrow-old",
                     note="Wheel to the front (-Y)"),
                Item("watering_can", "Watering Can", _GARDEN, ["WateringCan"], name="watering-can-old",
                     note="Spout to the front (-Y)"),
                Item("wooden_crate", "Wooden Crate", _GARDEN, ["WoodenCrate"], name="crate-old"),
                Item("concrete_block", "Concrete Block", _GARDEN, ["ConcreteBlock"], name="block-concrete")],
        "NEW": [Item("kids_house", "Kids House", _KIDS, ["KidsHouse"], mount=KEEP, name="kids-house-new", lods=True,
                     note="2.2 x 2.35 m, porch to the front (-Y), both door leaves open about Z"),
                _HOSE_HIGH,
                Item("dog_house", "Dog House", _DOG, ["DogHouse"], mount=KEEP, name="dog-house-new", lods=True,
                     note="1.6 x 1.5 m stone base, 1.66 m high, arched door and porch to the front (-Y)"),
                Item("rose_arch", "Flower Arch with Gate", _ARCHES, ["RoseArch"], mount=KEEP, name="arch-new-rose",
                     note="1.6 m wide, 2.4 m high, passage along Y; its gate opens about Z"),
                Item("wisteria_arbor", "Bougainvillea Arbor", _ARCHES, ["WisteriaArbor"], mount=KEEP, name="arbor-new-wisteria",
                     note="2.9 x 1.9 m, 2.35 m high, room for a bench; open to the front (-Y)"),
                Item("rose_trellis", "Flower Trellis", _ARCHES, ["RoseTrellis"], mount=KEEP, name="trellis-new-rose",
                     note="1.5 m wide, 2 m high, front to -Y"),
                Item("planting_bed", "Planting Bed / Gravel", None, name="flowers-bed", panel=_bed_panel,
                     note="Built to size or inside a drawn curve: edging, soil with flowers, or gravel")],
        "OLD": [_HOSE_HIGH,
                Item("outhouse", "Outdoor Toilet", _OUTHOUSE, ["OuthouseRed"], mount=KEEP, name="outhouse-old",
                     note="1.06 x 1.1 m, 2.3 m high, door to the front (-Y); the door opens about local Z (minus)",
                     variants=[("RED", "Red Stain", ["OuthouseRed"]), ("WEATHERED", "Weathered", ["OuthouseOld"])],
                     variant_label="Wood"),
                Item("garage_old", "Old Garage", _GARAGE_OLD, ["GarageOld"], mount=KEEP, name="garage-old",
                     note="Plank garage, 3 x 4 m, ridge 2.9 m, double doors to the front (-Y), shut: one light "
                          "mesh, nothing inside (Old Garage (Opens) has doors that open and the junk)",
                     variants=[("WEATHERED", "Weathered", ["GarageOld"]), ("RED", "Red Stain", ["GarageRed"]),
                               ("GREEN", "Green & Cream", ["GarageGreen"])], variant_label="Wood"),
                Item("garage_old_open", "Old Garage (Opens)", _GARAGE_OLD, ["GarageOldOpen"], mount=KEEP,
                     name="garage-old-open",
                     note="The Old Garage with tools and junk inside; the left leaf opens about local Z (minus), "
                          "the right about Z (plus)",
                     variants=[("WEATHERED", "Weathered", ["GarageOldOpen"]), ("RED", "Red Stain", ["GarageRedOpen"]),
                               ("GREEN", "Green & Cream", ["GarageGreenOpen"])], variant_label="Wood"),
                Item("dog_house_old", "Dog House", _DOG_OLD, ["DogHouseOld"], name="dog-house-old",
                     note="Old fence planks, 0.88 x 1.0 m, 1.05 m high, door to the front (-Y)"),
                Item("campfire", "Campfire", _CAMPFIRE, ["Campfire"], name="campfire-old",
                     note="Stone ring 1 m across, ash, half-burnt logs; spare logs beside it to +X",
                     variants=[("RING", "Stone Ring", ["Campfire"]),
                               ("TRIPOD", "Cooking Tripod", ["CampfireTripod"])], variant_label="Style"),
                Item("stump_seat", "Stump Seat", _CAMPFIRE, ["StumpSeat"], name="stump-seat-old",
                     note="A sawn tree round, 0.36 m across, 0.42 m high"),
                Item("log_bench", "Log Bench", _CAMPFIRE, ["LogBench"], name="log-bench-old",
                     note="A half log on two rounds, 1.3 m along X, seat 0.44 m")],
    }),
    ("PLANTATION", "Plantation", "OUTLINER_OB_FORCE_FIELD", {     # props/plantation.py: built to size
        "ANY": [Item("greenhouse_gable", "Greenhouse", None, name="greenhouse-gable",
                     panel=_plantation("draw_greenhouse"),
                     note="Oak frame, polycarbonate, solar panels on the roof, door to -Y"),
                Item("greenhouse_leanto", "Lean-To Greenhouse", None, name="greenhouse-leanto",
                     panel=_plantation("draw_leanto"), note="Glass, against a wall at +Y, shelves of seed trays"),
                Item("raised_beds", "Raised Beds", None, name="bed-raised", panel=_plantation("draw_beds"),
                     note="One bed or a kitchen garden of them, planted")],
    }),
    ("YARD", "Yard Furniture", "OUTLINER_OB_GREASEPENCIL", {      # tools/props/build_yard_furniture.py
        "OLD": [Item("yard_table_old", "Slat Table on Blocks", _YARD, ["YardTableOld"], name="table-old-yard",
                     note="Pallet slats on a rusty square-tube frame, 1 x 0.6 m"),
                Item("yard_bench_old", "Plank Bench", _YARD, ["YardBenchOld"], name="bench-old-yard",
                     note="1.5 m, front to -Y"),
                Item("yard_stool_old", "Round Stool", _YARD, ["YardStoolOld"], name="stool-old-yard"),
                Item("clothesline_laundry", "Clothesline with Laundry", _LAUNDRY, ["ClotheslineLaundry"],
                     name="clothesline-old-laundry", note="Posts 4.6 m apart, ropes along X"),
                Item("clothesline_empty", "Clothesline (Empty)", _LAUNDRY, ["ClotheslineEmpty"],
                     name="clothesline-old"),
                Item("laundry_basket", "Laundry Basket", _LAUNDRY, ["LaundryBasket"], name="basket-laundry-old"),
                Item("wash_tub", "Wash Tub", _LAUNDRY, ["WashTub"], name="tub-wash-old"),   # build_clothesline.py
                Item("woodshed_old", "Firewood Shed", _WOODSHED_LIGHT, ["WoodshedOld"], name="woodshed-old",
                     note="3 x 1 m, open front to -Y, full of split logs"),
                Item("woodshed_old_high", "Firewood Shed (High Detail)", _WOODSHED, ["WoodshedOld"],
                     name="woodshed-old-high", spare=True, note="7,496 triangles (the normal one: 3,738)")],
        "NEW": [Item("bench_modern", "Garden Bench", _MODERN, ["BenchModern"], name="bench-new-garden",
                     note="1.8 m oak slats on black steel loop legs, seat 0.45 m"),
                Item("sofa_modern_3", "Garden Sofa, 3 Seats", _MODERN, ["SofaModern3"], name="sofa-new-garden-3seat",
                     note="1.96 x 0.82 m, slatted back in an oak border, grey cushions, front to -Y"),
                Item("chaise_longue_modern", "Chaise Longue", _MODERN, ["ChaiseLongueModern"],
                     name="chaise-longue-new", note="2.0 x 0.7 m, backrest raised 40 deg to +Y, cushions"),
                Item("outdoor_kitchen_modern", "Outdoor Kitchen", _MODERN, ["OutdoorKitchenModern"],
                     name="kitchen-new-outdoor", note="3.27 x 0.65 m: sink, gas grill, storage; front to -Y"),
                Item("garden_table", "Table (Coffee / Dining)", None, name="table-garden", panel=_table_panel,
                     note="Built to size: coffee 40 cm or dining 75 cm high"),     # props/table.py
                Item("armchair_modern", "Armchair", _MODERN, ["ArmchairModern"], name="armchair-new-garden",
                     note="Matches the sofa (and the fire pit lounge's): slatted back in an oak border, front to -Y"),
                Item("woodshed_new", "Firewood Shed", _WOODSHED_LIGHT, ["WoodshedNew"], name="woodshed-new",
                     note="3 x 1 m fresh pine, open front to -Y, full of split logs"),    # build_woodshed.py
                Item("garden_light", "Garden Light", _LIGHT, ["GardenLight"], mount=KEEP, name="lamp-new-garden",
                     lods=True, note="0.84 m bollard, its light to the front (-Y)"),
                Item("woodshed_new_high", "Firewood Shed (High Detail)", _WOODSHED, ["WoodshedNew"],
                     name="woodshed-new-high", spare=True, note="7,496 triangles (the normal one: 3,738)")],
    }),
    ("BINS", "Bins", "TRASH", {                                   # tools/props/build_wheelie_bin.py
        "ANY": [Item("wheelie_bin_green", "Wheelie Bin, Green", _BIN_LIGHT, ["WheelieBinGreen"], mount=KEEP,
                     name="bin-wheelie-green", note="240 L; the lid opens about its local X"),
                Item("wheelie_bin_black", "Wheelie Bin, Black", _BIN_LIGHT, ["WheelieBinBlack"], mount=KEEP,
                     name="bin-wheelie-black", note="240 L; the lid opens about its local X"),
                Item("wheelie_bin_green_high", "Wheelie Bin, Green (High Detail)", _BIN, ["WheelieBinGreen"], mount=KEEP,
                     name="bin-wheelie-green-high", spare=True, note="3,480 triangles (the normal one: 1,200)"),
                Item("wheelie_bin_black_high", "Wheelie Bin, Black (High Detail)", _BIN, ["WheelieBinBlack"], mount=KEEP,
                     name="bin-wheelie-black-high", spare=True, note="3,480 triangles (the normal one: 1,200)")],
        "OLD": [Item("trash_can_galv", "Trash Can, Galvanised", _STREET, ["TrashCanGalv"], mount=KEEP,
                     name="bin-old-trash-can", note="0.5 m across, 0.72 m with the lid (a child: lift it off)"),
                Item("trash_can_rusty", "Trash Can, Rusty", _STREET, ["TrashCanRusty"], mount=KEEP,
                     name="bin-old-trash-can-rusty", note="Galvanised gone to rust; the lid is a child"),
                Item("trash_can_open", "Trash Can, Rusty, Open", _STREET, ["TrashCanRustyOpen"], mount=KEEP,
                     name="bin-old-trash-can-open", note="A full black bag inside, the lid leaning on it to +X / -Y")],
    }),
    ("RUBBLE", "Gravel & Rubble", "OUTLINER_OB_POINTCLOUD", {      # tools/props/build_gravel_rubble.py
        "ANY": [Item("gravel_pile_large", "Gravel Pile, Large", _RUBBLE, ["GravelPileLarge"], mount=KEEP,
                     name="gravel-pile-large", note="About 2.9 x 1.9 m, 0.5 m high"),
                Item("gravel_pile_small", "Gravel Pile, Small", _RUBBLE, ["GravelPileSmall"], mount=KEEP,
                     name="gravel-pile-small", note="About 1.5 x 1 m, 0.25 m high"),
                Item("gravel_spill", "Gravel Spill", _RUBBLE, ["GravelSpill"], mount=KEEP,
                     name="gravel-spill", note="A low spread of gravel, about 2.2 x 1.5 m")],
    }),
    ("PLANTERS", "Planters & Pots", "OUTLINER_OB_HAIR", {           # props/planter.py: built to size
        "ANY": [Item("planter", "Planter", None, name="planter", panel=_planter_panel,
                     note="7 shapes, 17 materials, any size, planted or empty")],
    }),
    ("SACKS", "Sacks & Barrels", "MESH_CYLINDER", {                # tools/props/build_old_props.py
        "OLD": [Item("sack_standing", "Sack, Standing", _STREET, ["SackStanding"], mount=KEEP, name="sack-old-standing",
                     note="Tied burlap grain sack, 0.85 m high"),
                Item("sack_lying", "Sack, Lying", _STREET, ["SackLying"], mount=KEEP, name="sack-old-lying",
                     note="Along Y, the tied end to +Y"),
                Item("sack_pile", "Sack Pile", _STREET, ["SackPile"], mount=KEEP, name="sack-old-pile",
                     note="Two standing sacks, one lying in front of them (-Y)"),
                Item("sandbag", "Sandbag", _STREET, ["Sandbag"], mount=KEEP, name="sandbag-old",
                     note="0.58 x 0.36 m, along X"),
                Item("sandbag_stack", "Sandbag Stack", _STREET, ["SandbagStack"], mount=KEEP, name="sandbag-old-stack",
                     note="Six bags stacked 3-2-1, 1.7 m along X"),
                Item("drum_blue", "Oil Drum, Blue", _STREET, ["DrumBlue"], mount=KEEP, name="drum-old-blue",
                     note="200 L steel drum, 0.585 m across, 0.88 m high, paint peeling to rust"),
                Item("drum_red", "Oil Drum, Red", _STREET, ["DrumRed"], mount=KEEP, name="drum-old-red",
                     note="200 L steel drum, 0.585 m across, 0.88 m high, paint peeling to rust"),
                Item("drum_green", "Oil Drum, Green", _STREET, ["DrumGreen"], mount=KEEP, name="drum-old-green",
                     note="200 L steel drum, 0.585 m across, 0.88 m high, paint peeling to rust"),
                Item("drum_rust", "Oil Drum, Rusty", _STREET, ["DrumRust"], mount=KEEP, name="drum-old-rusty",
                     note="All rust, dented"),
                Item("burn_barrel", "Burn Barrel", _STREET, ["BurnBarrel"], mount=KEEP, name="drum-old-burn",
                     note="Open, burnt-out drum with ash and charred sticks in it")],
    }),
    ("PALLETS", "Pallets & Tyres", "MESH_GRID", {                  # tools/props/build_pallets_tyres.py
        "OLD": [Item("pallet", "Pallet", _PALLETS, ["Pallet"], mount=KEEP, name="pallet-old",
                     note="1.2 x 0.8 x 0.144 m, long side along X"),
                Item("pallet_broken", "Pallet, Broken", _PALLETS, ["PalletBroken"], mount=KEEP, name="pallet-old-broken",
                     note="A deck board gone, one snapped and sprung up"),
                Item("pallet_stack", "Pallet Stack", _PALLETS, ["PalletStack"], mount=KEEP, name="pallet-old-stack",
                     note="Seven pallets, a little askew, 1 m high"),
                Item("pallets_leaning", "Pallets, Leaning", _PALLETS, ["PalletsLeaning"], mount=KEEP,
                     name="pallet-old-leaning", note="Two on their long edge leaning back to +Y: set the back against a wall"),
                Item("tyre", "Tyre", _PALLETS, ["Tyre"], mount=KEEP, name="tyre-old", note="Car tyre lying flat, 0.64 m across"),
                Item("tyre_stack", "Tyre Stack", _PALLETS, ["TyreStack"], mount=KEEP, name="tyre-old-stack",
                     note="Four tyres, 0.76 m high"),
                Item("tyre_buried", "Buried Tyre", _PALLETS, ["TyreBuriedBlack"], mount=KEEP, name="tyre-old-buried",
                     note="Standing upright, the bottom third in a mound of the scene's dirt; axle along Y",
                     variants=[(c.upper(), c, [f"TyreBuried{c}"]) for c in ("Black", "White", "Red", "Yellow", "Blue", "Green")],
                     variant_label="Paint"),
                Item("tyre_row_buried", "Buried Tyre Row", _PALLETS, ["TyreRowBuriedBlack"], mount=KEEP,
                     name="tyre-old-buried-row", note="Five upright tyres in a soil strip, 3.2 m along X (a yard border)",
                     variants=[(c.upper(), c, [f"TyreRowBuried{c}"]) for c in ("Black", "White", "Colours")],
                     variant_label="Paint")],
    }),
    ("MAILBOX", "Mailboxes", "PACKAGE", {                           # props/mailbox.py: the lot number put on
        "OLD": [Item("mailbox_old", "Mailbox with Lot Number", None, name="mailbox-old", panel=_mailbox_panel,
                     note="3 styles after the user's photos; the number as stickers on both sides and the door")],
    }),
]
