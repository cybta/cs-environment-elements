"""A timber cottage's front door redone (user, 2026-12-08: "I don't like the main door material from the outside").

The generator gave the timber cottages a plain 5 cm slab in the walls' log texture (C_cottage_logs_v). This rebuilds
<root>_GF_Doors in place, same object, same box (the game's door rule finds the door by that name and its centre):
six vertical boards with V-grooves in the painted cottages' peeling-paint planks (C_cottage_planks_paint_v, colour +
peel in the "Paint" colour layer, so the game's peel shader paints it), black iron strap hinges, a latch handle and a
keyhole plate outside, three ledges and two braces inside. The cottage's LOD1-3 door faces get the same material and
paint. Rerunnable: the door's original box is kept on the object ("door_box").

    exec in Blender:  import front_door; front_door.rebuild("cottage-timber-4", colour=(0.15, 0.29, 0.21), peel=0.2)
"""
import math
import os
import sys

_OLD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "furniture", "old"))
if _OLD not in sys.path:                     # the room-piece builders live with the add-on's old furniture tools
    sys.path.insert(0, _OLD)

import bpy
from mathutils import Vector

import room_kit as kit  # noqa: E402

PLANKS = "C_cottage_planks_paint_v"
LOGS_V = "C_cottage_logs_v"
BOARDS = 6
TEX_BOARD = 1.44 / 9          # one board of cottage_planks_*.jpg (9 boards per 1.44 m tile)


def _planks():
    m = bpy.data.materials.get(PLANKS)
    if m is None:
        from cs_environment_elements.core import neighborhood_materials as nm
        m = nm.ensure(PLANKS)
    return m


def _box(ob):
    if "door_box" not in ob:
        vs = [v.co for v in ob.data.vertices]
        ob["door_box"] = [min(v[i] for v in vs) for i in range(3)] + [max(v[i] for v in vs) for i in range(3)]
    b = ob["door_box"]
    return b[0], b[1], b[2], b[3], b[4], b[5]


