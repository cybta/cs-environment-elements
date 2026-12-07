"""Outdoor toilet (user, 2026-12-06: their photo of a garden privy): Props > Old > Garden & Yard.

A plank cabin on two skids: horizontal boards, darker corner and door trim, a lean-to roof falling to the back
(a board deck under a galvanised corrugated sheet, fascia and verge boards), a little window over the door, a
concrete step. Inside: the plank seat with its hole and a paper roll on a nail. The door is its own object.

  OuthouseRed   empty: OuthouseRedBody, OuthouseRedDoor   red-brown stain (the photo)
  OuthouseOld   empty: OuthouseOldBody, OuthouseOldDoor   the weathered fence planks, unpainted

The door's origin is on its hinge (left, seen from the front); it opens outward about local Z (minus).
Origin: the ground, middle of the cabin; front (door) to -Y. 1.06 x 1.1 m, 2.27 m at the front eave.
Slots: 0 wood, 1 trim, 2 GalvRoof, 3 CastIron, 4 PitDark, 5 PaperWhite, 6 StepConcrete.

    blender -b --factory-startup --python build_outhouse.py      (-- render: previews into render/ too)
Saves cs_environment_elements/props/assets/garden/outhouse.blend (+ textures/outhouse_stain.png, outhouse_trim.png).
"""
import os, sys, math, random, importlib.util
import bpy, bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
PKG = os.path.normpath(os.path.join(HERE, "..", "..", "cs_environment_elements"))
OUT = os.path.join(PKG, "props", "assets", "garden", "outhouse.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
_spec = importlib.util.spec_from_file_location("fence_geom", os.path.join(PKG, "buildings", "fence_geom.py"))
fg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fg)
rng = random.Random(7)
WOOD_I = 0
exec(open(os.path.join(HERE, "plank_lib.py")).read())
exec(open(os.path.join(HERE, "outbuild_lib.py")).read())
ROOF_I, IRON_I, PIT_I, PAPER_I, STEP_I = 2, 3, 4, 5, 6

HW, HD, T = 0.53, 0.55, 0.02          # half width / depth to the board faces, board thickness
H_F, H_B = 2.25, 2.0                  # roof deck underside at the front / back wall
FLOOR = 0.13
DX0, DX1, DZ0, DZ1 = -0.27, 0.31, 0.15, 1.86      # door opening
WX0, WX1 = -0.12, 0.18                             # window, one board row high
ROW, GAP = 0.125, 0.0          # boards butt: a gap shows daylight through the wall
K = (H_B - H_F) / (2 * HD)


def roof_z(y):
    return H_F + K * (y + HD)


def under_roof(co):
    return roof_z(co.y) - 0.001


def slot(fs, i):
    for f in fs:
        f.material_index = i
    return fs


def rows(top):
    z = 0.03
    while z < top:
        yield z, z + ROW
        z += ROW + GAP


def front_wall():
    y0, y1 = -HD, -HD + T
    win = None
    for n, (z0, z1) in enumerate(rows(H_F)):
        cuts = []
        if z0 < DZ1:
            cuts.append((DX0, DX1))
        if n == 16:                                     # the window row
            cuts.append((WX0, WX1))
            win = (z0, z1)
        x = -HW
        for c0, c1 in sorted(cuts) + [(HW, HW)]:
            if c0 - x > 0.01:
                clip(plank((x, y0, z0), (c0, y1, z1), 0, bevel=0), under_roof)
            x = c1
    return win


def side_and_back_walls():
    for sx in (-1, 1):
        x0, x1 = sorted((sx * HW, sx * (HW - T)))
        for z0, z1 in rows(H_F):
            if z0 < roof_z(HD):
                clip(plank((x0, -HD + T, z0), (x1, HD - T, z1), 1, bevel=0), under_roof)
            else:                                       # above the back's height: the board ends at the slope
                yb = min(HD - T, -HD + (z0 - H_F) / K - 0.002)
                if yb > -HD + T + 0.02:
                    clip(plank((x0, -HD + T, z0), (x1, yb, z1), 1, bevel=0), under_roof)
    for z0, z1 in rows(H_B):
        clip(plank((-HW, HD - T, z0), (HW, HD, z1), 0, bevel=0), under_roof)


def frame():
    for y in (-0.42, 0.42):                                             # skids
        plank((-HW, y - 0.04, 0.0), (HW, y + 0.04, 0.09), 0)
    x = -HW + T
    while x < HW - T - 0.02:                                            # floor boards
        bw = min(0.12, HW - T - x)
        plank((x, -HD + T, 0.09), (x + bw - 0.004, HD - T, FLOOR), 1, bevel=0)
        x += bw
    for sx in (-1, 1):                                                  # corner posts
        for sy in (-1, 1):
            xa, xb = sorted((sx * (HW - T), sx * (HW - T - 0.05)))
            ya, yb = sorted((sy * (HD - T), sy * (HD - T - 0.05)))
            clip(plank((xa, ya, 0.09), (xb, yb, H_F), 2, bevel=0.005), under_roof)
    for xa, xb in ((DX0 - 0.05, DX0), (DX1, DX1 + 0.05)):              # door studs and header
        plank((xa, -HD + T, FLOOR), (xb, -HD + T + 0.05, DZ1 + 0.07), 2)
    plank((DX0 - 0.05, -HD + T, DZ1), (DX1 + 0.05, -HD + T + 0.05, DZ1 + 0.07), 0)


