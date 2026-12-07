"""A new outside for the game's workshop on the West Side (user, 2026-12-07: "redesign the external of the workshop but
keep the same dimensions windows placement to make it more fit the spirit of the old village keep it with bricks
though not wood"). Works on houses/workshop.blend (import_workshop.py): the inside (plaster, floor, ceiling, lamps), the
door, the glass, the sign and every opening stay exactly as they are; the outside becomes an old brick workshop.

  walls     the white plaster outside -> old red brick (the file's own red_brick_03 photo, box-mapped at real size,
            reveals too); the old brick band -> a darker brick plinth course on the concrete base
  roof      the modern hip roof -> a gable roof over the door (the old cottages' kind), same pitch (25 deg), same
            ridge height and eaves overhang, the same clay tiles; half-round ridge tiles, tiled verges
  brick     a stepped brick cornice under the eaves, brick corner piers, soldier-course heads over the windows,
            concrete sills, a round brick vent in each gable, a brick chimney (a workshop stove)
  steel     the wooden window frames -> old painted steel; new gutters and downpipes on the two eaves
  gone      the hip roof's fascia ring, its all-round gutters, the village garden's path lights

    blender -b --factory-startup "<West Side>/houses/workshop.blend" --python west/workshop_exterior.py

Backs the file up once (houses/../backups/workshop_before_exterior_*.blend), saves over it. A rerun starts from that
backup, so it can be run again after changes here.
"""
import math
import os
import shutil

import bmesh
import bpy
from mathutils import Vector

# the building (measured off the imported model, workshop space: door to -Y)
X0, X1, Y0, Y1 = -4.0, 4.0, -5.28, 5.73        # outside wall faces
Z_FLOOR, Z_TOP = 0.35, 3.45                     # wall foot (above the plinth slab), wall top
PITCH = math.radians(25.0)
EAVE = 0.45                                      # overhang at the eaves (sides) as the hip roof had
VERGE = 0.30                                     # overhang at the gables
SLAB = 0.07                                      # roof thickness
RIDGE = Z_TOP + (X1 + EAVE) * math.tan(PITCH) - 0.05
WINDOWS = [("Y0", -2.86, -1.54), ("Y1", -0.66, 0.66), ("X0", -0.44, 0.88), ("X1", -0.43, 0.89)]   # side, a, b
WIN_Z = (1.30, 2.60)
BRICK_TILE = 0.8                                 # m per repeat of the brick photo
TILE_TILE = 2.0


def roof_z(x):
    """The roof's underside over x."""
    return RIDGE - abs(x) * math.tan(PITCH)


