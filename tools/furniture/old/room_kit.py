"""Small mesh kit for the code-built old room pieces (beds, cupboards, kitchen units, boxes...), glTF-safe.

Every piece is a bmesh built from boxes, cylinders and soft shapes, then given UVs by a box projection in metres
(scaled per material, the wood grain along a chosen axis), so the materials are plain Principled BSDF + image
textures: what the game's glTF export carries. Used by room_pieces.py / kitchen_pieces.py / appliance_dirt.py,
make_room_set.py (saves them as the interior catalog's assets) and per-house scripts (tools/scenes/west/). Runs inside
Blender (live or background). The shared materials the pieces use (OldWornWood, DarkSteel, GalvSteel, GarageCardboard,
C_*) come from the file when it has them, else are made here from the add-on's own pictures (an empty file).
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ADDON = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                                      "cs_environment_elements"))
OLD_TEX = os.path.join(ADDON, "interior", "assets", "old", "textures")
PROPS_TEX = os.path.join(ADDON, "props", "assets", "playground", "textures")
TAG = "cs_interior"            # custom property on every object a house script makes (its run id): reruns replace them

X, Y, Z = 0, 1, 2


class Piece:
    """One mesh under construction. Parts carry a material (by name) and a grain axis for the UV projection."""

    def __init__(self, seed=0):
        self.bm = bmesh.new()
        self.grain = self.bm.faces.layers.int.new("grain")
        self.mats = []
        self.rng = random.Random(seed)

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _tag(self, faces, mat, grain, smooth=False):
        mi = self._mi(mat)
        for f in faces:
            f.material_index = mi
            f[self.grain] = grain
            f.smooth = smooth

    # ------------------------------------------------------------------ shapes
    def box(self, lo, hi, mat, grain=X, bevel=0.0, segs=1, smooth=False):
        """Axis-aligned box from corner lo to corner hi (metres), optional bevelled edges."""
        lo, hi = Vector(lo), Vector(hi)
        size = hi - lo
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(self.bm, vec=size, verts=verts)
        bmesh.ops.translate(self.bm, vec=(lo + hi) / 2, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        if bevel > 0:
            edges = list({e for v in verts for e in v.link_edges})
            out = bmesh.ops.bevel(self.bm, geom=edges, offset=min(bevel, min(size) * 0.45), segments=segs,
                                  affect="EDGES", profile=0.5, clamp_overlap=True)
            faces = list({f for v in out["verts"] for f in v.link_faces} | {f for f in faces if f.is_valid})
        self._tag(faces, mat, grain, smooth)
        return faces

    def quad_box(self, corners, mat, grain=X):
        """A box from 8 corners (bottom 4 counter-clockwise, then top 4): braces, tapered legs."""
        vs = [self.bm.verts.new(c) for c in corners]
        idx = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        faces = [self.bm.faces.new([vs[i] for i in q]) for q in idx]
        self._tag(faces, mat, grain)
        return faces

    def cyl(self, p0, p1, r0, mat, r1=None, segs=12, caps=True, smooth=True, grain=Z):
        """A cylinder / cone from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        r1 = r0 if r1 is None else r1
        axis = (p1 - p0).normalized()
        q = axis.to_track_quat("Z", "Y")
        rings = []
        for p, r in ((p0, r0), (p1, r1)):
            rings.append([self.bm.verts.new(p + q @ Vector((r * math.cos(a), r * math.sin(a), 0)))
                          for a in (2 * math.pi * i / segs for i in range(segs))])
        faces = [self.bm.faces.new((rings[0][i], rings[0][(i + 1) % segs], rings[1][(i + 1) % segs], rings[1][i]))
                 for i in range(segs)]
        self._tag(faces, mat, grain, smooth)
        if caps:
            cf = [self.bm.faces.new(list(reversed(rings[0]))), self.bm.faces.new(rings[1])]
            self._tag(cf, mat, grain, False)
            faces += cf
        return faces

    def sphere(self, c, r, mat, segs=10, rings=6, scale=(1, 1, 1)):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=r)
        bmesh.ops.scale(self.bm, vec=scale, verts=res["verts"])
        bmesh.ops.translate(self.bm, vec=Vector(c), verts=res["verts"])
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag(faces, mat, Z, True)
        return faces

    def lathe(self, profile, mat, c=(0, 0, 0), segs=16, smooth=True, close=(True, True)):
        """A turned part: profile [(radius, z), ...] bottom to top revolved round the vertical through c. A radius of
        0 is a pole; an open end with radius > 0 gets a flat cap if `close` says so."""
        c = Vector(c)
        rings = []
        for r, z in profile:
            if r <= 1e-7:
                rings.append([self.bm.verts.new(c + Vector((0, 0, z)))])
            else:
                rings.append([self.bm.verts.new(c + Vector((r * math.cos(a), r * math.sin(a), z)))
                              for a in (2 * math.pi * i / segs for i in range(segs))])
        faces = []
        for lo, hi in zip(rings, rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                if len(lo) == 1 and len(hi) == 1:
                    continue
                if len(lo) == 1:
                    faces.append(self.bm.faces.new((lo[0], hi[i], hi[j])[::-1]))
                elif len(hi) == 1:
                    faces.append(self.bm.faces.new((lo[i], lo[j], hi[0])))
                else:
                    faces.append(self.bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        self._tag(faces, mat, Z, smooth)
        caps = [self.bm.faces.new(list(reversed(rings[0])))] if close[0] and len(rings[0]) > 1 else []
        caps += [self.bm.faces.new(rings[-1])] if close[1] and len(rings[-1]) > 1 else []
        self._tag(caps, mat, Z, False)
        return faces + caps

    def tube(self, pts, radii, mat, segs=12, caps=(True, True), smooth=True, grain=Z):
        """A round tube swept along the points (a spout, a bent arm), radius per point; parallel-transport frames so
        it never twists."""
        pts = [Vector(p) for p in pts]
        n = len(pts)
        tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
        nor = (ref - tans[0] * tans[0].dot(ref)).normalized()
        rings = []
        for p, t, r in zip(pts, tans, radii):
            nor = (nor - t * t.dot(nor)).normalized()
            bi = t.cross(nor)
            rings.append([self.bm.verts.new(p + r * (math.cos(a) * nor + math.sin(a) * bi))
                          for a in (2 * math.pi * i / segs for i in range(segs))])
        faces = [self.bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
                 for a, b in zip(rings, rings[1:]) for i in range(segs)]
        self._tag(faces, mat, grain, smooth)
        cf = ([self.bm.faces.new(list(reversed(rings[0])))] if caps[0] else []) + \
             ([self.bm.faces.new(rings[-1])] if caps[1] else [])
        self._tag(cf, mat, grain, False)
        return faces + cf

    def cushion(self, c, size, mat, nx=8, ny=6, puff=1.0, sag=0.0, grain=X):
        """A pillow / cushion: two puffed grids sewn at the rim. size = (x, y, thickness)."""
        sx, sy, sz = size
        top, bot = {}, {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                u, v = 2 * i / nx - 1, 2 * j / ny - 1
                f = max(0.0, (1 - abs(u) ** 3) * (1 - abs(v) ** 3)) ** 0.5 * puff
                x = c[0] + u * sx / 2 * (1 - 0.06 * (1 - v * v))       # waisted sides, like a stuffed pillow
                y = c[1] + v * sy / 2 * (1 - 0.06 * (1 - u * u))
                zt = c[2] + sz / 2 * f - sag * (1 - u * u) * (1 - v * v) * sz
                zb = c[2] - sz / 2 * f
                rim = i in (0, nx) or j in (0, ny)
                vt = self.bm.verts.new((x, y, c[2] if rim else zt))
                top[i, j] = vt
                bot[i, j] = vt if rim else self.bm.verts.new((x, y, zb))
        faces = []
        for i in range(nx):
            for j in range(ny):
                faces.append(self.bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1])))
                faces.append(self.bm.faces.new((bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j], bot[i, j])))
        self._tag(faces, mat, grain, True)
        return faces

    def sheet(self, pts_grid, mat, grain=X, smooth=True):
        """A cloth sheet from a grid of points [[(x, y, z), ...], ...] (rows x cols)."""
        vs = [[self.bm.verts.new(p) for p in row] for row in pts_grid]
        faces = []
        for r in range(len(vs) - 1):
            for k in range(len(vs[0]) - 1):
                faces.append(self.bm.faces.new((vs[r][k], vs[r][k + 1], vs[r + 1][k + 1], vs[r + 1][k])))
        self._tag(faces, mat, grain, smooth)
        return faces

    def transform(self, faces, matrix):
        verts = list({v for f in faces for v in f.verts})
        bmesh.ops.transform(self.bm, matrix=matrix, verts=verts)

    # ------------------------------------------------------------------ finish
    def mesh(self, name, uv_scale=None, uv_mode=None):
        """The bmesh as a Mesh with materials and a box-projected UV map (metres x the material's tiles per metre).
        uv_mode {material: callable(co, normal, grain) -> (u, v)} overrides the projection for a material."""
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid])
        bm.normal_update()
        uv = bm.loops.layers.uv.new("UVMap")
        offs = {m: (self.rng.random() * 3, self.rng.random() * 3) for m in self.mats}
        for f in bm.faces:
            mat = self.mats[f.material_index]
            k = (uv_scale or {}).get(mat, 1.0)
            n = f.normal
            a = max(range(3), key=lambda i: abs(n[i]))
            p, q = [i for i in range(3) if i != a]
            if f[self.grain] == q:          # U (the texture's grain) along the part's grain
                p, q = q, p
            for lp in f.loops:
                co = lp.vert.co
                if uv_mode and mat in uv_mode:
                    lp[uv].uv = uv_mode[mat](co, n, f[self.grain])
                else:
                    lp[uv].uv = (co[p] * k + offs[mat][0], co[q] * k + offs[mat][1])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m if isinstance(m, bpy.types.Material) else material(m))
        return me


