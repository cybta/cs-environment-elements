"""Parking lots for the east side's two shop rows (user, 2026-12-02: "parking lots near the shops"), built into "East Side Road and env.blend" (collection
"ES Parking": objects road-parking-<shops>[-ramps|-lines|-kerb] so the game's EastSide draws and collides them like the other road-* ground, plus street lamps).

    blender -b --factory-startup "<East Side>/East Side Road and env.blend" --python east_shop_parking.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the collection.

Both lots: [aisle 6 m][stalls 5 m, 2.6 m wide][stalls 5 m, back to back][aisle 6 m], a connecting lane at one end, floor 3 mm above the road's raised sidewalk
(z 43.092), so it is flush with it. Entrances are wedges over the curb: they start on the asphalt (3 mm thick, flush) at the measured asphalt edge, climb to
the lot's level at the curb and run flat over the sidewalk to the lot; the edges are ray-cast in this file.
  Shops 1-3 (front 2-3 m from the road): a lot WEST of them, 20 x 22 m, its road side on the road's sidewalk, two 5 m entrances onto the road.
  Shops 4-6 (face open grass): a lot in FRONT of them, 27 x 22 m, aisle next to the shops' sidewalk, a 6 m access drive from the lane at its north end to the road.
"""
import math
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sc = bpy.context.scene
COLL = "ES Parking"
STALL, SW, AISLE = 2.6, 5.0, 6.0               # stall width, depth; aisle
DEPTH = AISLE + 2 * SW + AISLE
FEATHER, SKIRT = 0.6, 0.4
ASPHALT_MAX = 43.04                            # below: asphalt (42.992), above: the raised sidewalk (43.092)


def mat(name, color, rough, image=None):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1)
    if image and os.path.exists(image):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image, check_existing=True)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


class Frame:
    """A lot's frame: u along the lot's width, v into its depth, mapped through the shop's matrix to the world."""

    def __init__(self, M, org, du, dv):
        self.M, self.org, self.du, self.dv = M, org, du, dv       # org: local (x, y); du, dv: local unit vectors

    def local(self, u, v):
        return (self.org[0] + self.du[0] * u + self.dv[0] * v, self.org[1] + self.du[1] * u + self.dv[1] * v)

    def world(self, u, v):
        x, y = self.local(u, v)
        w = self.M @ Vector((x, y, 0))
        return Vector((w.x, w.y))

    def angle(self):
        return self.M.to_euler().z


class Road:
    """Ray casts against the road-* surfaces only (everything else hidden)."""

    def __init__(self):
        for o in bpy.data.objects:
            o.hide_viewport = not (o.name.startswith("road-") and "cutter" not in o.name or o.name == "crosswalks")
        bpy.context.view_layer.update()
        self.dg = bpy.context.evaluated_depsgraph_get()

    def z(self, p):
        h, loc, nor, idx, ob, mt = sc.ray_cast(self.dg, Vector((p.x, p.y, 200)), Vector((0, 0, -1)))
        return loc.z if h else None

    def scan(self, p0, a, dmax=60.0):
        """From p0 along a (unit, xy): (d_s, z_s, d_e, z_e): the first road surface (the sidewalk) and the asphalt after it."""
        ds = zs = de = ze = None
        for k in range(0, int(dmax / 0.02)):
            d = k * 0.02
            z = self.z(p0 + a * d)
            if z is None:
                continue
            if ds is None:
                ds, zs = d, z
            if z < ASPHALT_MAX:
                de, ze = d, z
                break
        return ds, zs, de, ze


def shell(bm, top, bottom_z):
    """A closed block from a ring of top points [(x, y, z)]: top polygon, bottom polygon, skirt."""
    vt = [bm.verts.new(p) for p in top]
    vb = [bm.verts.new((p[0], p[1], bottom_z)) for p in top]
    bm.faces.new(vt)
    bm.faces.new(vb[::-1])
    n = len(top)
    for i in range(n):
        bm.faces.new((vt[i], vb[i], vb[(i + 1) % n], vt[(i + 1) % n]))