# ------------------------------------------------------------------ materials
def material(name, src=None, color=None, metal=0.0, rough=0.6, tint=None):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    if src is not None:
        m = bpy.data.materials[src].copy()
        m.name = name
        if tint is not None:                     # a darker / warmer copy of a photo material
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            link = bsdf.inputs["Base Color"].links[0]
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = tint + (1.0,)
            nt.links.new(link.from_socket, mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color + (1.0,)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = color + (1.0,)
    return m


# ------------------------------------------------------------------ uv
def box_uv(bm, faces, tile, rotate=False):
    """World-size box mapping: a wall's u along it, v up; a top (a roof slope) u along Y (the eaves: the tiles' rows),
    v across (the slope, foreshortened by cos 25 deg: near enough). rotate: u and v swapped (soldier courses)."""
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            if abs(n.z) > 0.7:
                u, v = co.y, co.x / math.cos(PITCH)
            elif abs(n.x) >= abs(n.y):
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            if rotate:
                u, v = v, u
            lp[uv].uv = (u / tile, v / tile)


# ------------------------------------------------------------------ geometry
class Build:
    """New exterior parts, one mesh per material slot."""
    def __init__(self, name, mats):
        self.bm = bmesh.new()
        self.name, self.mats = name, mats
        self.uv_jobs = []

    def box(self, lo, hi, slot, tile=BRICK_TILE, rotate=False):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r["verts"]
        for v in vs:
            v.co = Vector((lo[0] if v.co.x < 0 else hi[0], lo[1] if v.co.y < 0 else hi[1], lo[2] if v.co.z < 0 else hi[2]))
        faces = list({f for v in vs for f in v.link_faces})
        for f in faces:
            f.material_index = slot
        self.uv_jobs.append((faces, tile, rotate))
        return faces

    def poly(self, pts, depth_axis, d0, d1, slot, tile=BRICK_TILE):
        """A prism: an outline in the plane across depth_axis ('y': pts are (x, z)), from d0 to d1."""
        def P(p, d):
            return Vector((p[0], d, p[1])) if depth_axis == "y" else Vector((d, p[0], p[1]))
        a = [self.bm.verts.new(P(p, d0)) for p in pts]
        b = [self.bm.verts.new(P(p, d1)) for p in pts]
        faces = [self.bm.faces.new(a[::-1]), self.bm.faces.new(b)]
        n = len(pts)
        faces += [self.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for k in range(n)]
        for f in faces:
            f.material_index = slot
        self.uv_jobs.append((faces, tile, False))
        return faces

    def tube(self, pts, r, slot, sides=8, closed=False):
        rings = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            s = t.cross(Vector((0, 0, 1)))
            s = s.normalized() if s.length > 1e-6 else Vector((1, 0, 0))
            u = s.cross(t).normalized()
            rings.append([self.bm.verts.new(p + (s * math.cos(a) + u * math.sin(a)) * r)
                          for a in (k * math.tau / sides for k in range(sides))])
        faces = []
        for r0, r1 in zip(rings[:-1], rings[1:]):
            for k in range(sides):
                f = self.bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
                f.material_index = slot
                faces.append(f)
        self.uv_jobs.append((faces, 1.0, False))

    def finish(self, parent):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        for faces, tile, rot in self.uv_jobs:
            box_uv(self.bm, [f for f in faces if f.is_valid], tile, rot)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.uv_layers[0].name = "UVMap"                    # the photo materials read the map by this name
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me)
        parent.users_collection[0].objects.link(ob)
        ob.parent = parent
        return ob


def roof(B, TILES, CONC):
    t = math.tan(PITCH)
    xe = X1 + EAVE
    ze = RIDGE - xe * t                                   # eaves underside
    ya, yb = Y0 - VERGE, Y1 + VERGE
    for s in (-1, 1):                                     # the two slopes: a slab each
        pts = [(0.0, RIDGE), (s * xe, ze), (s * xe, ze + SLAB / math.cos(PITCH)), (0.0, RIDGE + SLAB / math.cos(PITCH))]
        B.poly(pts if s > 0 else pts[::-1], "y", ya, yb, TILES, TILE_TILE)
    zr = RIDGE + SLAB / math.cos(PITCH)
    B.tube([Vector((0, ya - 0.02, zr - 0.02)), Vector((0, yb + 0.02, zr - 0.02))], 0.11, TILES, sides=10)   # ridge
    for yv in (ya, yb):                                   # verges: a tile roll along each rake
        for s in (-1, 1):
            B.tube([Vector((0, yv, zr + 0.01)), Vector((s * xe, yv, ze + SLAB + 0.01))], 0.05, TILES, sides=6)
    return ze


def gables(B, BRICK, DARK, VENT):
    """Brick gable triangles over the front and back walls, a round vent in each."""
    for y0, y1, out in ((Y0, Y0 + 0.15, -1), (Y1 - 0.15, Y1, 1)):
        pts = [(X0, Z_TOP), (X1, Z_TOP), (X1, roof_z(X1)), (0.0, roof_z(0.0)), (X0, roof_z(X0))]
        B.poly(pts, "y", y0, y1, BRICK)
        yo = Y0 if out < 0 else Y1
        zc = Z_TOP + (roof_z(0) - Z_TOP) * 0.45
        ring = [(0.36 * math.cos(a), zc + 0.36 * math.sin(a)) for a in (k * math.tau / 16 for k in range(16))]
        inner = [(0.25 * math.cos(a), zc + 0.25 * math.sin(a)) for a in (k * math.tau / 16 for k in range(16))]
        B.poly(ring, "y", yo + out * 0.04, yo, DARK)                       # the brick ring round it
        B.poly(inner, "y", yo + out * 0.045, yo + out * 0.035, VENT)       # the dark louvre
        for k in range(-2, 3):                                             # louvre slats
            B.box((-0.22, yo + out * 0.05 - 0.01, zc + k * 0.08 - 0.012), (0.22, yo + out * 0.05 + 0.01,
                                                                          zc + k * 0.08 + 0.012), VENT)
        # a brick coping strip along each rake, standing out a little
        for s in (-1, 1):
            xa, xb = 0.0, s * X1
            za, zb = roof_z(xa), roof_z(xb)
            pts = [(xa, za - 0.16), (xb, zb - 0.16), (xb, zb), (xa, za)]
            B.poly(pts if s > 0 else pts[::-1], "y", yo, yo + out * 0.05, DARK)