def build_mesh(name, box, seed=1):
    x0, y0, z0, x1, y1, z1 = box            # y0 = outside face (the door is in a -Y wall), y1 = inside face
    out = -1.0 if y0 < y1 else 1.0          # outward along y
    yo, yi = (y0, y1) if out < 0 else (y1, y0)
    w = (x1 - x0) / BOARDS
    planks, iron = _planks(), kit.material("DarkSteel")
    black = kit.flat("KeyholeBlack", (0.01, 0.01, 0.01), 0.5)
    p = kit.Piece(seed)
    face_t = 0.026                          # the boards; a back slab closes the grooves
    for i in range(BOARDS):
        a, b = x0 + i * w + 0.0012, x0 + (i + 1) * w - 0.0012
        p.box((a, min(yo, yo - out * face_t), z0 + 0.003), (b, max(yo, yo - out * face_t), z1 - 0.003),
              planks, kit.Z, bevel=0.0045)
    p.box((x0 + 0.002, min(yo - out * (face_t - 0.004), yi), z0 + 0.002),
          (x1 - 0.002, max(yo - out * (face_t - 0.004), yi), z1 - 0.002), planks, kit.Z)
    # inside: ledges and braces (the hinge side is x1: the braces rise from it)
    led_t = 0.024
    ys = sorted((yi, yi - out * led_t))
    ledges = [(z0 + 0.12, z0 + 0.26), ((z0 + z1) / 2 - 0.07, (z0 + z1) / 2 + 0.07), (z1 - 0.28, z1 - 0.14)]
    for za, zb in ledges:
        p.box((x0 + 0.04, ys[0], za), (x1 - 0.04, ys[1], zb), planks, kit.X, bevel=0.004)
    for (za, zb), (zc, zd) in zip(ledges, ledges[1:]):
        a = Vector((x1 - 0.10, zb))
        b = Vector((x0 + 0.10, zc))
        d = (b - a).normalized()
        n = Vector((-d.y, d.x)) * 0.055
        quad = [a - n, a + n, b + n, b - n]
        yb = sorted((yi, yi - out * (led_t - 0.005)))      # 5 mm under the ledges' face: no shared plane
        corners = [(q.x, yb[0], q.y) for q in quad] + [(q.x, yb[1], q.y) for q in quad]
        p.quad_box(corners, planks, kit.X)
    # outside: strap hinges (strap, round end, nails, knuckle), latch handle, keyhole plate
    face = yo - out * 0.0                    # outer face of the boards
    yy = sorted((face, face + out * 0.004))
    for zc in (z0 + 0.34, z1 - 0.34):
        p.box((x1 - 0.56, yy[0], zc - 0.022), (x1 + 0.004, yy[1], zc + 0.022), iron, kit.X, bevel=0.0015)
        p.cyl((x1 - 0.56, face, zc), (x1 - 0.56, face + out * 0.004, zc), 0.034, iron, segs=14, smooth=False)
        for xn in (x1 - 0.06, x1 - 0.24, x1 - 0.42, x1 - 0.56):
            p.cyl((xn, face + out * 0.004, zc), (xn, face + out * 0.009, zc), 0.007, iron, segs=6, smooth=False)
        p.cyl((x1 + 0.006, face + out * 0.008, zc - 0.05), (x1 + 0.006, face + out * 0.008, zc + 0.05), 0.012,
              iron, segs=8)
    hx, hz = x0 + 0.10, z0 + 1.02
    p.box((hx - 0.026, yy[0], hz - 0.11), (hx + 0.026, yy[1], hz + 0.11), iron, kit.Z, bevel=0.002)
    for zz in (hz - 0.075, hz + 0.075):
        p.cyl((hx, face + out * 0.004, zz), (hx, face + out * 0.05, zz), 0.008, iron, segs=8)
    p.cyl((hx, face + out * 0.05, hz - 0.085), (hx, face + out * 0.05, hz + 0.085), 0.0095, iron, segs=10)
    p.box((hx - 0.007, min(face + out * 0.004, face + out * 0.03), hz + 0.11),
          (hx + 0.007, max(face + out * 0.004, face + out * 0.03), hz + 0.125), iron, kit.Y)   # thumb lever
    kz = hz - 0.2
    p.box((hx - 0.02, yy[0], kz - 0.04), (hx + 0.02, yy[1], kz + 0.04), iron, kit.Z, bevel=0.002)
    kk = sorted((face + out * 0.004, face + out * 0.0045))
    p.box((hx - 0.004, kk[0], kz - 0.016), (hx + 0.004, kk[1], kz + 0.006), black, kit.Z)
    p.cyl((hx, kk[1], kz + 0.008), (hx, kk[0], kz + 0.008), 0.0065, black, segs=8, smooth=False)
    # inside: the latch bar and its catch, a pull knob
    inner = yi - out * led_t
    p.cyl((x0 + 0.03, yi - out * 0.03, hz + 0.11), (x0 + 0.30, yi - out * 0.03, hz + 0.11), 0.007, iron, segs=6)
    p.cyl((x0 + 0.16, yi, hz), (x0 + 0.16, yi - out * 0.055, hz), 0.012, iron, segs=10)
    p.sphere((x0 + 0.16, yi - out * 0.06, hz), 0.022, iron, segs=10, rings=6)

    k0 = TEX_BOARD / w                       # the planks picture's boards land on the grooves

    def planks_uv(co, n, grain):
        a = max(range(3), key=lambda i: abs(n[i]))
        if a == kit.Y and grain == kit.Z:
            return ((co.x - x0) * k0, co.z)
        if a == kit.Y:                       # ledges, braces: boards lying across
            return (co.z, co.x)
        return (co.y, co.z) if a == kit.X else (co.x, co.y)

    me = p.mesh(name, uv_scale={iron: 1.0}, uv_mode={planks: planks_uv})
    return me


def rebuild(root_name, colour=(0.15, 0.29, 0.21), peel=0.2):
    import json
    from cs_environment_elements.core import paint
    root = bpy.data.objects[root_name]
    ob = bpy.data.objects[root_name + "_GF_Doors"]
    old = ob.data
    me = build_mesh(old.name + "_new", _box(ob))
    value = (*colour, peel)
    paint.fill(me, value)
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = root_name + "_GF_Doors"
    by = json.loads(root.get("paint_by_mat", "{}"))       # a LOD rebuild repaints from these
    by[PLANKS] = list(value)
    root["paint_by_mat"] = json.dumps(by)
    # the far versions: their door faces (the only C_cottage_logs_v faces) get the planks and the paint
    planks = _planks()
    n_lod = 0
    for lv in (1, 2, 3):
        lo = bpy.data.objects.get("%s_LOD%d" % (root_name, lv))
        if lo is None:
            continue
        lme = lo.data
        slots = [i for i, m in enumerate(lme.materials) if m and m.name in (LOGS_V, PLANKS)]
        if not slots:
            continue
        for i in slots:
            lme.materials[i] = planks
        attr = lme.color_attributes.get(paint.ATTR)
        if attr is not None:
            for poly in lme.polygons:
                if poly.material_index in slots:
                    for li in poly.loop_indices:
                        attr.data[li].color_srgb = value
        n_lod += 1
    print("DOOR %s: %d tris, %d LODs repainted, paint %s" % (ob.name, sum(len(p.vertices) - 2 for p in me.polygons),
                                                             n_lod, tuple(round(v, 3) for v in value)))
    return ob
