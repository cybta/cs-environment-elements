"""The dog house (user, 2026-12-01: "can we model this dog house we can get inspired by the kids house"): Props > New >
Garden & Yard. Built with the kids house's kit (kids_house/kit.py, gen_textures.py) from dog_house/: its own 1024 px
trim sheet (assets/garden/textures/dog-house_*); the geraniums and the glass are the kids house's materials.

  DogHouse      empty (the root: LODs need one) with
                  House     everything fixed, one mesh: C_dog_house_trim / C_kids_house_glass
                  Flowers   the window boxes' leaf and flower cards (C_kids_house_cutout), up to LOD2
                  Far       stand-in from LOD2 on

Origin: the ground, middle of the cabin; front to -Y. Saves props/assets/garden/dog_house.blend.
    blender -b --factory-startup --python build_dog_house.py      (-- render: previews into render/ too)
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "dog_house"), os.path.join(HERE, "kids_house")]   # dog_house's layout first
import pkg_props as pp   # noqa: E402
import dog_house         # noqa: E402
import dog_textures      # noqa: E402
import kit               # noqa: E402

TEX = os.path.join(pp.ASSETS, "garden", "textures")
dog_textures.run(TEX)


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
t = lambda n: os.path.join(TEX, n)
mats = {kit.MAT_TRIM: kit.mat_textured("C_dog_house_trim", t("dog-house_diff.jpg"), t("dog-house_nor.png"), .75),
        kit.MAT_CUT: kit.mat_textured("C_kids_house_cutout", t("kids-house_decal.png"), None, .80, True, True),
        kit.MAT_GLASS: kit.mat_plain("C_kids_house_glass", (96, 84, 78), .08, .38)}
mats[kit.MAT_GLASS].use_backface_culling = False

root = bpy.data.objects.new("DogHouse", None)
root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.3
coll.objects.link(root)
house, cards = dog_house.meshes()
part(house.build("House", coll, mats), "House", root, lod_keep=True, lod_to=1)
part(cards.build("Flowers", coll, mats), "Flowers", root, lod_keep=True, lod_to=2, lod_cutout=True)
part(dog_house.far().build("Far", coll, mats), "Far", root, lod_keep=True, lod_from=2)
pp.save(os.path.join(pp.ASSETS, "garden", "dog_house.blend"))
if "render" in sys.argv:
    far = bpy.data.objects["Far"]
    pp.render([("dog_house.png", (-1.9, -3.4, 1.35), (0, -.1, .68), 42),
               ("dog_house_front.png", (.5, -2.6, .75), (.1, -.4, .62), 42),
               ("dog_house_back.png", (2.4, 2.6, 1.9), (0, 0, .6), 40)], size=(1200, 800))
    bpy.data.objects["House"].hide_render, far.hide_render = True, False
    for name in ("dog_house_far.png",):
        cam = bpy.context.scene.camera
        cam.location, bpy.data.objects["CamTarget"].location = (-1.9, -3.4, 1.35), (0, -.1, .68)
        cam.data.lens = 42
        bpy.context.scene.render.filepath = os.path.join(HERE, "render", name)
        bpy.ops.render.render(write_still=True)
print("DOG HOUSE DONE")