def finish(name, bm, material, coll):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / 4.0, lp.vert.co.y / 4.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ramp(bm, rows, bottom_z):
    """rows: [[(x, y, z)] across the entrance] from the feather edge to the lot: a closed wedge."""
    n = len(rows[0])
    V = [[bm.verts.new(p) for p in r] for r in rows]
    B = [[bm.verts.new((p[0], p[1], bottom_z)) for p in r] for r in rows]
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
            bm.faces.new((B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]))
    for i in range(len(rows) - 1):
        for j in (0, n - 1):
            bm.faces.new((V[i][j], V[i + 1][j], B[i + 1][j], B[i][j]))
    for j in range(n - 1):
        for i in (0, len(rows) - 1):
            bm.faces.new((V[i][j], V[i][j + 1], B[i][j + 1], B[i][j]))


def box(bm, F, u0, v0, u1, v1, z0, z1):
    """An axis-aligned (in the lot's frame) box."""
    pts = [F.world(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    vb = [bm.verts.new((p.x, p.y, z0)) for p in pts]
    vt = [bm.verts.new((p.x, p.y, z1)) for p in pts]
    bm.faces.new(vt)
    bm.faces.new(vb[::-1])
    for i in range(4):
        bm.faces.new((vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]))


def kerb_strip(bm, F, path, z0, z1):
    """One continuous kerb along a path [(u_in, v_in, u_out, v_out)] (its inner and outer edge at each point): the corners share their vertices, so
    two sides meet in one mitred corner instead of two butting boxes with a notch (user, 2026-12-03)."""
    rows = []
    for ui, vi, uo, vo in path:
        a, b = F.world(ui, vi), F.world(uo, vo)
        rows.append([bm.verts.new((a.x, a.y, z1)), bm.verts.new((b.x, b.y, z1)), bm.verts.new((b.x, b.y, z0)), bm.verts.new((a.x, a.y, z0))])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):                                         # top, outer wall, bottom, inner wall
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % 4], r0[(k + 1) % 4]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])


