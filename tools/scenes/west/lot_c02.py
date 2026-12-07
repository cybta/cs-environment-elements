"""Lot C2 of the West Side (old neighbourhood): cottage-painted-1 (user, 2026-12-06: "you can now proceed with C2 and
C3"). Replaces the generator's yard with one laid out by hand, all old pieces of the plugin, in
houses/cottage-painted-1.blend, collection "cottage-painted-1 Yard".

    blender -b --factory-startup "<West Side>/houses/cottage-painted-1.blend" --python west/lot_c02.py -- [out.blend]
(after: blender -b "<West Side>/West Side Road and env.blend" --python west/probe_lot.py -- 2)

The lot in the cottage's space (m; front to -Y): the road runs along the RIGHT fence (x 7.85), the only way in is the
driveway gate in it (hinge at y -5.53, the 4 m leaf swinging in over y -5.5..-9.6); the dirt drive comes in through it to
the front right. Front fence y -11.7..-12.3 (C3's back yard beyond), left x -14.4..-14.0, back y 6.47 (left) .. 5.64
(right): only 2.5 m behind the cottage. Cottage walls x +-3.1, y +-3.15, veranda to y -4.6, steps x -2.37..-1.27 down to
y -5.76. The road file's pine (ON Trees) stands in the front left corner at (-11.3, -10.0).

  Gate    mailbox "C2" (timber post) on the road by the gate, the dog house just inside it, a trash can past the leaf
  House   rain barrel at the back corner, hose; a flower bed by the right wall
  Sit     table between two plank benches left of the cottage, a stool at its end
  Back    outhouse (Weathered) in the back left corner, firewood shed on the back fence behind the cottage with the
          burn barrel, a drum, tools and sacks; pallets and tyres on the right fence
  Washing clothesline in the front yard, basket and tub
  Drive   painted tyres marking the drive's left edge, wheelbarrow and gravel in its far corner
  Garden  flowers by the veranda and the gate, six Old Planks raised beds in two rows back left, a cooking-tripod
          campfire under a maple, fruit trees by the beds, a maple at the front ("Trees (placed in Godot)")
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cottage_lot_kit as ck     # noqa: E402

BACK_TILT = -2.2                  # the back fence: y 6.47 at x -14 down to 5.64 at x 7.8
H_PINK, ROSE, LAV, YEL = "HYDRANGEA_PINK", "ROSE", "LAVENDER", "COREOPSIS"
GER, MARI, PET, TULR, TULY = "GERANIUM", "MARIGOLD", "PETUNIA", "TULIP_RED", "TULIP_YELLOW"
VEG_X, VEG_ROWS = -7.6, (3.95, 2.25)
FIRE = (-8.6, -5.4)


def gate():
    z = "Gate"
    ck.mailbox(z, "TIMBER", "C2", 8.6, -4.95, 90)                              # on the road, facing it
    ck.put(z, "GARDEN", "dog_house_old", 6.6, -3.9, 0, size=0.55)             # door to the gate and the drive
    ck.put(z, "BINS", "trash_can_galv", 7.3, -10.4, 10)                        # past the leaf's swing


def house():
    z = "House"
    ck.put(z, "SACKS", "drum_blue", 4.0, 3.7, 0, size=0.3)                     # rain barrel at the back corner
    ck.put(z, "GARDEN", "watering_can", 4.75, 3.15, 120, size=0.2)
    ck.put(z, "GARDEN", "garden_hose", 4.0, 1.2, 90, size=0.3)


def sitting():
    z = "Sit"
    x, y = -6.6, -0.8
    ck.put(z, "YARD", "yard_table_old", x, y, 0, size=0.5)
    ck.put(z, "YARD", "yard_bench_old", x, y + 0.95, 0, size=0.6)             # facing the table (-Y)
    ck.put(z, "YARD", "yard_bench_old", x, y - 0.95, 180, size=0.6)
    ck.put(z, "YARD", "yard_stool_old", x - 1.15, y - 0.1, 15, size=0.2)


def back():
    z = "Back"
    ck.put(z, "GARDEN", "outhouse", -12.7, 5.45, BACK_TILT, size=0.7)          # door down the yard
    ck.put(z, "YARD", "woodshed_old", 0.0, 5.05, BACK_TILT, size=1.2)          # 1.5 m clear behind the cottage
    ck.put(z, "SACKS", "burn_barrel", -2.4, 4.85, 0, size=0.3)
    ck.put(z, "SACKS", "drum_rust", 2.3, 5.0, 0, size=0.3)
    ck.put(z, "GARDEN", "garden_shovel", 2.05, 4.3, 30, size=0.1)
    ck.put(z, "GARDEN", "garden_fork", 2.45, 4.25, -20, size=0.1)
    ck.put(z, "SACKS", "sack_pile", 3.25, 5.05, BACK_TILT, size=0.5)
    # the right fence (the road beyond): pallets leant on it, tyres
    ck.put(z, "PALLETS", "pallets_leaning", 7.3, 0.9, -90, size=0.6)
    ck.put(z, "PALLETS", "tyre_stack", 6.95, 2.6, 0, size=0.35)
    ck.put(z, "PALLETS", "tyre", 6.55, 3.45, 0, size=0.35)


def washing():
    z = "Washing"
    ck.put(z, "YARD", "clothesline_laundry", -5.4, -8.9, 0, size=0.5)          # posts at x -7.7 and -3.1
    ck.put(z, "YARD", "laundry_basket", -8.3, -8.0, 25, size=0.3)
    ck.put(z, "YARD", "wash_tub", -2.45, -8.15, -10, size=0.4)


def drive():
    z = "Drive"
    ck.put(z, "PALLETS", "tyre_row_buried", -0.6, -8.6, 90, size=1.4, variant="COLOURS")   # the drive's left edge
    ck.put(z, "GARDEN", "wheelbarrow", 6.2, -11.35, 30, size=0.6)            # (the gravel pile: the garage's place)


def garage():
    """The old garage where the dirt drive ends, its doors to the gate (user, 2026-12-06: "we have some empty spaces
    we can fill it with these small garage"; first put by lot_garages.py)."""
    ck.put("Garage", "GARDEN", "garage_old", 2.0, -10.0, 90, size=1.6, variant="WEATHERED")


def flowers():
    z = "Flowers"
    ck.flower_bed(z, "veranda", [(-1.05, -5.45), (3.0, -5.45), (3.0, -4.7), (-1.05, -4.7)],
                  [ROSE, GER, H_PINK, GER, ROSE], 51, n=1, spread=1.0)
    ck.flower_bed(z, "house-left", [(-4.45, -3.9), (-3.7, -3.9), (-3.7, -1.4), (-4.45, -1.4)], [LAV, YEL, GER], 52, n=1)
    ck.flower_bed(z, "house-right", [(3.7, -3.6), (4.45, -3.6), (4.45, -0.4), (3.7, -0.4)], [H_PINK, ROSE, LAV], 53, n=1)
    ck.flower_bed(z, "gate", [(7.0, -2.9), (7.55, -2.9), (7.55, -0.3), (7.0, -0.3)], [MARI, PET, TULR, TULY], 54, n=1)


def vegetables():
    z = "Veg"
    for k, y in enumerate(VEG_ROWS):
        ck.beds(z, VEG_X, y, 0, size=(3.5, 0.45), bed_length=1.8, bed_width=0.9, bed_height=0.3, bed_rows=1,
                bed_cols=3, bed_gap_cols=0.8, bed_stones=False, crop="MIXED", bed_wood="OLD", seed=11 + k)
    ck.put(z, "SACKS", "drum_rust", -3.95, 4.85, 0, size=0.3)                  # rain water for the beds
    ck.put(z, "GARDEN", "watering_can", -3.8, 4.0, 200, size=0.2)
    ck.put(z, "SACKS", "sack_standing", -11.85, 2.9, 15, size=0.3)


def fire():
    z = "Fire"
    x, y = FIRE
    ck.put(z, "GARDEN", "campfire", x, y, 0, size=0.6, variant="TRIPOD")
    ck.put(z, "GARDEN", "log_bench", x - 0.2, y + 1.65, 0, size=0.6)            # behind it, facing the fire
    ck.put(z, "GARDEN", "stump_seat", x - 1.35, y - 0.7, 0, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x + 0.2, y - 1.55, 40, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x + 1.5, y - 0.5, 75, size=0.2)


def trees():
    ck.tree("MAPLE", -12.3, -4.8, 7.5, 6.0, 31)                 # over the fire's corner (the pine in front of it)
    ck.tree("MAPLE", -1.5, -10.6, 7.0, 5.5, 32)                 # the front: shade for the washing
    ck.tree("MAPLE", -12.7, 1.0, 4.2, 3.2, 33)                  # fruit trees by the vegetable beds
    ck.tree("MAPLE", -12.6, -1.8, 4.0, 3.0, 34)
    ck.shrub(6.6, 4.75, 1.6, 35)                                # the back right corner


def main():
    ck.setup(2)
    ck.kit.wipe()
    before = {c.name for c in bpy.data.collections}
    for fn in (gate, house, sitting, back, washing, drive, garage, flowers, vegetables, fire, trees):
        print(fn.__name__)
        fn()
    ck.kit.tidy(before)
    ck.save("yard_2026-12-06")


main()
