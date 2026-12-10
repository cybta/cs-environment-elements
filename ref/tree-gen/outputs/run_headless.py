# Headless runner: blender -b --python run_headless.py
# Runs Build-Cedar-in-Blender-4.5.py without the UI, saves a .blend and renders a preview.
import bpy, math
from pathlib import Path
from mathutils import Vector

here = Path(__file__).resolve().parent
src = (here / 'Build-Cedar-in-Blender-4.5.py').read_text()
# No window in background mode: build into the current scene instead of a new one.
src = src.replace("sc=bpy.data.scenes.new('Barouk cedar')\nbpy.context.window.scene=sc",
                  "sc=bpy.context.scene;sc.name='Barouk cedar'")
src = src.replace("for area in bpy.context.screen.areas:", "for area in (bpy.context.screen.areas if bpy.context.screen else []):")
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
exec(compile(src, str(here / 'Build-Cedar-in-Blender-4.5.py'), 'exec'), {'__file__': str(here / 'Build-Cedar-in-Blender-4.5.py')})

sc = bpy.context.scene
# Ground, sun, camera for the preview render.
bpy.ops.mesh.primitive_plane_add(size=60)
ground = bpy.context.active_object; ground.name = 'Ground'
gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.32, .27, .2, 1)
ground.data.materials.append(gm)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 4; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(sun)
world = sc.world or bpy.data.worlds.new('World'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.55, .7, .9, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .8
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); sc.collection.objects.link(cam)
cam.location = (2, -24, 6)
cam.rotation_euler = (Vector((0, 0, 5.2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 40
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
sc.render.filepath = str(here / 'Barouk-Cedar-preview.png')

bpy.ops.wm.save_as_mainfile(filepath=str(here / 'Barouk-Cedar.blend'))
bpy.ops.render.render(write_still=True)
print('DONE')
