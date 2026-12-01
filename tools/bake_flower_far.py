"""Pictures of whole flower plants for their far LODs (nature/flower_plants.far): each plant's LOD0 from the front,
evenly lit, see-through background -> tools/sources/flowers/far_<kind>.png; then run tools/make_flower_textures.py and
make_flower_shrub_textures.py.

    blender -b --factory-startup --python tools/bake_flower_far.py
"""

import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import cs_environment_elements as pkg          # noqa: E402

pkg.register()
from cs_environment_elements.nature import flower_plants as fp, flowers          # noqa: E402

SEEDS = {"TULIP_RED": 4, "TULIP_YELLOW": 4, "HIBISCUS": 3, "PETUNIA": 5, "HYDRANGEA_BLUE": 3, "HYDRANGEA_WHITE": 3,
         "HYDRANGEA_PINK": 3, "ROSE": 4, "LAVENDER": 2, "COREOPSIS": 6, "GERANIUM": 3, "MARIGOLD": 5}
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.transparent_max_bounces = 32
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = scene.render.resolution_y = 1024
world = bpy.data.worlds.new("Bake")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.15
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.rotation_euler = (1.5707963, 0, 0)
for kind, seed in SEEDS.items():
    P = flowers.parts([(kind, 0, 0, 0.0, 1.0, seed)], 0)
    me = P.mesh("bake")
    for m in flowers.materials():
        me.materials.append(m)
    me.normals_split_custom_set([tuple(n) for f in P.nors for n in f])
    ob = bpy.data.objects.new("bake", me)
    scene.collection.objects.link(ob)
    S = fp.FAR_SIZE[kind]
    print("BAKE", kind, "half width %.3f top %.3f of %.2f" % (
        max(abs(v.co.x) for v in me.vertices), max(v.co.z for v in me.vertices), S))
    cam.location = (0, -5, S / 2)
    cam.data.ortho_scale = S
    scene.render.filepath = os.path.join(ROOT, "tools", "sources", "flowers", f"far_{kind.lower()}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