def trims(win):
    y0, y1 = -HD - T, -HD
    for sx in (-1, 1):                                                  # corner boards, front and back faces
        xa, xb = sorted((sx * (HW + T), sx * (HW - 0.07)))
        clip(trim((xa, y0, 0.02), (xb, y1, H_F + 0.02)), under_roof)
        clip(trim((xa, HD, 0.02), (xb, HD + T, H_B + 0.02)), lambda co: roof_z(co.y) - 0.001)
        xa, xb = sorted((sx * HW, sx * (HW + T)))
        clip(trim((xa, -HD, 0.02), (xb, -HD + 0.07, H_F)), under_roof)
        clip(trim((xa, HD - 0.07, 0.02), (xb, HD, H_B)), under_roof)
    trim((DX0 - 0.06, y0, 0.09), (DX0, y1, DZ1))                       # door trim: sides, lintel, sill
    trim((DX1, y0, 0.09), (DX1 + 0.06, y1, DZ1))
    trim((DX0 - 0.06, y0, DZ1), (DX1 + 0.06, y1, DZ1 + 0.115), 0)
    trim((DX0, y0 - 0.005, 0.09), (DX1, y1, DZ0 - 0.004), 0)
    z0, z1 = win                                                        # window frame
    trim((WX0 - 0.035, y0, z0 - 0.035), (WX1 + 0.035, y1, z0), 0)
    clip(trim((WX0 - 0.035, y0, z1), (WX1 + 0.035, y1, z1 + 0.035), 0), under_roof)
    for xa, xb in ((WX0 - 0.035, WX0), (WX1, WX1 + 0.035)):
        clip(trim((xa, y0, z0), (xb, y1, z1)), under_roof)
    # the window's reveal: four thin boards lining the opening, so it reads as a hole in a wall
    plank((WX0, -HD, z0 - 0.002), (WX1, -HD + 0.05, z0), 0)
    plank((WX0, -HD, z1), (WX1, -HD + 0.05, z1 + 0.002), 0)


def roof():
    yf, yb = -HD - 0.2, HD + 0.12
    xo = HW + 0.12
    x = -xo
    while x < xo - 0.01:                                                # deck boards along the slope
        bw = min(0.14, xo - x)
        shear(plank((x, yf, H_F), (x + bw - 0.003, yb, H_F + 0.02), 1, bevel=0), -HD, K)
        x += bw
    top = lambda y: H_F + 0.02 + K * (y + HD)
    trim((-xo - T, yf - T, top(yf) - 0.13), (xo + T, yf, top(yf)), 0)     # front fascia
    trim((-xo - T, yb, top(yb) - 0.11), (xo + T, yb + T, top(yb)), 0)      # back fascia
    for sx in (-1, 1):                                                       # verge boards, along the slope
        xa, xb = sorted((sx * xo, sx * (xo + T)))
        shear(trim((xa, yf, H_F + 0.02 - 0.13), (xb, yb, H_F + 0.02), 1), -HD, K)
    for sx in (-1, 1):                                                       # rafters out to the fascia
        for xr in (sx * (HW - 0.03), sx * 0.18):
            shear(plank((xr - 0.022, yf, H_F - 0.09), (xr + 0.022, -HD + 0.3, H_F), 1), -HD, K)
    corrugated(-xo - 0.04, xo + 0.04, yf - 0.05, yb + 0.06, top, ROOF_I)


def inside():
    yb = HD - T
    y_front = yb - 0.5
    x = -HW + T
    while x < HW - T - 0.02:                                            # the seat's front: upright boards
        bw = min(0.12, HW - T - x)
        plank((x, y_front, FLOOR), (x + bw - 0.003, y_front + T, 0.45), 2, bevel=0)
        x += bw
    hx, hy0, hy1 = 0.13, y_front + 0.13, yb - 0.1
    for lo, hi, g in (((-HW + T, y_front, 0.45), (HW - T, hy0, 0.475), 0),
                      ((-HW + T, hy1, 0.45), (HW - T, yb, 0.475), 0),
                      ((-HW + T, hy0, 0.45), (-hx, hy1, 0.475), 1),
                      ((hx, hy0, 0.45), (HW - T, hy1, 0.475), 1)):
        plank(lo, hi, g)
    slot(box((-hx, hy0, 0.3), (hx, hy1, 0.31)), PIT_I)
    for sx in (-1, 1):                                                  # the hole's dark sides
        slot(box((sx * hx - 0.004, hy0, 0.3), (sx * hx + 0.004, hy1, 0.45)), PIT_I)
    for yy in (hy0, hy1):
        slot(box((-hx, yy - 0.004, 0.3), (hx, yy + 0.004, 0.45)), PIT_I)
    # paper roll on a nail, right wall
    xw = HW - T
    slot(new_faces(tube, [Vector((xw, 0.05, 0.9)), Vector((xw - 0.13, 0.05, 0.9))], 0.004, sides=5), IRON_I)
    slot(new_faces(tube, [Vector((xw - 0.01, 0.05, 0.9 - 0.045)), Vector((xw - 0.11, 0.05, 0.9 - 0.045))],
                   0.055, sides=12), PAPER_I)


