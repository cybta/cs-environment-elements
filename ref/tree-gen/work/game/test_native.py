from pathlib import Path
import bpy
import numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path('outputs/Barouk-Cedar-Editable.blend').resolve()))
s=bpy.context.scene
def coords(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());a=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',a);return a.reshape(-1,3)
g=bpy.data.collections['Edit these branch splines']; assert len(g.objects)==34
objects=[bpy.data.objects[n] for n in ('Bark','Needle sprays')]
for obj in objects:
 orig=np.array([v.co[:] for v in obj.data.vertices]); err=np.linalg.norm(orig-coords(obj),axis=1).max();print('Rest match',obj.name,err,flush=True);assert err<.04
for name in ['Bough 1-1','Leader 1','Trunk']:
 guide=next(ob for ob in g.objects if ob.name.startswith(name+' •'))
 before=[coords(obj) for obj in objects]
 cp=guide.data.splines[0].points[-1]; cp.co.z+=.8
 bpy.context.view_layer.update()
 for obj,orig in zip(objects,before):
  movement=np.linalg.norm(coords(obj)-orig,axis=1);print(name,obj.name,'max movement',movement.max(),'vertices moved',(movement>.025).sum(),flush=True);assert movement.max()>.075
 cp.co.z-=.8;bpy.context.view_layer.update()
for im in bpy.data.images:
 if im.source=='FILE':assert im.packed_file
print('Editable file passed reopen, binding, propagation and packing checks',flush=True)
