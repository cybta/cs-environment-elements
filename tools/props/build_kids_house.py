"""The kids garden house (user, 2026-11-30: part of the plugin, Props > New > Garden & Yard). The model was made in the game project (carpentry simulator/ref/3D Models/garden/build); its scripts are copied
in kids_house/ (kit, layout, kids_house, gen_textures = the painter of the textures), and only the
splitting into parts and the far versions (kids_house/far.py) were added here.

  KidsHouse     empty (the root: LODs need one) with
                  House      everything fixed: one mesh, C_kids_house_trim / _cutout (the chalkboard) / _glass
                  Flowers    the window boxes' leaf and flower cards (C_kids_house_cutout, seen from both sides)
                  DoorTop, DoorBottom   the stable door's leaves, origin on the hinge: they open about local Z (minus)
                  Far        stand-in from LOD2 on: flat roof slopes, walls, glass, plain doors
                  FarDetails the same for LOD2 only: frames, rails without balusters, step, flower boxes
                  FarFrames  LOD3 only: flat white window and door frames

Origin: the ground, middle of the cabin; front to -Y. Saves props/assets/garden/kids_house.blend
(textures: assets/garden/textures/kids-house_*). Headless:  blender -b --factory-startup --python build_kids_house.py
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "kids_house")]
import pkg_props as pp   # noqa: E402
import far               # noqa: E402
import kids_house        # noqa: E402
import kit               # noqa: E402

TEX = os.path.join(pp.ASSETS, "garden", "textures")


def root(name, coll):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type, ob.empty_display_size = "PLAIN_AXES", 0.3
    coll.objects.link(ob)
    return ob


def part(ob, name, parent, **props):
    ob.name = ob.data.name = name
    ob.parent = parent
    ob["roomgen_prop_part"] = True
    for k, v in props.items():
        ob[k] = v
    if props.get("lod_from"):                           # a far stand-in: never shown at LOD0
        ob["lod"] = -1
        ob.hide_render = True
    print(name, "tris", kit.tri_count(ob), "materials", [m.name for m in ob.data.materials],
          "size", [round(d, 3) for d in ob.dimensions])
    return ob


coll = bpy.context.scene.collection
t = lambda n: os.path.join(TEX, "kids-house_" + n)
mats = {kit.MAT_TRIM: kit.mat_textured("C_kids_house_trim", t("diff.jpg"), t("nor.png"), .70),
        kit.MAT_CUT: kit.mat_textured("C_kids_house_cutout", t("decal.png"), None, .80, True, True),
        kit.MAT_GLASS: kit.mat_plain("C_kids_house_glass", (96, 84, 78), .08, .38)}
mats[kit.MAT_GLASS].use_backface_culling = False

house = root("KidsHouse", coll)
body, flowers, hinges = kids_house.meshes()
part(body.build("House", coll, mats), "House", house, lod_keep=True, lod_to=1)
part(flowers.build("Flowers", coll, mats), "Flowers", house, lod_keep=True, lod_to=2, lod_cutout=True)
for name, (mesh, origin) in hinges.items():
    part(mesh.build(name, coll, mats, origin), name, house, lod_keep=True, lod_to=1)
part(far.shell().build("Far", coll, mats), "Far", house, lod_keep=True, lod_from=2)
part(far.details().build("FarDetails", coll, mats), "FarDetails", house, lod_keep=True, lod_from=2, lod_to=2)
part(far.frames().build("FarFrames", coll, mats), "FarFrames", house, lod_keep=True, lod_from=3)

pp.save(os.path.join(pp.ASSETS, "garden", "kids_house.blend"))
print("KIDS HOUSE DONE")