def lot(name, F, W, lane, lane_at, entrances, front, road, kerbs, raised, drive=None):
    """W: lot width; lane: width of the connecting lane at `lane_at` ("start" / "end" of u); entrances: [(u0, u1, -1)] onto the road along -v (lot 1-3);
    kerbs: flush kerb boxes [(u0, v0, u1, v1)]; raised: the raised kerb's path [(u_in, v_in, u_out, v_out)] (one piece round the corners);
    front: [(u, v)] the lot's road-side edge (v <= 0 where the sidewalk is); drive: (v0, v1, direction along -u) the access drive of the lot at 4-6."""
    coll = bpy.data.collections[COLL]
    zl = LEVEL
    m_asph = mat("C_parking_asphalt", (0.09, 0.09, 0.095), 0.92,
                 os.path.join(os.path.dirname(bpy.data.filepath), "textures", "asphalt", "asphalt_02_diff.jpg"))   # plain (the _1k one has lane markings)
    m_line = mat("C_parking_line", (0.85, 0.85, 0.82), 0.8)
    m_kerb = mat("C_parking_kerb", (0.55, 0.55, 0.53), 0.85)
    # asphalt floor: the road side follows the sidewalk's edge
    bm = bmesh.new()
    ring = [(F.world(u, v).x, F.world(u, v).y, zl) for u, v in front]
    ring += [(F.world(W, DEPTH).x, F.world(W, DEPTH).y, zl), (F.world(0, DEPTH).x, F.world(0, DEPTH).y, zl)]
    shell(bm, ring, zl - SKIRT)
    finish("road-parking-%s" % name, bm, m_asph, coll)
    # entrances / drive
    bm = bmesh.new()
    a_world = Vector((0, 0))
    for (u0, u1) in entrances:
        rows = [[], [], []]
        for k in range(9):
            u = u0 + (u1 - u0) * k / 8
            p0 = F.world(u, 4.0)
            a = (F.world(u, 3.0) - F.world(u, 4.0)).normalized()
            ds, zs, de, ze = road.scan(p0, a)
            if ds is None or de is None:
                print("   NO ROAD at", name, round(u, 1))
                continue
            rows[0].append((*(p0 + a * (de + FEATHER)), ze + 0.003))
            rows[1].append((*(p0 + a * de), zs + 0.003))
            rows[2].append((*(p0 + a * ds), zs + 0.003))
        if len(rows[0]) > 2:
            ramp(bm, rows, zl - SKIRT)
    if drive:
        v0, v1 = drive
        # a straight strip from the lot's start edge (u = 0) along -u to the road, 6 m wide, flat at the lot's level, wedge over the curb at its end
        rows = [[], [], []]
        strip = [[], []]
        for k in range(9):
            v = v0 + (v1 - v0) * k / 8
            p0 = F.world(0, v)
            a = (F.world(-1, v) - F.world(0, v)).normalized()
            ds, zs, de, ze = road.scan(p0, a, 80)
            if ds is None or de is None:
                print("   NO ROAD for the drive at", round(v, 1))
                continue
            rows[0].append((*(p0 + a * (de + FEATHER)), ze + 0.003))
            rows[1].append((*(p0 + a * de), zs + 0.003))
            rows[2].append((*(p0 + a * ds), zs + 0.003))
            strip[0].append((*p0, zl))
            strip[1].append((*(p0 + a * ds), zl))
        if len(rows[0]) > 2:
            ramp(bm, rows, zl - SKIRT)
            ramp(bm, [strip[1], strip[0]], zl - SKIRT)
            print("   drive %.1f m long" % ((Vector(strip[1][4][:2]) - Vector(strip[0][4][:2])).length))
    finish("road-parking-%s-ramps" % name, bm, m_asph, coll)
    # lines
    bm = bmesh.new()
    n_st = int((W - lane) / STALL + 1e-6)
    u_st = lane if lane_at == "start" else 0.0
    for row in (AISLE, AISLE + SW):
        for k in range(n_st + 1):
            u = u_st + k * STALL
            box(bm, F, u - 0.05, row, u + 0.05, row + SW, zl, zl + 0.008)
    u_end = u_st + n_st * STALL
    for v in (AISLE, AISLE + SW, AISLE + 2 * SW):          # the rows' fronts and the line between them
        box(bm, F, u_st - 0.05, v - 0.05, u_end + 0.05, v + 0.05, zl, zl + 0.008)
    finish("road-parking-%s-lines" % name, bm, m_line, coll)
    # kerbs: raised (0.12) round the sides and the back, one piece; flush lines (4 mm) where the lot meets a walkway or the shops' sidewalk
    bm = bmesh.new()
    kerb_strip(bm, F, raised, zl - SKIRT, zl + 0.12)
    for u0, v0, u1, v1 in kerbs:
        box(bm, F, u0, v0, u1, v1, zl - SKIRT, zl + 0.004)
    finish("road-parking-%s-kerb" % name, bm, m_kerb, coll)
    return n_st


# The road sidewalk's own paving mapping (its UVMeters layer, fitted over 15 m in front of shops 1-3: ~1 repeat / m)
SIDEWALK_UV = ((1.00463, -0.02678), (0.03112, 0.99377), (106.01453, 14.40917))