def obj(me, name, coll, location=(0, 0, 0), rot_z=0.0, tag="", parent=None):
    """A new object for `me`, named <name> (Blender adds .001 only if taken), tagged for reruns."""
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = location
    ob.rotation_euler = (0, 0, rot_z)
    if parent is not None:
        ob.parent = parent
    if tag:
        ob[TAG] = tag
    return ob


# ---------------------------------------------------------------------------- materials

def _bsdf(m):
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf


def flat(name, rgb, rough=0.6, metal=0.0):
    """A plain colour material (made once, reused by name)."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        nt, b = _bsdf(m)
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*rgb, 1.0)
    return m


def image(path, non_color=False):
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is None or os.path.normcase(bpy.path.abspath(img.filepath)) != os.path.normcase(path):
        img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def textured(name, diff, rough=None, nor=None, rough_value=0.7, tint=None):
    """A Principled material from image files (absolute paths): base colour [x tint], roughness, normal (GL)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt, b = _bsdf(m)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = image(diff)
    t.location = (-600, 300)
    col = t.outputs["Color"]
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(col, mix.inputs[6])
        col = mix.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough_value
    if rough:
        r = nt.nodes.new("ShaderNodeTexImage")
        r.image = image(rough, True)
        r.location = (-600, 0)
        nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    if nor:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = image(nor, True)
        n.location = (-600, -300)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (-300, -300)
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (0.6, 0.55, 0.5, 1.0)
    return m


