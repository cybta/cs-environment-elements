"""Square garden bollard light. Light window faces -Y, metres, origin on the ground."""
import bmesh
import bpy
from mathutils import Vector

W, H = .075, .78            # half width of the body, height where the cap starts
BASE, BASE_H = .105, .025
CAP_H, PEAK = .036, .018
GAP = .006


def build(coll, metal, glow):
    bm = bmesh.new()

    def V(*p):
        return bm.verts.new(p)

    def rect(h, z):
        return [V(-h, -h, z), V(h, -h, z), V(h, h, z), V(-h, h, z)]

    def skirt(a, b):
        return [bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])) for i in range(4)]

    ch = .003
    # foot plate with a chamfered top edge
    r0, r1, r2 = rect(BASE, 0), rect(BASE, BASE_H - ch), rect(BASE - ch, BASE_H)
    skirt(r0, r1), skirt(r1, r2)
    b0 = rect(W, BASE_H)
    skirt(r2, b0)

    # body: plain back and sides, window recess in the front
    top = rect(W, H)
    for i in (1, 2, 3):
        bm.faces.new((b0[i], b0[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    fx, z0, z1 = W - .009, H - .215, H - .016
    o = [V(-fx, -W, z0), V(fx, -W, z0), V(fx, -W, z1), V(-fx, -W, z1)]
    fr = [b0[0], b0[1], top[1], top[0]]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((fr[i], fr[j], o[j], o[i]))
    d, px = .042, fx - .014
    p = [V(-px, -W + d, z0 + .030), V(px, -W + d, z0 + .030), V(px, -W + d, z1 - .012), V(-px, -W + d, z1 - .012)]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((o[i], o[j], p[j], p[i]))
    lamp = bm.faces.new(p)

    # shadow gap, then the cap with a low pyramid top
    g0, g1 = rect(W - .006, H), rect(W - .006, H + GAP)
    skirt(top, g0), skirt(g0, g1)
    c = W + .001
    c0, c1, c2 = rect(c, H + GAP), rect(c, H + GAP + CAP_H - ch), rect(c - ch, H + GAP + CAP_H)
    skirt(g1, c0), skirt(c0, c1), skirt(c1, c2)
    tip = V(0, 0, H + GAP + CAP_H + PEAK)
    for i in range(4):
        bm.faces.new((c2[i], c2[(i + 1) % 4], tip))

    # thin chamfer down the four body corners
    bm.verts.ensure_lookup_table()
    corner = [e for e in bm.edges if abs(abs(e.verts[0].co.x) - W) < 1e-6 and abs(abs(e.verts[0].co.y) - W) < 1e-6
              and (e.verts[0].co.xy - e.verts[1].co.xy).length < 1e-6 and e.calc_length() > .3]
    bmesh.ops.bevel(bm, geom=corner, offset=ch, offset_type='OFFSET', segments=1, profile=.5, affect='EDGES',
                    clamp_overlap=True)
    lamp = next(f for f in bm.faces if all(abs(v.co.y - (-W + d)) < 1e-6 for v in f.verts))
    lamp.material_index = 1
    # simple box UVs in metres, so a texture can be added later
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        k = max(range(3), key=lambda a: abs(n[a]))
        for lo in f.loops:
            q = lo.vert.co
            lo[uv].uv = ((q.y, q.z), (q.x, q.z), (q.x, q.y))[k]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("garden-light")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(metal)
    me.materials.append(glow)
    ob = bpy.data.objects.new("garden-light", me)
    coll.objects.link(ob)
    return ob