def forecourt(M, x_lot, road):
    """Shops 1-3 (user, 2026-12-03: "merge the shop and the road side walk, 1 texture"): ONE paving from the asphalt's edge to the shop fronts
    (the road's sidewalk there, the old forecourt and the shops' own front sidewalk, whose tops east_shops13_one_paving.py deletes from the
    shop file) plus the walkway between the lot and the shops' west side; C_sidewalk mapped from above with the road sidewalk's own mapping,
    so it meets the rest of the road's sidewalk without a change of tiles. The road sidewalk's faces under it are cut away (cut_road_walk)."""
    F = Frame(M, (0.0, 0.0), (1, 0), (0, 1))                         # the shops' own space
    SX, YF, YFAC, YB = 13.25, -6.75, -4.15, 4.85                     # shop sidewalk x +-13.25, its front edge, the shop fronts, the ring's back
    edge = []
    n = int(round(2 * (SX - x_lot)))
    for i in range(n + 1):
        x = x_lot + (SX - x_lot) * i / n
        p0 = F.world(x, YF + 0.5)
        a = (F.world(x, YF - 0.5) - p0).normalized()
        _ds, _zs, de, _ze = road.scan(p0, a, 12.0)
        edge.append((x, YF + 0.5 - de if de is not None else YF - 0.5))
    ring = [(x, y) for x, y in edge] + [(SX, YFAC), (-SX, YFAC), (-SX, YB), (x_lot, YB)]
    poly = [F.world(x, y) for x, y in ring]
    cut_road_walk(poly, [(F.world(x_lot, YF), F.world(x_lot + 1, YF)), (F.world(SX, YF), F.world(SX + 1, YF))])
    bm = bmesh.new()
    shell(bm, [(p.x, p.y, LEVEL) for p in poly], LEVEL - SKIRT)
    m = bpy.data.materials.get("C_sidewalk") or mat("C_sidewalk", (0.6, 0.6, 0.58), 0.85)
    ob = finish("road-parking-shops-1-3-walk", bm, m, bpy.data.collections[COLL])
    (ux, vx), (uy, vy), (u0, v0) = SIDEWALK_UV
    uv = ob.data.uv_layers.active
    for lp in ob.data.loops:
        w = ob.data.vertices[lp.vertex_index].co
        uv.data[lp.index].uv = (ux * w.x + uy * w.y + u0, vx * w.x + vy * w.y + v0)
    print("   one paving: asphalt edge y %.2f .. %.2f" % (min(y for _x, y in edge), max(y for _x, y in edge)))


def _inside(p, poly):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        a, b = poly[i], poly[j]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            c = not c
        j = i
    return c


def cut_road_walk(poly, ends):
    """The road-*-raster sidewalk (C_sidewalk) under the one paving: cut straight across at its two ends (vertical planes through each pair of
    points in `ends`), then its C_sidewalk faces inside `poly` deleted (the kerb's C_curb face at the asphalt stays)."""
    lo = Vector((min(p.x for p in poly) - 2, min(p.y for p in poly) - 2))
    hi = Vector((max(p.x for p in poly) + 2, max(p.y for p in poly) + 2))
    for o in [o for o in bpy.data.objects if o.name.startswith("road-") and o.name.endswith("-raster") and o.type == "MESH"]:
        names = [m.name if m else "" for m in o.data.materials]
        if "C_sidewalk" not in names:
            continue
        si = names.index("C_sidewalk")
        Mi = o.matrix_world.inverted()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        near = lambda f: (lambda c: lo.x <= c.x <= hi.x and lo.y <= c.y <= hi.y)(o.matrix_world @ f.calc_center_median())
        for a, b in ends:
            geom = [f for f in bm.faces if f.material_index == si and near(f)]
            if not geom:
                continue
            geom = list({e for f in geom for e in f.edges}) + list({v for f in geom for v in f.verts}) + geom
            d = (b - a).normalized()
            no = Mi.to_3x3() @ Vector((-d.y, d.x, 0))
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Mi @ Vector((a.x, a.y, 0)), plane_no=no)
        dead = [f for f in bm.faces if f.material_index == si and near(f)
                and _inside((lambda c: Vector((c.x, c.y)))(o.matrix_world @ f.calc_center_median()), poly)]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        print("   %s: %d sidewalk faces under the one paving removed" % (o.name, len(dead)))


def lamps(F, W, lane, lane_at, name):
    from cs_environment_elements import props
    from cs_environment_elements.core import library
    cat = props.CATALOG
    item = cat.find("LAMPS", "NEW", "street_lamp_bridge_double")
    coll = bpy.data.collections[COLL]
    u_st = lane if lane_at == "start" else 0.0
    n_st = int((W - lane) / STALL + 1e-6)
    for k in (1.5, n_st - 1.5):
        p = F.world(u_st + k * STALL, AISLE + SW)
        rot = F.angle() + (0.0 if F.dv[1] > 0 else math.pi)
        o = library.place(item, cat.folder, coll, Vector((p.x, p.y, LEVEL)), rot)
        o.name = "lamp-new-street-double-%s-%d" % (name, int(k * 10))


