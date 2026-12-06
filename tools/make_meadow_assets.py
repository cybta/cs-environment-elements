"""Meadow plants for Nature > Bushes > Meadow (nature/meadow.py; user, 2026-12-06: the Poly Haven grass_medium_02,
shrub_03 and moss_01, "can we use them in the plugin nature grass?"). CC0 models from polyhaven.com, downloaded as the
1K .blend zips. This takes the single pieces out of them (not the Geometry Nodes scatter demos: 1M and 245K
triangles) and writes what the plugin ships:

  nature/assets/meadow.blend   one mesh per piece, base at the origin, no material (the plugin gives it one):
      meadow_grass_a..e        a grass tuft, light: decimated to RATIO (the default piece)
      meadow_grass_a..e_hd     the same, Poly Haven's full mesh (High Detail)
      meadow_shrub_a..d        a shrub, Poly Haven's LOD1 (light) / _hd their LOD0
      meadow_moss_a..l         a moss strand (1-4 cm), their LOD2 (light) / _hd their LOD0
  nature/assets/meadow.json    per piece: triangles, height, width (the panel's estimate)
  nature/textures/meadow/      <plant>_diff.png (colour + the alpha map in its alpha: glTF wants them in one picture),
                               <plant>_nor.png (OpenGL normal map, as Godot and glTF expect), grass_dry_diff.png

    blender -b --factory-startup --python tools/make_meadow_assets.py -- "<folder with the three *_1k.blend.zip>"
"""

import json
import os
import sys
import tempfile
import zipfile

import bpy
import numpy as np
from mathutils import Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NATURE = os.path.join(ROOT, "cs_environment_elements", "nature")
ASSETS = os.path.join(NATURE, "assets")
TEX = os.path.join(NATURE, "textures", "meadow")
RATIO = 0.3                 # grass, light: share of Poly Haven's triangles kept

# plant: (Poly Haven name, [(our letter, light object, high-detail object)])
GRASS = [(c, f"grass_medium_02_{c}_geo", f"grass_medium_02_{c}_geo") for c in "abcde"]
SHRUB = [(c, f"shrub_03_{c}_LOD1", f"shrub_03_{c}_LOD0") for c in "abcd"]
MOSS = [(chr(97 + i), f"moss_01_{k}_LOD2", f"moss_01_{k}_LOD0")
        for i, k in enumerate(list("abcdefghij") + ["tall_a", "tall_b"])]
PLANTS = {"grass": ("grass_medium_02", GRASS), "shrub": ("shrub_03", SHRUB), "moss": ("moss_01", MOSS)}


def unzip(folder, ph):
    out = tempfile.mkdtemp(prefix="meadow_")
    z = os.path.join(folder, f"{ph}_1k.blend.zip")
    with zipfile.ZipFile(z) as f:
        f.extractall(out)
    return out


def pixels(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"           # the stored values, not linearised
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    w, h = img.size
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4), w, h


def save_png(path, rgba, w, h):
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def textures(src, plant, ph):
    t = os.path.join(src, "textures")
    alpha, w, h = pixels(os.path.join(t, f"{ph}_alpha_1k.png"))
    diffs = [("diff", f"{ph}_diff_1k.jpg")]
    if plant == "grass":
        diffs.append(("dry_diff", f"{ph}_dry_diff_1k.png"))
    for ours, theirs in diffs:
        c, _, _ = pixels(os.path.join(t, theirs))
        c[..., 3] = alpha[..., 0]
        save_png(os.path.join(TEX, f"{plant}_{ours}.png"), c, w, h)
    n, _, _ = pixels(os.path.join(t, f"{ph}_nor_gl_1k.exr"))
    n[..., 3] = 1.0
    save_png(os.path.join(TEX, f"{plant}_nor.png"), n, w, h)


def piece(ob, name, ratio=None):
    """A copy of ob's mesh (its modifiers off), base at the origin, triangulated, one UV map, no materials."""
    me = ob.data.copy()
    me.name = name
    loc = ob.matrix_world.to_translation()
    me.transform(Matrix.Translation(-loc) @ ob.matrix_world)
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[1])
    if me.uv_layers:
        me.uv_layers[0].name = "UVMap"
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    me.materials.clear()
    tmp = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(tmp)
    if ratio:
        d = tmp.modifiers.new("dec", "DECIMATE")
        d.ratio = ratio
        d.use_collapse_triangulate = True
    tmp.modifiers.new("tri", "TRIANGULATE")
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)
    out.name = name
    out.use_fake_user = True
    return out


def main():
    folder = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(TEX, exist_ok=True)
    info = {}
    for plant, (ph, parts) in PLANTS.items():
        src = unzip(folder, ph)
        textures(src, plant, ph)
        path = os.path.join(src, f"{ph}_1k.blend")
        want = sorted({n for _, a, b in parts for n in (a, b)})
        with bpy.data.libraries.load(path, link=False) as (s, d):
            d.objects = [n for n in s.objects if n in want]
        obs = {o.name: o for o in d.objects if o}
        for letter, light, high in parts:
            for suffix, obname, ratio in (("", light, RATIO if plant == "grass" else None), ("_hd", high, None)):
                me = piece(obs[obname], f"meadow_{plant}_{letter}{suffix}", ratio)
                xs = [v.co.x for v in me.vertices]
                ys = [v.co.y for v in me.vertices]
                info[me.name] = {"tris": len(me.polygons), "height": round(max(v.co.z for v in me.vertices), 4),
                                 "width": round(max(max(xs) - min(xs), max(ys) - min(ys)), 4)}
        for o in obs.values():
            bpy.data.objects.remove(o)
    keep = {n for n in info}
    for me in list(bpy.data.meshes):
        if me.name not in keep:
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for i in list(bpy.data.images):
        bpy.data.images.remove(i)
    bpy.data.orphans_purge(do_recursive=True)
    with open(os.path.join(ASSETS, "meadow.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
    bpy.data.libraries.write(os.path.join(ASSETS, "meadow.blend"), {bpy.data.meshes[n] for n in keep},
                             fake_user=True, compress=True)
    for n, v in sorted(info.items()):
        print("PIECE", n, v)


main()