def step():
    fs = box((-0.24, -HD - 0.4, 0.0), (0.34, -HD - 0.06, 0.12), bevel=0.012, segs=1)
    uv_box(fs, 0.5)
    slot(fs, STEP_I)


def door():
    """Built where it hangs; part() moves its origin onto the hinge."""
    y0 = -HD - T                                                       # outer face, flush with the trim
    x0, x1, z0, z1 = DX0 + 0.004, DX1 - 0.004, DZ0, DZ1 - 0.005
    n = 5
    bw = (x1 - x0) / n
    for i in range(n):                                                  # upright boards
        plank((x0 + i * bw, y0, z0), (x0 + (i + 1) * bw - 0.003, y0 + 0.022, z1), 2)
    yi = y0 + 0.022
    for zb in (z0 + 0.12, z1 - 0.22):                                   # ledges and the brace behind
        plank((x0 + 0.03, yi, zb), (x1 - 0.03, yi + 0.022, zb + 0.1), 0)
    za, zb = z0 + 0.22, z1 - 0.22
    k = ((x1 - 0.1) - (x0 + 0.03)) / (zb - za)                         # hinge-side bottom to latch-side top
    shear_x(plank((x0 + 0.03, yi, za), (x0 + 0.12, yi + 0.022, zb), 2), za, k)
    for zh in (z0 + 0.16, z1 - 0.18):                                   # strap hinges and knuckles
        slot(box((x0 - 0.01, y0 - 0.004, zh), (x0 + 0.26, y0, zh + 0.032)), IRON_I)
        slot(new_faces(tube, [Vector((DX0, y0 - 0.006, zh - 0.02)), Vector((DX0, y0 - 0.006, zh + 0.052))],
                       0.008, sides=6), IRON_I)
    xh = x1 - 0.06                                                      # pull handle
    slot(box((xh - 0.012, y0 - 0.045, 0.98), (xh + 0.012, y0 - 0.035, 1.16), bevel=0.004, segs=1), IRON_I)
    for zh in (0.98, 1.14):
        slot(box((xh - 0.01, y0 - 0.04, zh), (xh + 0.01, y0, zh + 0.02)), IRON_I)
    slot(box((x1 - 0.03, y0 - 0.012, 1.3), (x1 + 0.07, y0 - 0.002, 1.33)), IRON_I)   # turn-button latch


def build(prefix, wood, trim_mat):
    global rng
    mats = [wood, trim_mat, "GalvRoof", "CastIron", "PitDark", "PaperWhite", "StepConcrete"]
    root = bpy.data.objects.new(prefix, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.4
    bpy.context.scene.collection.objects.link(root)
    rng = random.Random(7)
    begin()
    frame()
    win = front_wall()
    side_and_back_walls()
    trims(win)
    roof()
    inside()
    step()
    body = part(prefix + "Body", mats, root)
    rng = random.Random(8)
    begin()
    door()
    hinge = Vector((DX0, -HD - T, 0.0))
    offset_verts(list(bm.faces), hinge)
    part(prefix + "Door", mats, root, at=hinge)
    return root


stained_sheet("outhouse_stain.png", (0.3, 0.11, 0.055), (0.66, 0.33, 0.19), (0.18, 0.06, 0.03))
stained_sheet("outhouse_trim.png", (0.22, 0.06, 0.035), (0.5, 0.17, 0.1), (0.12, 0.03, 0.02))
red = build("OuthouseRed", "OuthouseStain", "OuthouseTrim")
old = build("OuthouseOld", fg.MAT_WOOD, fg.MAT_WOOD)
for ob in bpy.data.objects:
    if ob.type == "MESH":
        print(ob.name, "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", OUT)

if "render" in sys.argv:
    sys.path.insert(0, HERE)
    import pkg_props as pp
    old.location.x = 2.2
    bpy.data.objects["OuthouseOldDoor"].rotation_euler.z = math.radians(-100)
    pp.render([("outhouse.png", (-1.2, -4.6, 1.9), (1.1, 0, 1.1), 35),
               ("outhouse_back.png", (3.8, 3.6, 2.8), (1.1, 0, 1.0), 35),
               ("outhouse_inside.png", (2.6, -2.0, 1.5), (2.2, 0.2, 0.6), 28)], size=(1400, 900))
print("OUTHOUSE DONE")
