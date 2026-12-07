"""Shared by the old plank outbuildings (build_outhouse.py, build_dog_house_old.py). Load with exec() after
bentwood_lib.py, playground_lib.py and plank_lib.py, with `fg` (fence_geom), `rng`, WOOD_I defined.

  shear(fs, y0, k) / shear_x(fs, z0, k)   tilt parts built level (roof slope, a diagonal brace)
  clip(fs, top)                           push every vertex under top(co) (gable / roof line)
  rot_y(fs, pivot, angle)                 turn parts about a Y axis (gable roof boards)
  trim(lo, hi, grain)                     a plank in the trim slot (TRIM_I)
  corrugated(x0, x1, y0, y1, zf, slot)    a galvanised sheet, ribs along Y, lying on z = zf(y)
  stained_sheet(name, dark, light)        the fence plank sheet re-toned (same layout: plank() UVs fit), half size
  ensure_material                         + GalvRoof (the cottages' corrugated sheet), PaperWhite, StepConcrete,
                                          STAINS (the stained sheets), fence_geom's weathered planks
"""
import os, math
import numpy as np
import bpy
from mathutils import Vector

_PKG = os.path.normpath(os.path.join(os.path.dirname(fg.TEX_PATH), "..", "..", ".."))
GALV_DIR = os.path.join(_PKG, "core", "assets", "neighborhood")
GARDEN_TEX = os.path.join(_PKG, "props", "assets", "garden", "textures")
TRIM_I = 1
STAINS = {"OuthouseStain": "outhouse_stain.png", "OuthouseTrim": "outhouse_trim.png"}   # material: its sheet

SIMPLE_MATERIALS.update({
    "PaperWhite": ((0.86, 0.85, 0.8), 0.9, 0.0, None, 0),
    "StepConcrete": ((0.26, 0.255, 0.24), 0.92, 0.0, None, 0),
    "PitDark": ((0.02, 0.018, 0.015), 1.0, 0.0, None, 0),
})


def _verts(fs):
    return {v for f in fs for v in f.verts}


def shear(fs, y0, k):
    for v in _verts(fs):
        v.co.z += k * (v.co.y - y0)
    return fs


def shear_x(fs, z0, k):
    for v in _verts(fs):
        v.co.x += k * (v.co.z - z0)
    return fs


def clip(fs, top):
    for v in _verts(fs):
        v.co.z = min(v.co.z, top(v.co))
    return fs


def rot_y(fs, pivot, angle):
    c, s = math.cos(angle), math.sin(angle)
    px, pz = pivot
    for v in _verts(fs):
        x, z = v.co.x - px, v.co.z - pz
        v.co.x, v.co.z = px + c * x + s * z, pz - s * x + c * z
    return fs


def trim(lo, hi, grain=2, bevel=0.003):
    fs = plank(lo, hi, grain, bevel)
    for f in fs:
        f.material_index = TRIM_I
    return fs


def corrugated(x0, x1, y0, y1, zf, slot, pitch=0.076, amp=0.009, thick=0.0015, per=6):
    """Sine-ribbed sheet: crests along Y, its troughs on zf(y); top, underside and the four cut edges."""
    n = max(1, round((x1 - x0) / pitch)) * per
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    tile = pitch * 10                                    # the cottage sheet: ten ribs a picture
    rows = []
    for dz in (0.0, -thick):
        rows.append([[bm.verts.new((x, y, zf(y) + amp * (1 + math.sin(2 * math.pi * (x - x0) / pitch)) + dz))
                      for x in xs] for y in (y0, y1)])
    (ta, tb), (ba, bb) = rows

    def face(vs, uvs):
        f = bm.faces.new(vs)
        f.material_index, f.smooth = slot, True
        for l, uv in zip(f.loops, uvs):
            l[uvl].uv = uv
        return f
    for i in range(n):
        u0, u1 = (xs[i] - x0) / tile, (xs[i + 1] - x0) / tile
        face((ta[i], ta[i + 1], tb[i + 1], tb[i]), ((u0, y0 / tile), (u1, y0 / tile), (u1, y1 / tile), (u0, y1 / tile)))
        face((bb[i], bb[i + 1], ba[i + 1], ba[i]), ((u0, y1 / tile), (u1, y1 / tile), (u1, y0 / tile), (u0, y0 / tile)))
        face((ba[i], ba[i + 1], ta[i + 1], ta[i]), ((u0, 0), (u1, 0), (u1, .01), (u0, .01)))       # front cut edge
        face((tb[i], tb[i + 1], bb[i + 1], bb[i]), ((u0, 0), (u1, 0), (u1, .01), (u0, .01)))       # back cut edge
    face((ta[0], tb[0], bb[0], ba[0]), ((0, 0), (.01, 0), (.01, .01), (0, .01)))
    face((ta[n], ba[n], bb[n], tb[n]), ((0, 0), (.01, 0), (.01, .01), (0, .01)))


def stained_sheet(name, dark, light, grain_dark=None):
    """fence.png re-toned to a wood stain (sRGB tuples), alpha (the gaps) kept, halved to 1292 x 983."""
    path = os.path.join(GARDEN_TEX, name)
    img = bpy.data.images.load(fg.TEX_PATH)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    px = px[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3))
    lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    t = np.clip((lum - 0.2) / 0.55, 0, 1)[..., None]
    c = np.array(dark, np.float32) + (np.array(light, np.float32) - np.array(dark, np.float32)) * t
    if grain_dark:                                     # cracks and knots soak up more stain
        k = np.clip((0.3 - lum) / 0.2, 0, 1)[..., None]
        c = c + (np.array(grain_dark, np.float32) - c) * k * 0.8
    out = np.dstack((np.clip(c, 0, 1), px[..., 3]))
    im = bpy.data.images.new(name, out.shape[1], out.shape[0], alpha=True)
    im.pixels.foreach_set(out.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    bpy.data.images.remove(im)
    print("saved", path)


def _image_mat(name, maps, rough=None):
    mat, bsdf = _new_principled(name)
    N, L = mat.node_tree.nodes, mat.node_tree.links
    for socket, path in maps.items():
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        if socket != "Base Color":
            n.image.colorspace_settings.name = "Non-Color"
        if socket == "Normal":
            nm = N.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.5
            L.new(n.outputs["Color"], nm.inputs["Color"])
            L.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            L.new(n.outputs["Color"], bsdf.inputs[socket])
    if rough is not None:
        bsdf.inputs["Roughness"].default_value = rough
    return mat


_ob_ensure = ensure_material


def ensure_material(name="OldWornWood"):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    if name == fg.MAT_WOOD:
        return fg.wood_material()
    if name == "GalvRoof":
        mat = _image_mat(name, {"Base Color": os.path.join(GALV_DIR, "cottage_roof_diff.jpg"),
                                "Roughness": os.path.join(GALV_DIR, "cottage_roof_rough.jpg"),
                                "Normal": os.path.join(GALV_DIR, "cottage_roof_nor.jpg")})
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.15
        return mat
    if name in STAINS:
        return _image_mat(name, {"Base Color": os.path.join(GARDEN_TEX, STAINS[name])}, 0.8)
    return _ob_ensure(name)
