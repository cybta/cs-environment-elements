"""Lot C1 of the West Side (old neighbourhood): cottage-timber-1 (user, 2026-12-06: "start with furnishing one cottage
lot"). Replaces the yard the generator left (clothesline, basket, tub, wheelbarrow, gravel pile) with one laid out by hand,
all old pieces of the plugin, in houses/cottage-timber-1.blend, collection "cottage-timber-1 Yard".

    blender -b "<West Side>/houses/cottage-timber-1.blend" --python west/lot_c01.py -- [out.blend]
(after: blender -b "<West Side>/West Side Road and env.blend" --python west/probe_lot.py -- 1)

The lot in the cottage's space (m; front, the road, to -Y): fence front y -10.9..-10.1 (x -12.9..11.0), left x -12.9..-14.6,
back y 10.9..12.9, right x 11.0..8.6 (slanted 6 deg). Driveway gate x -7.9..-3.9 (its leaf swings in round the hinge at
x -3.86), the dirt drive up to y -3 at x -6.5..-3.3. Cottage walls x +-3.1, y +-2.85, veranda to y -4.34, its only door
at the front, steps x 1.0..2.0 down to y -5.5.

  Front   mailbox "C1" outside the fence right of the gate, a galvanised trash can inside, painted tyres along the front
  House   dog house inside the fence left of the driveway gate (clear of the leaf's swing), rain barrel at the back
          corner, hose, watering can, crates
  Sit     old slat table, plank bench and two stools right of the veranda; behind the house (user, 2026-12-06: "more
          benches") a table between two plank benches and one at its end
  Back    outhouse (Weathered: the West Side's) on the back fence (no slab path to it since 2026-12-06: the user had
          it taken out), firewood shed on the back fence with barrels, tools and a wheelbarrow,
          clothesline with laundry back left, pallets and tyres on the right fence
  Garden  (lot_c01_garden.py) flower beds, the old kitchen garden of raised beds, the campfire corner, trees
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402
import lot_c01_garden as garden  # noqa: E402

BACK_TILT = 5.1                   # the back fence's slope (deg)
RIGHT_TILT = -6.1                 # the right fence leans this far from +Y
FRONT_TILT = 1.9


def front():
    z = "Front"
    ck.mailbox(z, "PIPE", "C1", -3.0, -11.45, FRONT_TILT)
    ck.put(z, "BINS", "trash_can_galv", -2.75, -9.75, 10)
    ck.put(z, "PALLETS", "tyre_row_buried", 5.9, -9.35, FRONT_TILT, size=1.4, variant="COLOURS")


def house():
    z = "House"
    ck.put(z, "GARDEN", "dog_house_old", -8.85, -9.3, 90, size=0.55)        # by the gate, its door to the drive (+X)
    ck.put(z, "SACKS", "drum_blue", 3.5, 3.3, 0, size=0.3)                     # rain barrel at the back corner
    ck.put(z, "GARDEN", "watering_can", 3.45, 4.05, 120, size=0.2)
    ck.put(z, "GARDEN", "garden_hose", 3.75, 0.4, 90, size=0.3)
    ck.put(z, "GARDEN", "wooden_crate", -3.75, 3.55, 8, size=0.3)
    ck.put(z, "GARDEN", "wooden_crate", -3.65, 4.25, -6, size=0.3)


def sitting():
    z = "Sit"
    x, y = 6.4, -1.9
    ck.put(z, "YARD", "yard_table_old", x, y, 0, size=0.5)
    ck.put(z, "YARD", "yard_bench_old", x, y + 0.95, 0, size=0.6)         # facing the table (-Y)
    ck.put(z, "YARD", "yard_stool_old", x + 0.95, y - 0.55, 20, size=0.2)
    ck.put(z, "YARD", "yard_stool_old", x - 0.35, y - 0.6, -15, size=0.2)    # (the wingback armchair: 10k triangles)
    x, y = 0.4, 6.4                                                            # behind the house
    ck.put(z, "YARD", "yard_table_old", x, y, 0, size=0.5)
    ck.put(z, "YARD", "yard_bench_old", x, y + 0.95, 0, size=0.6)            # facing the table (-Y)
    ck.put(z, "YARD", "yard_bench_old", x, y - 0.95, 180, size=0.6)          # facing it from the house side
    ck.put(z, "YARD", "yard_bench_old", -0.95, 6.3, 90, size=0.6)            # at the table's end (where the user put it)


def paths():
    z = "Path"
    ck.path(z, [(1.52, -5.95), (5.1, -5.95)])                  # off the steps, to the right
    ck.path(z, [(4.7, -5.5), (4.7, 10.15)])                    # up the right side of the house to the outhouse's step


def back():
    z = "Back"
    ck.put(z, "GARDEN", "outhouse", 4.7, 11.2, BACK_TILT, size=0.7)          # at the path's end, its door down it
    ck.put(z, "YARD", "woodshed_old", -0.5, 11.25, BACK_TILT, size=1.2)
    ck.put(z, "SACKS", "burn_barrel", -2.75, 10.7, 0, size=0.3)
    ck.put(z, "SACKS", "drum_rust", 1.75, 11.05, 0, size=0.3)
    ck.put(z, "GARDEN", "garden_shovel", 1.55, 10.4, 30, size=0.1)
    ck.put(z, "GARDEN", "garden_fork", 1.9, 10.35, -20, size=0.1)
    ck.put(z, "GARDEN", "wheelbarrow", -1.6, 9.0, 25, size=0.6)
    ck.put(z, "SACKS", "sack_pile", -4.2, 10.9, BACK_TILT, size=0.5)
    # washing, back left
    ck.put(z, "YARD", "clothesline_laundry", -7.2, 8.4, BACK_TILT, size=0.5)
    ck.put(z, "YARD", "laundry_basket", -8.4, 7.3, 25, size=0.3)
    ck.put(z, "YARD", "wash_tub", -5.6, 7.25, -10, size=0.4)
    # the right fence: pallets leant on it, tyres
    ck.put(z, "PALLETS", "pallets_leaning", 9.15, 2.6, -90 + RIGHT_TILT, size=0.6)
    ck.put(z, "PALLETS", "tyre_stack", 8.65, 4.7, 0, size=0.35)
    ck.put(z, "PALLETS", "tyre", 8.4, 5.55, 0, size=0.35)


def garage():
    """The old garage where the dirt drive ends, its doors to the gate (user, 2026-12-06: "we have some empty spaces
    we can fill it with these small garage"; first put by lot_garages.py)."""
    ck.put("Garage", "GARDEN", "garage_old", -5.5, -1.5, 0, size=1.6, variant="WEATHERED")


def main():
    ck.setup(1)
    ck.kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (front, house, sitting, back, garage):  # paths(): taken out (user, 2026-12-06)
        print(fn.__name__)
        fn()
    garden.build()
    ck.kit.tidy(before)
    ck.save("yard_2026-12-06")


main()