W1, W2 = 20.0, 27.0
KERBS_1_3 = ([(W1 - 0.2, 0, W1, DEPTH)],                                         # flush; raised: west side then the back
             [(0, 0, -0.2, 0), (0, DEPTH, -0.2, DEPTH + 0.2), (W1, DEPTH, W1, DEPTH + 0.2)])
KERBS_4_6 = ([(0, 0, W2, 0.2)],                                                  # flush; raised: beside the drive, the back, the far side
             [(0, 5.5, -0.2, 5.5), (0, DEPTH, -0.2, DEPTH + 0.2), (W2, DEPTH, W2 + 0.2, DEPTH + 0.2), (W2, 0, W2 + 0.2, 0)])


def main():
    global LEVEL
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    import cs_environment_elements as pkg
    pkg.register()
    old = bpy.data.collections.get(COLL)
    if old is not None:
        for o in list(old.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    inst = {o.instance_collection.name: o for o in bpy.data.objects if o.instance_collection}
    mats = {n: inst[n].matrix_world.copy() for n in ("east-shops-1-3", "east-shops-4-6")}
    for o in bpy.data.objects:
        o.select_set(False)
    road = Road()
    # under "East Side": export_env.py only exports what is in that collection (2026-12-03: it was at the scene root and never shipped)
    bpy.data.collections["East Side"].children.link(bpy.data.collections.new(COLL))
    LEVEL = 43.092 + 0.003
    # ---- shops 1-3: west of them, road side on the road's sidewalk
    M = mats["east-shops-1-3"]
    X0 = -35.0
    F1 = Frame(M, (X0, 0.0), (1, 0), (0, 1))                       # u = local x - X0, v = local y - L
    # the sidewalk's inner edge along the lot: scan from local y +8 toward -Y
    L = -99.0
    xs = [X0 + 2.0 * i for i in range(11)]
    edge = []
    for x in xs:
        p0 = F1.world(x - X0, 8.0)
        a = (F1.world(x - X0, 7.0) - p0).normalized()
        ds, zs, de, ze = road.scan(p0, a)
        edge.append((x - X0, 8.0 - ds))
        L = max(L, 8.0 - ds)
        print("   edge x %.0f  y %.2f  z %.3f" % (x, 8.0 - ds, zs))
    F1 = Frame(M, (X0, L), (1, 0), (0, 1))
    front = [(u, y - L) for u, y in edge]
    print("LOT 1-3 L=%.2f" % L)
    n1 = lot("shops-1-3", F1, W1, 4.4, "end", [(1.5, 6.5), (15.0, 20.0)], front, road,
             KERBS_1_3[0], KERBS_1_3[1])
    forecourt(M, X0 + W1, road)
    lamps(F1, 20.0, 4.4, "end", "shops-1-3")
    # ---- shops 4-6: in front of them (local y -7 .. -29), the lane at the north end (local x -13.5), the drive along -x
    M = mats["east-shops-4-6"]
    F2 = Frame(M, (-13.5, -6.75), (1, 0), (0, -1))                # touching the shops' sidewalk (its front edge)
    n2 = lot("shops-4-6", F2, W2, 6.2, "start", [], [(0.0, 0.0), (W2, 0.0)], road,
             KERBS_4_6[0], KERBS_4_6[1], drive=(0.5, 5.5))
    lamps(F2, 27.0, 6.2, "start", "shops-4-6")
    print("PARKING stalls: shops 1-3 %d x 2 rows, shops 4-6 %d x 2 rows" % (n1, n2))
    for o in bpy.data.objects:
        o.hide_viewport = False
    lib = bpy.data.collections.get("Library") or None
    from cs_environment_elements.core import library
    libc = bpy.data.collections.get(library.LIB_NAME)
    if libc is not None:
        for c in list(libc.children_recursive):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
        bpy.data.collections.remove(libc)
    if over:
        folder = os.path.join(os.path.dirname(src), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, "East Side Road and env_before_parking_2026-12-02.blend")
        if os.path.exists(backup):
            backup = os.path.join(folder, "East Side Road and env_before_forecourt_2026-12-02.blend")
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
    print("SAVED", out)


if __name__ == "__main__":
    main()
