"""The garden light: a square bollard, 0.84 m, its light window to -Y (user, 2026-11-30: a prop of its own, Props > New >
Yard Furniture). Modelled in the game project (carpentry simulator/ref/3D Models/garden/build/garden_light.py), copied
as garden_light_geom.py; only the far version is new here.

  GardenLight   empty (the root: LODs need one) with
                  Light      C_garden_light_metal, C_garden_light_glow
                  LightFar   stand-in from LOD2 on: foot, body, glow and cap as plain blocks

Origin: the ground. Saves props/assets/garden/garden_light.blend.
Headless:  blender -b --factory-startup --python build_garden_light.py
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp              # noqa: E402
import garden_light_geom as gl      # noqa: E402


def material(name, srgb, rough, metal=0.0, emit=0.0):
    """emit > 0: a pure glow, black base so daylight does not wash it out."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    col = [((c / 255 + .055) / 1.055) ** 2.4 for c in srgb] + [1]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1) if emit else col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = emit
    m.use_backface_culling = True
    m.diffuse_color = col
    return m


def far(coll, mats):
    v, f = [], []
    z1 = gl.H + gl.GAP + gl.CAP_H

    def ring(h, z):
        v.extend((x * h, y * h, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        return range(len(v) - 4, len(v))

    def sides(a, b):
        f.extend((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]) for i in range(4))

    foot = ring(gl.BASE, gl.BASE_H)
    sides(ring(gl.BASE, 0), foot)
    f.append(tuple(foot))
    top = ring(gl.W, z1)
    sides(ring(gl.W, gl.BASE_H), top)
    v.append((0, 0, z1 + gl.PEAK))
    f.extend((top[i], top[(i + 1) % 4], len(v) - 1) for i in range(4))
    x, a, b, y = gl.W - .023, gl.H - .185, gl.H - .028, -gl.W - .002
    v.extend([(-x, y, a), (x, y, a), (x, y, b), (-x, y, b)])
    f.append(tuple(range(len(v) - 4, len(v))))
    me = bpy.data.meshes.new("LightFar")
    me.from_pydata(v, [], f)
    me.uv_layers.new(name="UVMap")
    for m in mats:
        me.materials.append(m)
    me.polygons[-1].material_index = 1
    ob = bpy.data.objects.new("LightFar", me)
    coll.objects.link(ob)
    return ob


coll = bpy.context.scene.collection
mats = [material("C_garden_light_metal", (98, 98, 100), .48, metal=.25),
        material("C_garden_light_glow", (255, 212, 158), .5, emit=1.0)]
root = bpy.data.objects.new("GardenLight", None)
root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.2
coll.objects.link(root)
near, dist = gl.build(coll, *mats), far(coll, mats)
for ob, name in ((near, "Light"), (dist, "LightFar")):
    ob.name = ob.data.name = name
    ob.parent = root
    ob["roomgen_prop_part"] = ob["lod_keep"] = True
    print(name, "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons), [round(d, 3) for d in ob.dimensions])
near["lod_to"] = 1
dist["lod_from"], dist["lod"] = 2, -1                   # a far stand-in: never shown at LOD0
dist.hide_render = True
pp.save(os.path.join(pp.ASSETS, "garden", "garden_light.blend"))
print("GARDEN LIGHT DONE")
