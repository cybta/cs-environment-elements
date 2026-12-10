"""Opens a shopping-row building for play in the game (user, 2026-12-10: Sam's cafe = Shop 1 of east-shops-1-3,
Jennifer's office = Office 1 over it). export_house.py calls prepare(root, split_doors) before it merges LOD0:

- every street door leaf (shop.py `door()`: stiles, rails, kick panel and its field, the leaf's glass, the pull handles
  on both faces, all loose boxes inside Shopfronts / ShopGlass / Hardware) moves to its own <root>_GF_FrontDoor_N, so
  Godot's ValleyHouse can swing it; the frame, transom and fanlight stay put;
- <root>_GF_Doors / <root>_F1_Doors (the wooden inner doors: stockrooms, WC, back hall, the offices) become
  <root>_<floor>_InnerDoors and are split per door like a cottage's (split_doors).
The stairs stay in _Inside (two flights and a half landing: the game walks them, no ramp).
Nothing is saved back into the .blend (export_house.py never saves).
"""
import bmesh
import bpy
from mathutils import Vector

PLAY = ("east-shops-1-3",)          # Godot: ValleyHouse.ENTERABLE
LEAF_PARTS = ("Shopfronts", "ShopGlass", "Hardware")
KICK_H = (0.45, 0.52)               # a leaf's kick panel: this tall (shop.py: 0.005 .. 0.5 over the sill)
KICK_DEPTH = (0.04, 0.06)           # and 5 cm thick
STILE = 0.105                       # m: a leaf reaches this far past its kick panel (its stiles: 8-10 cm)
LEAF_DEPTH = 0.08                   # leaf boxes are at most 7 cm thick (the frame's jambs / transom: 10-12 cm)
NEAR_PLANE = 0.11                   # m from the leaf's plane (the handles stand 9 cm off both faces)


def islands(o):
    """[[face indices], lo, hi] per loose part of mesh object o, boxes in world space."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    mw = o.matrix_world
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isle = [f], []
        seen.add(f.index)
        while stack:
            x = stack.pop()
            isle.append(x.index)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen:
                        seen.add(y.index)
                        stack.append(y)
        vs = [mw @ v.co for i in isle for v in bm.faces[i].verts]
        out.append([isle, Vector([min(v[k] for v in vs) for k in range(3)]), Vector([max(v[k] for v in vs) for k in range(3)])])
    bm.free()
    return out


def _keep_faces(o, keep, name=None):
    """A copy of o holding only faces `keep` (named `name`), or o itself cut down to them when name is None."""
    t = o
    if name is not None:
        t = o.copy()
        t.data = o.data.copy()
        t.name = t.data.name = name
        for c in o.users_collection:
            c.objects.link(t)
    bm = bmesh.new()
    bm.from_mesh(t.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
    bm.to_mesh(t.data)
    bm.free()
    return t


def front_leaves(root):
    """The street door leaves -> <root>_GF_FrontDoor_N (sorted along x). Returns how many."""
    objs = {k: bpy.data.objects.get("%s_%s" % (root.name, k)) for k in LEAF_PARTS}
    if objs["Shopfronts"] is None:
        return 0
    parts = {k: islands(o) for k, o in objs.items() if o is not None}
    kicks = []
    for faces, lo, hi in parts["Shopfronts"]:
        sz = hi - lo
        depth, width = min(sz.x, sz.y), max(sz.x, sz.y)
        if KICK_H[0] <= sz.z <= KICK_H[1] and KICK_DEPTH[0] <= depth <= KICK_DEPTH[1] and width > 0.25:
            kicks.append((lo, hi, sz.x >= sz.y))          # along x: a door in an X wall (the street front)
    kicks.sort(key=lambda k: (round(k[0].x, 2), round(k[0].y, 2)))
    taken = {k: set() for k in parts}
    leaves = []                                            # per leaf: {part name: [faces]}
    for lo, hi, on_x in kicks:
        a = 0 if on_x else 1                               # the axis along the wall
        b = 1 - a                                          # across it
        plane = (lo[b] + hi[b]) / 2
        leaf = {}
        top = lo.z
        for name in ("Shopfronts", "ShopGlass", "Hardware"):
            for n, (faces, plo, phi) in enumerate(parts.get(name, [])):
                if n in taken[name]:
                    continue
                c = (plo + phi) / 2
                if not (lo[a] - STILE <= c[a] <= hi[a] + STILE) or abs(c[b] - plane) > NEAR_PLANE:
                    continue
                if plo.z < lo.z - 0.02 or (phi[b] - plo[b] > LEAF_DEPTH and name != "Hardware"):
                    continue
                if name == "Shopfronts" and abs(phi[b] - plo[b] - 0.05) < 0.006 and phi.z - plo.z > 1.6:
                    top = max(top, phi.z)                  # a stile: the leaf's top
                leaf.setdefault(name, []).append((n, faces, plo, phi))
        # what stands above the leaf's stiles is the frame's (transom bar, fanlight)
        keep = {}
        for name, lst in leaf.items():
            for n, faces, plo, phi in lst:
                if phi.z <= top + 0.01:
                    keep.setdefault(name, []).extend(faces)
                    taken[name].add(n)
        if keep:
            leaves.append(keep)
    for i, keep in enumerate(leaves, 1):
        pieces = []
        for name, faces in keep.items():
            pieces.append(_keep_faces(objs[name], set(faces), "%s_GF_FrontDoor_%d_%s" % (root.name, i, name)))
        a = pieces[0]
        if len(pieces) > 1:
            with bpy.context.temp_override(active_object=a, object=a, selected_objects=pieces,
                                           selected_editable_objects=pieces):
                bpy.ops.object.join()
        a.name = a.data.name = "%s_GF_FrontDoor_%d" % (root.name, i)
    for name, o in objs.items():                           # the leaves out of the shopfront
        if o is not None and taken.get(name):
            gone = {f for n in taken[name] for f in parts[name][n][0]}
            all_faces = set(range(len(o.data.polygons)))
            _keep_faces(o, all_faces - gone)
    return len(leaves)


def prepare(root, split_doors):
    if root.name not in PLAY:
        return False
    n = front_leaves(root)
    inner = 0
    for floor in ("GF", "F1"):
        o = bpy.data.objects.get("%s_%s_Doors" % (root.name, floor))
        if o is None or not o.data.polygons:
            continue
        o.name = o.data.name = "%s_%s_InnerDoors" % (root.name, floor)
        split_doors(o)
        inner += 1
    print("shop_play: %s: %d street door leaves, inner doors split on %d floors" % (root.name, n, inner))
    return True
