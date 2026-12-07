"""Lot C3 of the West Side (old neighbourhood): cottage-painted-2 (user, 2026-12-06: "you can now proceed with C2 and
C3"). Replaces the generator's yard with one laid out by hand, all old pieces of the plugin, in
houses/cottage-painted-2.blend, collection "cottage-painted-2 Yard".

    blender -b --factory-startup "<West Side>/houses/cottage-painted-2.blend" --python west/lot_c03.py -- [out.blend]
(after: blender -b "<West Side>/West Side Road and env.blend" --python west/probe_lot.py -- 3)

The lot in the cottage's space (m; front, the road, to -Y): front fence y -9.7 (right) .. -10.9 (left), 3.8 deg; its
double gate x -7.47..-3.48 (two 2 m leaves swinging in), the wheelie bins outside left of it, the dirt drive coming in
up to y -3 at x -8..-3. Left fence x -11.4..-11.9, right x 6.5..5.95, back y 12.4..12.56: a deep back yard. Cottage
walls x +-3.1, y +-3.15, veranda to y -4.55, steps x -1.79..-0.69 down to y -5.71. The road file's rock
"rock-jagged-2" sits left of the cottage at (-5.0, 0.86).

  Gate    mailbox "C3" (iron stake) right of the gate, a trash can inside, the dog house left of the drive
  Front   a table, plank bench and stools under a maple right of the steps; painted tyres along the front fence
  House   rain barrel at the back corner, hose, crates by the drive
  Sit     table between two plank benches behind the cottage, a stool at its end
  Back    outhouse (Weathered) in the back right corner, firewood shed on the back fence with the burn barrel, a drum,
          tools, sacks and the wheelbarrow; clothesline back left; pallets and tyres on the right fence
  Garden  flowers by the veranda and the right wall, a rock bed round the rock, four Old Planks raised beds left of
          the cottage, a stone-ring campfire behind it, an oak in the back left corner, fruit trees, a maple in front
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402

FRONT_TILT = 3.8
BACK_TILT = 0.5
RIGHT_TILT = -1.4                 # the right fence leans this far from +Y
ROCK = (-5.01, 0.86)
H_PINK, ROSE, LAV, YEL = "HYDRANGEA_PINK", "ROSE", "LAVENDER", "COREOPSIS"
GER, MARI, PET, TULR, TULY = "GERANIUM", "MARIGOLD", "PETUNIA", "TULIP_RED", "TULIP_YELLOW"
VEG = (-8.9, 0.7)
FIRE = (-3.3, 6.4)


def gate():
    z = "Gate"
    ck.mailbox(z, "STAKE", "C3", -2.4, -11.05, FRONT_TILT)
    ck.put(z, "BINS", "trash_can_galv", -2.6, -9.55, 10)                       # right of the left leaf's swing
    ck.put(z, "GARDEN", "dog_house_old", -9.3, -9.2, 90, size=0.55)           # door to the drive (+X)


def front():
    z = "Front"
    x, y = 2.8, -7.4
    ck.put(z, "YARD", "yard_table_old", x, y, 0, size=0.5)
    ck.put(z, "YARD", "yard_bench_old", x, y + 0.95, 0, size=0.6)             # facing the table and the road
    ck.put(z, "YARD", "yard_stool_old", x + 1.15, y - 0.5, 20, size=0.2)
    ck.put(z, "YARD", "yard_stool_old", x - 1.2, y - 0.6, -15, size=0.2)
    ck.put(z, "PALLETS", "tyre_row_buried", 2.6, -9.15, FRONT_TILT, size=1.4, variant="COLOURS")


def house():
    z = "House"
    ck.put(z, "SACKS", "drum_blue", 3.95, 3.6, 0, size=0.3)                    # rain barrel at the back corner
    ck.put(z, "GARDEN", "watering_can", 4.7, 3.15, 120, size=0.2)
    ck.put(z, "GARDEN", "garden_hose", 3.9, 0.8, 90, size=0.3)
    ck.put(z, "GARDEN", "wooden_crate", -10.3, -8.35, 8, size=0.3)            # by the dog house (the garage ends
    ck.put(z, "GARDEN", "wooden_crate", -10.25, -7.7, -6, size=0.3)           # the drive now)


def sitting():
    z = "Sit"
    x, y = 1.6, 6.4
    ck.put(z, "YARD", "yard_table_old", x, y, 0, size=0.5)
    ck.put(z, "YARD", "yard_bench_old", x, y + 0.95, 0, size=0.6)
    ck.put(z, "YARD", "yard_bench_old", x, y - 0.95, 180, size=0.6)
    ck.put(z, "YARD", "yard_stool_old", x + 1.25, y + 0.05, 10, size=0.2)


def back():
    z = "Back"
    ck.put(z, "GARDEN", "outhouse", 4.7, 11.65, BACK_TILT, size=0.7)
    ck.put(z, "YARD", "woodshed_old", 0.6, 11.8, BACK_TILT, size=1.2)
    ck.put(z, "SACKS", "burn_barrel", -1.7, 11.6, 0, size=0.3)
    ck.put(z, "SACKS", "drum_rust", 2.75, 11.85, 0, size=0.3)
    ck.put(z, "GARDEN", "garden_shovel", 2.55, 11.1, 30, size=0.1)
    ck.put(z, "GARDEN", "garden_fork", 2.95, 11.05, -20, size=0.1)
    ck.put(z, "GARDEN", "wheelbarrow", -0.6, 10.1, 25, size=0.6)
    ck.put(z, "SACKS", "sack_pile", -3.0, 11.8, BACK_TILT, size=0.5)
    # washing, back left
    ck.put(z, "YARD", "clothesline_laundry", -8.0, 9.6, BACK_TILT, size=0.5)   # posts at x -10.3 and -5.7
    ck.put(z, "YARD", "laundry_basket", -10.9, 8.6, 25, size=0.3)
    ck.put(z, "YARD", "wash_tub", -5.0, 8.7, -10, size=0.4)
    # the right fence: pallets leant on it, tyres
    ck.put(z, "PALLETS", "pallets_leaning", 5.75, 1.5, -90 + RIGHT_TILT, size=0.6)
    ck.put(z, "PALLETS", "tyre_stack", 5.4, 3.65, 0, size=0.35)
    ck.put(z, "PALLETS", "tyre", 5.4, 4.5, 0, size=0.35)


def garage():
    """The old garage where the dirt drive ends, its doors to the gate (user, 2026-12-06: "we have some empty spaces
    we can fill it with these small garage"; first put by lot_garages.py)."""
    ck.put("Garage", "GARDEN", "garage_old", -5.5, -3.0, 0, size=1.6, variant="GREEN")


def flowers():
    z = "Flowers"
    ck.flower_bed(z, "veranda", [(-0.45, -5.4), (3.0, -5.4), (3.0, -4.65), (-0.45, -4.65)],
                  [GER, ROSE, H_PINK, ROSE, GER], 61, n=1, spread=1.0)
    ck.flower_bed(z, "house-right", [(3.7, -3.5), (4.45, -3.5), (4.45, -0.4), (3.7, -0.4)], [LAV, YEL, TULR], 62, n=1)
    rx, ry = ROCK                                                               # a bed round the road file's rock
    ck.flower_bed(z, "rock", [(rx - 1.2, ry - 0.7), (rx + 0.9, ry - 0.8), (rx + 1.1, ry + 0.6), (rx - 0.1, ry + 0.95),
                              (rx - 1.3, ry + 0.6)], [MARI, LAV, PET, TULY, YEL], 63, avoid=[(rx, ry, 0.6)], n=3)


def vegetables():
    z = "Veg"
    x, y = VEG
    ck.beds(z, x, y, 0, size=(2.0, 1.35), bed_length=1.6, bed_width=0.9, bed_height=0.3, bed_rows=2, bed_cols=2,
            bed_gap_rows=0.9, bed_gap_cols=0.8, bed_stones=False, crop="MIXED", bed_wood="OLD", seed=21)
    ck.put(z, "SACKS", "drum_rust", -6.4, 2.6, 0, size=0.3)                    # rain water for the beds
    ck.put(z, "GARDEN", "watering_can", -7.55, -1.1, 200, size=0.2)
    ck.put(z, "SACKS", "sack_standing", -10.85, -1.3, 15, size=0.3)


def fire():
    z = "Fire"
    x, y = FIRE
    ck.put(z, "GARDEN", "campfire", x, y, 0, size=0.6, variant="RING")         # spare logs to +X
    ck.put(z, "GARDEN", "log_bench", x - 0.2, y + 1.75, 0, size=0.6)
    ck.put(z, "GARDEN", "stump_seat", x - 1.25, y - 0.7, 0, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x - 0.3, y - 1.55, 40, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x + 1.4, y - 1.0, 75, size=0.2)


def trees():
    ck.tree("OAK", -10.0, 11.3, 9.0, 7.5, 41)                   # back left corner, over the washing line's end
    ck.tree("MAPLE", 4.6, -7.9, 7.5, 6.0, 42)                   # front right: shade for the table
    ck.tree("MAPLE", -10.3, 3.9, 4.2, 3.2, 43)                  # fruit trees behind the vegetable beds
    ck.tree("MAPLE", -7.6, 4.1, 4.4, 3.2, 44)
    ck.shrub(-10.6, -6.6, 2.0, 45)                              # by the dog house


def main():
    ck.setup(3)
    ck.kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (gate, front, house, sitting, back, garage, flowers, vegetables, fire, trees):
        print(fn.__name__)
        fn()
    ck.kit.tidy(before)
    ck.save("yard_2026-12-06")


main()