def cornice(B, DARK):
    """Two brick courses stepping out under each eave, closing the wall top up to the roof."""
    for s in (-1, 1):
        x = X1 if s > 0 else X0
        for k, (za, zb, out) in enumerate(((Z_TOP - 0.22, Z_TOP - 0.08, 0.05), (Z_TOP - 0.08, roof_z(X1) + 0.02, 0.11))):
            xa, xb = sorted((x - s * 0.02, x + s * out))
            B.box((xa, Y0 - (0.05 if k else 0.03), za), (xb, Y1 + (0.05 if k else 0.03), zb), DARK)


def piers(B, DARK):
    for x in (X0, X1):
        for y in (Y0, Y1):
            sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1)
            B.box((min(x - sx * 0.40, x + sx * 0.06), min(y - sy * 0.02, y + sy * 0.06), Z_FLOOR + 0.70),
                  (max(x - sx * 0.40, x + sx * 0.06), max(y - sy * 0.02, y + sy * 0.06), Z_TOP - 0.22), DARK)
            B.box((min(x - sx * 0.02, x + sx * 0.06), min(y - sy * 0.40, y + sy * 0.06), Z_FLOOR + 0.70),
                  (max(x - sx * 0.02, x + sx * 0.06), max(y - sy * 0.40, y + sy * 0.06), Z_TOP - 0.22), DARK)


def heads_and_sills(B, DARK, CONC):
    for side, a, b in WINDOWS:
        lo, hi = a - 0.12, b + 0.12
        if side in ("Y0", "Y1"):
            y = Y0 if side == "Y0" else Y1
            o = -1 if side == "Y0" else 1
            B.box((lo, min(y, y + o * 0.04), WIN_Z[1]), (hi, max(y, y + o * 0.04), WIN_Z[1] + 0.24), DARK, rotate=True)
            B.box((a - 0.06, min(y - o * 0.02, y + o * 0.09), WIN_Z[0] - 0.07), (b + 0.06, max(y - o * 0.02, y + o * 0.09),
                                                                                WIN_Z[0]), CONC)
        else:
            x = X0 if side == "X0" else X1
            o = -1 if side == "X0" else 1
            B.box((min(x, x + o * 0.04), lo, WIN_Z[1]), (max(x, x + o * 0.04), hi, WIN_Z[1] + 0.24), DARK, rotate=True)
            B.box((min(x - o * 0.02, x + o * 0.09), a - 0.06, WIN_Z[0] - 0.07), (max(x - o * 0.02, x + o * 0.09), b + 0.06,
                                                                                WIN_Z[0]), CONC)


def chimney(B, BRICK, CONC):
    """A brick stack through the right slope near the back (a stove inside, one day)."""
    cx, cy, w = 2.0, 3.6, 0.52
    zb = roof_z(cx + w / 2) - 0.1
    zt = RIDGE + 0.75
    B.box((cx - w / 2, cy - w / 2, zb), (cx + w / 2, cy + w / 2, zt), BRICK)
    B.box((cx - w / 2 - 0.05, cy - w / 2 - 0.05, zt - 0.12), (cx + w / 2 + 0.05, cy + w / 2 + 0.05, zt), BRICK)
    B.box((cx - w / 2 - 0.07, cy - w / 2 - 0.07, zt), (cx + w / 2 + 0.07, cy + w / 2 + 0.07, zt + 0.06), CONC)
    B.tube([Vector((cx, cy, zt + 0.06)), Vector((cx, cy, zt + 0.30))], 0.09, CONC, sides=8)     # a clay pot


