"""Old roadside mailboxes (user, 2026-12-06: three photos; "with the number of the lot on it"): Props > Old >
Mailboxes. The lot number is not in the models: props/mailbox.py puts it on as stickers when one is placed.

  MailboxPipe     galvanised gone to rust, on a rusty steel pipe with a top plate (1st photo)
  MailboxTimber   black paint worn to rust, on a rough post with a finial, an arm and a brace (2nd photo)
  MailboxStake    dull galvanised with rust streaks, on a plank on an iron stake (3rd photo)

Each: an empty on the ground (under the middle of the box) with Post and Box; Box has Door (origin on the hinge, opens
about local X, plus) and Flag (origin on its pivot, rises about local X, minus). Measures: props/mailbox_geom.py.
Slots: 0 fence wood, 1 the box's metal, 2 MailboxRustSteel, 3 MailboxFlag.

    blender -b --factory-startup --python build_mailbox.py      (-- render: previews, numbered, into render/)
Saves cs_environment_elements/props/assets/street/mailbox_old.blend (+ textures: tools/props/mailbox_tex.py).
"""
import os, sys, math, random, importlib.util
import bpy, bmesh
from mathutils import Vector, Matrix

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "furniture", "old")
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
PKG = os.path.join(REPO, "cs_environment_elements")
TEX = os.path.join(PKG, "props", "assets", "street", "textures")
OUT = os.path.join(PKG, "props", "assets", "street", "mailbox_old.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path[:0] = [HERE]
import mailbox_tex   # noqa: E402
_g = importlib.util.spec_from_file_location("mailbox_geom", os.path.join(PKG, "props", "mailbox_geom.py"))
mg = importlib.util.module_from_spec(_g); _g.loader.exec_module(mg)
exec(open(os.path.join(LIB, "bentwood_lib.py")).read())
exec(open(os.path.join(LIB, "playground_lib.py")).read())
_spec = importlib.util.spec_from_file_location("fence_geom", os.path.join(PKG, "buildings", "fence_geom.py"))
fg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fg)
rng = random.Random(5)
WOOD_I = 0
exec(open(os.path.join(HERE, "plank_lib.py")).read())
exec(open(os.path.join(HERE, "outbuild_lib.py")).read())
BOX_I, STEEL_I, FLAG_I = 1, 2, 3

SIMPLE_MATERIALS["MailboxFlag"] = ((0.62, 0.09, 0.025), 0.55, 0.0, None, 0)
BOX_MATS = {"MailboxGalvRust": "mailbox_galv_rust_diff.jpg", "MailboxGalv": "mailbox_galv_diff.jpg",
            "MailboxBlack": "mailbox_black_diff.jpg"}
_mb_ensure = ensure_material


def ensure_material(name="OldWornWood"):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    if name in BOX_MATS:
        mat = _image_mat(name, {"Base Color": os.path.join(TEX, BOX_MATS[name])}, 0.55)
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.0 if "Black" in name else 0.35
        return mat
    if name == "MailboxRustSteel":
        return _image_mat(name, {"Base Color": os.path.join(TEX, "drum_rust_diff_1k.jpg"),
                                 "Roughness": os.path.join(TEX, "drum_rust_rough_1k.jpg")})
    return _mb_ensure(name)


def slot(fs, i):
    for f in fs:
        f.material_index = i
    return fs


# ------------------------------------------------------------------ the box
def profile(w, r, z0, n=14):
    """(points, v of each): bottom left, up the side, over the arch, down to bottom right (the bottom closes it)."""
    pts = [(-w / 2, z0), (-w / 2, mg.HS)]
    pts += [(-math.cos(math.pi * i / n) * r, mg.HS + math.sin(math.pi * i / n) * r) for i in range(1, n)]
    pts += [(w / 2, mg.HS), (w / 2, z0)]
    run = [0.0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.dist(a, b))
    return pts, [s / run[-1] for s in run]


def sweep(pts, vs, y0, y1, u0, u1, flip=False):
    """The profile swept from y0 to y1, bottom included; U from u0 at y0 to u1 at y1, V round the profile."""
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        vi, vj = (vs[i], vs[j]) if j else (0.97, 1.0)          # the bottom strip: a bit of the lower edge
        quad = (a[i], a[j], b[j], b[i])
        uv = ((u0, vi), (u0, vj), (u1, vj), (u1, vi))
        if flip:
            quad, uv = quad[::-1], uv[::-1]
        f = bm.faces.new(quad)
        f.material_index, f.smooth = BOX_I, 0 < i < n - 2
        for l, t in zip(f.loops, uv):
            l[uvl].uv = t
    return a, b


