"""Old dog house (user, 2026-12-06: "a simple dog house with old wooden planks"): Props > Old > Garden & Yard.
All the weathered fence planks (fence_geom's sheet, C_fence_old_wood), so it matches the old fences and sheds.

Two skids, a plank floor, horizontal side boards (one gone, low on the right), upright boards on the gable ends, a
square door with a plank surround, a gable roof of boards along the ridge with ragged ends, a ridge cap and
barge boards.

  DogHouseOld   one mesh; origin: the ground, middle; door to the front (-Y). 0.88 x 1.0 m, 1.08 m high.

    blender -b --factory-startup --python build_dog_house_old.py      (-- render: previews into render/ too)
Saves cs_environment_elements/props/assets/garden/dog_house_old.blend.
"""
import os, sys, math, random, importlib.util
import bpy, bmesh

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
PKG = os.path.normpath(os.path.join(HERE, "..", "..", "cs_environment_elements"))
OUT = os.path.join(PKG, "props", "assets", "garden", "dog_house_old.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
_spec = importlib.util.spec_from_file_location("fence_geom", os.path.join(PKG, "buildings", "fence_geom.py"))
fg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fg)
rng = random.Random(23)
WOOD_I = 0
exec(open(os.path.join(HERE, "plank_lib.py")).read())
exec(open(os.path.join(HERE, "outbuild_lib.py")).read())

HW, HD, T = 0.42, 0.5, 0.02             # half width / depth to the board faces, board thickness
FLOOR = 0.08
EAVE, RIDGE = 0.64, 1.0                 # roof underside at the side walls' faces / the ridge
S = (RIDGE - EAVE) / (HW + T)
ANG = math.atan(S)
DX, DZ = 0.17, 0.55                     # door: half width, top
OVER = 0.12                             # roof overhang at the eaves and gable ends


def roof_under(x):
    return EAVE + (HW + T - abs(x)) * S


def under(co):
    return roof_under(co.x) - 0.001


def base():
    for x in (-0.3, 0.3):
        plank((x - 0.035, -HD, 0.0), (x + 0.035, HD, 0.06), 1)
    y = -HD + T
    while y < HD - T - 0.02:
        bw = min(0.12, HD - T - y)
        plank((-HW + T, y, 0.06), (HW - T, y + bw - 0.004, FLOOR), 0)
        y += bw
    for sx in (-1, 1):                                                    # corner posts
        for sy in (-1, 1):
            xa, xb = sorted((sx * (HW - T), sx * (HW - T - 0.04)))
            ya, yb = sorted((sy * (HD - T), sy * (HD - T - 0.04)))
            clip(plank((xa, ya, 0.06), (xb, yb, RIDGE), 2, bevel=0.004), under)


def sides():
    for sx in (-1, 1):
        x0, x1 = sorted((sx * HW, sx * (HW - T)))
        z, n = 0.02, 0
        while z < EAVE:
            z1 = z + 0.125
            y0, y1 = -HD, HD
            y0 += rng.uniform(0, 0.015)
            y1 -= rng.uniform(0, 0.015)
            if sx == 1 and n == 1:                                       # a board gone, a stub left each side
                clip(plank((x0, y0, z), (x1, -0.05, z1 - 0.003), 1), under)
                clip(plank((x0, 0.22, z), (x1, y1, z1 - 0.003), 1), under)
            else:
                clip(plank((x0, y0, z), (x1, y1, z1 - 0.003), 1), under)
            z, n = z1, n + 1


def gables():
    edges = [-HW - T, -0.3, -DX, 0.0, DX, 0.3, HW + T]     # board edges: the door's, and one at the apex
    for face_y, front in ((-HD, True), (HD, False)):
        y0, y1 = (face_y - T, face_y) if front else (face_y, face_y + T)
        for a, b in zip(edges, edges[1:]):
            b -= 0.004
            z0 = 0.02 + rng.uniform(0, 0.02)
            if front and a >= -DX - 1e-6 and b <= DX:                   # over the door
                z0 = DZ
            clip(plank((a, y0, z0), (b, y1, RIDGE + 0.1), 2), under)
    y0, y1 = -HD - 2 * T, -HD - T                                          # door surround
    plank((-DX - 0.05, y0, FLOOR - 0.02), (-DX, y1, DZ), 2)
    plank((DX, y0, FLOOR - 0.02), (DX + 0.05, y1, DZ), 2)
    plank((-DX - 0.07, y0, DZ), (DX + 0.07, y1, DZ + 0.065), 0)
    plank((-DX, -HD - T, FLOOR - 0.01), (DX, -HD + T + 0.02, FLOOR + 0.012), 0)    # worn threshold


def roof():
    run = (HW + T) / math.cos(ANG) + OVER                                 # ridge to the eave's edge, on the slope
    for sx in (-1, 1):
        a = sx * ANG
        s = 0.0
        while s < run - 0.01:                                             # boards along the ridge, down the slope
            bw = min(0.13, run - s)
            y0 = -HD - OVER + rng.uniform(-0.02, 0.025)
            y1 = HD + OVER + rng.uniform(-0.025, 0.02)
            lo, hi = sorted((sx * s, sx * (s + bw - 0.004)))
            rot_y(plank((lo, y0, RIDGE), (hi, y1, RIDGE + 0.022), 1), (0, RIDGE), a)
            s += bw
        lo, hi = sorted((0, sx * 0.1))                                    # ridge cap
        rot_y(plank((lo, -HD - OVER, RIDGE + 0.022), (hi, HD + OVER, RIDGE + 0.042), 1), (0, RIDGE), a)
        for yb in (-HD - OVER + 0.02, HD + OVER - 0.04):                  # barge boards under the gable ends
            yb += 0.004 * (sx + 1) / 2 * (1 if yb > 0 else -1)            # the right one a hair outside: they cross
            lo, hi = sorted((0.0, sx * (run - 0.02)))
            rot_y(plank((lo, yb, RIDGE - 0.09), (hi, yb + 0.02, RIDGE), 0), (0, RIDGE), a)
    plank((-0.03, -HD - OVER, RIDGE - 0.05), (0.03, HD + OVER, RIDGE + 0.05), 1)   # ridge board: closes the apex


begin()
base()
sides()
gables()
roof()
dog = finish("DogHouseOld", material=[fg.MAT_WOOD])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", OUT)

if "render" in sys.argv:
    sys.path.insert(0, HERE)
    import pkg_props as pp
    pp.render([("dog_house_old.png", (-1.7, -2.6, 1.3), (0, 0, 0.45), 35),
               ("dog_house_old_back.png", (2.2, 2.2, 1.5), (0, 0, 0.45), 35)], size=(1200, 800))
print("OLD DOG HOUSE DONE")
