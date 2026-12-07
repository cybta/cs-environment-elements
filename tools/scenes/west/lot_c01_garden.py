"""Lot C1's garden (user, 2026-12-06: "work with garden with adding flowers trees old plantation area etc... and a small
modest fireplace more like a campaign style fireplace"). Called by lot_c01.py after the yard's old pieces; cottage
space as there (front, the road, to -Y).

  Flowers   old cottage flowers: roses, geraniums and pink hydrangeas along the veranda, lavender and coreopsis right
            of the steps, marigolds, tulips and petunias along the front fence
  Veg       the old kitchen garden on the left: six raised beds of the old fence planks (Props > Plantation, Wood:
            Old Planks) in three rows, a rusty drum of rain water and a watering can
  Fire      a stone-ring campfire (Props > Old > Garden & Yard > Campfire) in the back right corner, a log bench
            behind it and three stump seats round it
  Trees     a big oak in the back left corner, a maple shading the front right, two small fruit trees above the
            vegetable beds, two bushes in the front left corner ("Trees (placed in Godot)", as on the East Side)
"""
import cottage_lot_kit as ck

H_PINK, ROSE, LAV, YEL = "HYDRANGEA_PINK", "ROSE", "LAVENDER", "COREOPSIS"
GER, MARI, PET, TULR, TULY = "GERANIUM", "MARIGOLD", "PETUNIA", "TULIP_RED", "TULIP_YELLOW"

VEG_X = -10.1                                   # the kitchen garden's middle (x)
VEG_ROWS = (3.1, 1.4, -0.3)                     # its rows of beds (y), back to front
FIRE = (6.9, 8.0)


def flowers():
    z = "Flowers"
    # along the veranda, left of the steps (the veranda's front at y -4.34, the steps x 1.0..2.0)
    ck.flower_bed(z, "veranda", [(-2.85, -5.55), (0.75, -5.55), (0.75, -4.6), (-2.85, -4.6)],
                  [ROSE, GER, H_PINK, ROSE, GER], 41, n=1, spread=1.0)
    # right of the steps, by the veranda
    ck.flower_bed(z, "steps-right", [(2.25, -5.4), (4.05, -5.4), (4.05, -4.6), (2.25, -4.6)], [LAV, YEL, GER], 42, n=1)
    # inside the front fence, right of the gate and the bin, up to the painted tyres
    ck.flower_bed(z, "front-fence", [(-2.1, -10.15), (0.9, -10.07), (3.9, -9.98), (3.9, -9.35), (0.9, -9.4),
                                     (-2.1, -9.45)], [MARI, TULR, GER, PET, TULY, MARI], 43, n=2)


def vegetables():
    z = "Veg"
    for k, y in enumerate(VEG_ROWS):
        ck.beds(z, VEG_X, y, 0, size=(2.45, 0.5), bed_length=2.0, bed_width=1.0, bed_height=0.3, bed_rows=1,
                bed_cols=2, bed_gap_cols=0.9, bed_stones=False, crop="MIXED", bed_wood="OLD", seed=3 + k)
    # (no slab path between the columns: the user took it out, 2026-12-06)
    ck.put(z, "SACKS", "drum_rust", -7.3, 4.1, 0, size=0.3)                  # rain water for the beds
    ck.put(z, "GARDEN", "watering_can", -7.2, 3.3, 200, size=0.2)
    ck.put(z, "SACKS", "sack_standing", -12.75, -1.25, 15, size=0.3)
    ck.put(z, "RUBBLE", "gravel_pile_small", -11.6, -8.3, 20, size=0.8)        # (was by the beds' corner)


def fire():
    z = "Fire"
    x, y = FIRE
    ck.put(z, "GARDEN", "campfire", x, y, 0, size=0.6, variant="RING")       # spare logs to +X
    ck.put(z, "GARDEN", "log_bench", x - 0.2, y + 1.75, 0, size=0.6)           # behind it, facing the fire
    ck.put(z, "GARDEN", "stump_seat", x - 1.25, y - 0.7, 0, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x - 0.3, y - 1.55, 40, size=0.2)
    ck.put(z, "GARDEN", "stump_seat", x + 1.3, y - 1.0, 75, size=0.2)


def trees():
    ck.tree("OAK", -11.4, 10.0, 9.5, 8.0, 5)                    # back left corner, over the end of the washing line
    ck.tree("MAPLE", 8.3, -6.3, 8.0, 6.0, 3)                    # front right: shade for the table
    ck.tree("MAPLE", -12.0, 5.5, 4.2, 3.2, 12)                  # the fruit trees above the vegetable beds
    ck.tree("MAPLE", -9.0, 5.7, 4.5, 3.2, 13)
    ck.shrub(-12.5, -5.4, 2.0, 21)                              # shrubs, not flowering bushes (2026-12-06)
    ck.shrub(-10.6, -6.4, 1.8, 22)                             # (the dog house by the gate)


def build():
    for fn in (flowers, vegetables, fire, trees):
        print(fn.__name__)
        fn()