def cap(ring, face_out):
    """A flat end on a ring: U 0.4-0.7 across, V 0.05-0.43 up (rustier at the top)."""
    f = bm.faces.new(ring if face_out else ring[::-1])
    f.material_index = BOX_I
    top = mg.HS + mg.R + mg.GAP
    for l in f.loops:
        x, z = l.vert.co.x, l.vert.co.z
        l[uvl].uv = (0.4 + (x / (mg.W + 0.01) + 0.5) * 0.3, 0.05 + max(z, 0) / top * 0.38)
    return f


def bridge(r0, r1):
    for i in range(len(r0)):
        j = (i + 1) % len(r0)
        f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        f.material_index = BOX_I
        for l in f.loops:
            l[uvl].uv = (0.02, 0.1)


def box_shell():
    t = 0.0012
    out, vo = profile(mg.W, mg.R, 0.0)
    inn, vi = profile(mg.W - 2 * t, mg.R - t, t)
    y0, y1 = mg.Y0, -mg.Y0
    of, ob = sweep(out, vo, y0, y1, 0.0, 1.0)
    inf, inb = sweep(inn, vi, y0, y1 - t, 0.0, 1.0)
    bridge(of, inf)                                                     # the rim at the open front
    cap(ob, True)
    cap(inb, False)
    for x in (-0.05, 0.05):                                             # two rails underneath
        slot(box((x - 0.01, y0 + 0.02, -0.008), (x + 0.01, y1 - 0.02, 0.0)), BOX_I)
    px, py, pz = mg.FLAG_PIVOT                                          # the flag's rivet
    slot(new_faces(tube, [Vector((mg.W / 2, py, pz)), Vector((px + 0.006, py, pz))], 0.006, sides=6),
         STEEL_I)


def door():
    g = mg.GAP
    yf, yb, t = mg.Y0 - g, mg.Y0 + 0.016, 0.0012
    out, vo = profile(mg.W + 2 * g, mg.R + g, -g)
    inn, vi = profile(mg.W + 2 * (g - t), mg.R + g - t, -g + t)
    of, ob = sweep(out, vo, yf, yb, 0.0, 0.035)
    inf, inb = sweep(inn, vi, yf + t, yb, 0.0, 0.035, flip=True)
    cap(of, False)
    cap(inf, True)
    bridge(inb, ob)
    top = mg.HS + mg.R + g
    slot(box((-0.013, yf - 0.009, top - 0.03), (0.013, yf, top + 0.006), bevel=0.002, segs=1), BOX_I)   # latch tab
    offset_verts(list(bm.faces), mg.HINGE)


def flag():
    px, py, pz = mg.FLAG_PIVOT
    x0, x1 = px, px + 0.004
    slot(box((x0, py - 0.15, pz - 0.011), (x1, py + 0.02, pz + 0.011), bevel=0.003, segs=1), FLAG_I)   # the arm
    slot(box((x0, py - 0.2, pz - 0.011), (x1, py - 0.135, pz + 0.06), bevel=0.004, segs=1), FLAG_I)  # the flag
    offset_verts(list(bm.faces), mg.FLAG_PIVOT)


# ------------------------------------------------------------------ posts (in the root's frame)
def shear_y(fs, z0, k):
    for v in {v for f in fs for v in f.verts}:
        v.co.y += k * (v.co.z - z0)
    return fs


def post_pipe(bz):
    slot(new_faces(tube, [Vector((0, 0.05, -0.08)), Vector((0, 0.05, bz - 0.022))], 0.024, sides=12),
         STEEL_I)
    fs = box((-0.06, -0.17, bz - 0.022), (0.06, 0.21, bz), bevel=0.004, segs=1)
    uv_box(fs, 0.5)
    slot(fs, STEEL_I)
    fs = box((-0.03, 0.02, bz - 0.06), (0.03, 0.08, bz - 0.022))                      # the collar on the pipe
    uv_box(fs, 0.5)
    slot(fs, STEEL_I)
    fs = box((mg.W / 2 + 0.001, 0.09, bz + 0.02), (mg.W / 2 + 0.005, 0.15, bz + 0.15), bevel=0.002, segs=1)
    slot(fs, FLAG_I)                                                                   # the orange hasp (1st photo)
    