def gutters(B, GALV, ze):
    for s in (-1, 1):
        x = s * (X1 + EAVE + 0.02)
        z = ze - 0.06
        B.tube([Vector((x, Y0 - VERGE + 0.05, z)), Vector((x, Y1 + VERGE - 0.05, z))], 0.07, GALV, sides=8)
        for y in (Y0 + 0.25, Y1 - 0.25):                  # downpipes at the corners, a swan neck to the wall
            xw = s * (X1 + 0.12)
            B.tube([Vector((x, y, z - 0.05)), Vector((x, y, z - 0.25)), Vector((xw, y, z - 0.45)),
                    Vector((xw, y, 0.45)), Vector((xw + s * 0.12, y, 0.25))], 0.04, GALV, sides=8)


# ------------------------------------------------------------------ the old outside
def strip_old(house, details):
    """Off the house: the hip roof and its fascia ring. Off the details: the all-round gutters, the path lights."""
    for ob, gone in ((house, {"C_roof_red", "C_window_frame"}), (details, {"C_gutter", "C_bollard", "C_lamp"})):
        names = [m.name if m else "" for m in ob.data.materials]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] in gone], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()


def reskin(ob, swap, uv_mats):
    """Materials swapped in place (same faces); those in uv_mats box-mapped at the brick's real size."""
    for i, m in enumerate(ob.data.materials):
        if m and m.name in swap:
            ob.data.materials[i] = swap[m.name]
    names = [m.name if m else "" for m in ob.data.materials]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    box_uv(bm, [f for f in bm.faces if names[f.material_index] in uv_mats], BRICK_TILE)
    bm.transform(ob.matrix_world.inverted())
    bm.to_mesh(ob.data)
    bm.free()


def main():
    src = bpy.data.filepath
    backup = os.path.join(os.path.dirname(os.path.dirname(src)), "backups", "workshop_before_exterior_2026-12-07.blend")
    if not os.path.exists(backup):
        os.makedirs(os.path.dirname(backup), exist_ok=True)
        shutil.copy2(src, backup)
        print("backup", backup)
    else:                                                   # a rerun: from the original outside
        bpy.ops.wm.open_mainfile(filepath=backup)
    root = bpy.data.objects["workshop"]
    house = bpy.data.objects["Lot_06_House"]
    details = next(o for o in bpy.data.objects if o.name.startswith("Lot_06_Details"))

    BRICK = material("WS_Brick", "C_house_brick", tint=(0.92, 0.86, 0.82))
    DARK = material("WS_BrickDark", "C_house_brick", tint=(0.62, 0.52, 0.48))
    TILES = bpy.data.materials["C_roof_red"]
    CONC = bpy.data.materials["C_plinth"]
    STEEL = material("WS_WindowSteel", color=(0.07, 0.11, 0.09), metal=0.55, rough=0.5)
    GALV = material("WS_Galvanised", color=(0.42, 0.43, 0.42), metal=0.85, rough=0.45)
    VENT = material("WS_VentDark", color=(0.04, 0.04, 0.04), rough=0.8)

    strip_old(house, details)
    reskin(house, {"C_wall_white": BRICK, "painted_wooden_table": STEEL}, {"WS_Brick"})
    reskin(details, {"C_house_brick": DARK}, {"WS_BrickDark"})

    B = Build("WS_Exterior", [BRICK, DARK, TILES, CONC, GALV, VENT])
    sl = {m.name: i for i, m in enumerate(B.mats)}
    ze = roof(B, sl["C_roof_red"], sl["C_plinth"])
    gables(B, sl["WS_Brick"], sl["WS_BrickDark"], sl["WS_VentDark"])
    cornice(B, sl["WS_BrickDark"])
    piers(B, sl["WS_BrickDark"])
    heads_and_sills(B, sl["WS_BrickDark"], sl["C_plinth"])
    chimney(B, sl["WS_BrickDark"], sl["C_plinth"])
    gutters(B, sl["WS_Galvanised"], ze)
    ext = B.finish(root)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print("EXTERIOR %d faces; workshop %d tris" % (len(ext.data.polygons), tris))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=src, compress=True)
    print("saved", src)


main()