def _fallback(name):
    o, p = (lambda f: os.path.join(OLD_TEX, f)), (lambda f: os.path.join(PROPS_TEX, f))
    if name == "OldWornWood":
        return textured(name, o("wood_table_worn_diff_dark_2k.jpg"), o("wood_table_worn_rough_varnish_2k.jpg"),
                        o("wood_table_worn_nor_gl_2k.jpg"))
    if name in ("DarkSteel", "GalvSteel"):
        stem = "peeled_dark_rust" if name == "DarkSteel" else "galv_worn"
        rough = "peeled_rust" if name == "DarkSteel" else "galv_worn"
        m = textured(name, p(stem + "_diff_1k.png"), p(rough + "_rough_1k.png"), p(rough + "_nor_gl_1k.png"))
        _bsdf(m)[1].inputs["Metallic"].default_value = 0.6 if name == "DarkSteel" else 0.85
        return m
    if name == "GarageCardboard":
        return flat(name, (0.4, 0.29, 0.17), 0.92)
    if name.startswith("C_"):
        from cs_environment_elements.core import neighborhood_materials as nm
        return nm.ensure(name)
    raise KeyError("material %s: not in the file and no fallback" % name)


def material(name):
    """A shared material by name: the file's own, else made (_fallback)."""
    return bpy.data.materials.get(name) or _fallback(name)


# ---------------------------------------------------------------------------- generated textures

def save_rgb(arr, path, quality=90):
    """Write an (h, w, 3) float array 0..1 (sRGB) as a picture through Blender (no PIL in its Python)."""
    h, w, _ = arr.shape
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is not None:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(px[::-1].ravel())         # Blender rows go bottom-up
    img.filepath_raw = path
    img.file_format = "JPEG" if path.lower().endswith(".jpg") else "PNG"
    sc = bpy.context.scene.render.image_settings
    old_q = sc.quality
    sc.quality = quality
    img.save()
    sc.quality = old_q
    bpy.data.images.remove(img)
    return path


def noise2(h, w, cells, rng, octaves=3):
    """Smooth value noise 0..1, tileable."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((c, c)).astype(np.float32)
        yi = np.linspace(0, c, h, endpoint=False)
        xi = np.linspace(0, c, w, endpoint=False)
        y0, x0 = yi.astype(int), xi.astype(int)
        fy, fx = (yi - y0)[:, None], (xi - x0)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[y0 % c][:, x0 % c]
        b = g[y0 % c][:, (x0 + 1) % c]
        cc = g[(y0 + 1) % c][:, x0 % c]
        d = g[(y0 + 1) % c][:, (x0 + 1) % c]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (cc * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= 0.5
    return out / tot


def weave(h, w, period=6):
    y, x = np.mgrid[0:h, 0:w]
    return (0.5 + 0.25 * np.sin(x * 2 * np.pi / period) * np.sin(y * 2 * np.pi / period)).astype(np.float32)