def post_timber(bz):
    yc = 0.31
    plank((-0.055, yc - 0.055, -0.08), (0.055, yc + 0.055, 1.3), 2, bevel=0.006)
    plank((-0.062, yc - 0.062, 1.3), (0.062, yc + 0.062, 1.33), 0, bevel=0.004)           # collar under the finial
    b = [bm.verts.new((x, yc + y, 1.33)) for x, y in ((-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06))]
    apex = bm.verts.new((0, yc, 1.43))
    u0, u1, v0, v1 = fg.STRIPS[2]
    for i in range(4):
        f = bm.faces.new((b[i], b[(i + 1) % 4], apex))
        f.material_index = WOOD_I
        for l, uv in zip(f.loops, ((u0, v0), (u0 + 0.03, v0), (u0 + 0.015, v1))):
            l[uvl].uv = uv
    f = bm.faces.new(b[::-1])
    f.material_index = WOOD_I
    plank((-0.05, -0.26, bz - 0.09), (0.05, yc + 0.17, bz), 1, bevel=0.005)                # the arm, a stub past the post
    shear_y(plank((-0.035, yc - 0.055 - 0.08, 0.7), (0.035, yc - 0.055, bz - 0.08), 2, bevel=0.004), 0.7,
            -0.22 / (bz - 0.08 - 0.7))                                                     # the brace


def post_stake(bz):
    fs = box((-0.014, 0.06, -0.1), (0.014, 0.088, bz - 0.025))
    uv_box(fs, 0.5)
    slot(fs, STEEL_I)
    plank((-0.07, -0.25, bz - 0.025), (0.07, 0.25, bz), 1)                                 # the plank under the box
    fs = box((-0.012, 0.088, bz - 0.12), (0.012, 0.094, bz - 0.025))                        # strap up to the plank
    slot(fs, STEEL_I)
    fs = shear_y(box((-0.011, 0.055, 0.82), (0.011, 0.06, bz - 0.025)), 0.82, -0.2 / (bz - 0.025 - 0.82))
    uv_box(fs, 0.5)
    slot(fs, STEEL_I)                                                                       # a diagonal strap


POSTS = {"PIPE": (post_pipe, "MailboxGalvRust"), "TIMBER": (post_timber, "MailboxBlack"),
         "STAKE": (post_stake, "MailboxGalv")}


def child(name, parent, at, mats, tag):
    ob = finish(name, material=mats)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.location = at
    ob["mailbox_part"] = tag
    return ob


def build(key, label, _desc, root_name, bz):
    global rng
    fn, box_mat = POSTS[key]
    mats = [fg.MAT_WOOD, box_mat, "MailboxRustSteel", "MailboxFlag"]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.3
    bpy.context.scene.collection.objects.link(root)
    root["mailbox_style"] = key
    rng = random.Random(5)
    begin(); fn(bz)
    child(root_name + "Post", root, (0, 0, 0), mats, "post")
    begin(); box_shell()
    bx = child(root_name + "Box", root, (0, 0, bz), mats, "box")
    begin(); door()
    child(root_name + "Door", bx, mg.HINGE, mats, "door")
    begin(); flag()
    child(root_name + "Flag", bx, mg.FLAG_PIVOT, mats, "flag")
    return root


mailbox_tex.make_all(TEX, mg.CHARS, mg.COLS, mg.ROWS)
roots = []
for st in mg.STYLES:
    roots.append(build(*st))
for ob in bpy.data.objects:
    if ob.type == "MESH":
        print(ob.name, "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", OUT)

if "render" in sys.argv:                      # numbered like a placed one would be (props/mailbox.py does the same)
    mat = bpy.data.materials.new("C_mailbox_digits")
    mat.use_nodes = True
    tx = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(os.path.join(TEX, mg.ATLAS))
    mat.node_tree.links.new(tx.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    LABELS = ("C1", "C12", "C20")
    for i, root in enumerate(roots):
        root.location.x = i * 0.9
        bx = next(c for c in root.children if c.get("mailbox_part") == "box")
        dr = next(c for c in bx.children if c.get("mailbox_part") == "door")
        for parent, data in ((bx, mg.side_stickers(LABELS[i])), (dr, mg.door_stickers(LABELS[i]))):
            me = bpy.data.meshes.new("Number")
            v, f, uv = data
            me.from_pydata(v, [], f)
            lay = me.uv_layers.new()
            for k, l in enumerate(me.loops):
                lay.data[k].uv = uv[l.vertex_index]
            me.materials.append(mat)
            ob = bpy.data.objects.new("Number", me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = parent
    import pkg_props as pp
    pp.render([("mailbox.png", (-0.6, -2.4, 1.45), (0.9, 0, 1.05), 40),
               ("mailbox_side.png", (2.6, -1.2, 1.4), (0.9, 0, 1.0), 40)], size=(1400, 900))
print("MAILBOX DONE")
