import os, pickle, math
from pathlib import Path
import bpy
from mathutils import Vector
base=Path('work/game').resolve(); out=Path('outputs').resolve()
paths,bones,batches=pickle.loads((base/'tree.pkl').read_bytes())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
def collection(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
asset=collection('Game mesh and skeleton'); guides=collection('Edit these branch splines')
arm=bpy.data.armatures.new('Cedar skeleton'); rig=bpy.data.objects.new('Barouk cedar rig',arm);asset.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for bone in bones:
 eb=arm.edit_bones.new(bone['name']);eb.head=bone['head'];eb.tail=bone['tail'];p=bone['parent']
 if p>=0:
  eb.parent=arm.edit_bones[bones[p]['name']]
  eb.use_connect=(eb.parent.tail-eb.head).length<1e-5
bpy.ops.object.mode_set(mode='OBJECT');arm.display_type='STICK';meshes=[]
for g,(b,name) in enumerate(zip(batches,['Bark','Needle sprays'])):
 f=b['f'];mesh=bpy.data.meshes.new(name);mesh.from_pydata(b['p'],[],list(zip(f[::3],f[1::3],f[2::3])));mesh.update()
 ob=bpy.data.objects.new(name,mesh);asset.objects.link(ob);ob.parent=rig;meshes.append(ob)
 mat=bpy.data.materials.new(name);mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.92
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(base/(['Cedar bark.png','Cedar spray.png'][g])));tex.image.pack();nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 if g:
  trim=nt.nodes.new('ShaderNodeMath');trim.operation='GREATER_THAN';trim.inputs[1].default_value=.42;nt.links.new(tex.outputs['Alpha'],trim.inputs[0]);nt.links.new(trim.outputs[0],bs.inputs['Alpha'])
 mat.use_backface_culling=False;mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='Cedar UV');uv.data.foreach_set('uv',[z for l in mesh.loops for z in (b['uv'][l.vertex_index][0],1-b['uv'][l.vertex_index][1])])
 for poly in mesh.polygons:poly.use_smooth=True
 mesh.normals_split_custom_set_from_vertices(b['n'])
 groups=[ob.vertex_groups.new(name=bn['name']) for bn in bones]
 for k,(js,ws) in enumerate(zip(b['j'],b['w'])):
  weights={}
  for j,w in zip(js,ws):
   if w:weights[j]=weights.get(j,0)+w
  for j,w in weights.items():groups[j].add([k],w,'REPLACE')
 ob.modifiers.new('Weighted cedar skin','ARMATURE').object=rig
# Export the weighted rest mesh before adding Blender-specific spline controls.
bpy.ops.object.select_all(action='DESELECT')
for ob in [rig]+meshes:ob.select_set(True)
# Drive contiguous bone chains from open, editable poly splines.
for path in paths:
 cu=bpy.data.curves.new(path['name'],'CURVE');cu.dimensions='3D';s=cu.splines.new('POLY');s.points.add(len(path['points'])-1)
 for cp,xyz in zip(s.points,path['points']):cp.co=(*xyz,1)
 guide=bpy.data.objects.new(path['name']+' • spline',cu);guides.objects.link(guide);guide.show_in_front=True;guide.hide_render=True
 p=path['parent']
 if p>=0:
  guide.parent=rig;guide.parent_type='BONE';guide.parent_bone=bones[p]['name']
  # Bone parenting uses the tail as its origin.
  parent_matrix=arm.bones[bones[p]['name']].matrix_local.copy()
  parent_matrix.translation=arm.bones[bones[p]['name']].tail_local
  guide.matrix_parent_inverse=parent_matrix.inverted()
 con=rig.pose.bones[bones[path['bones'][-1]]['name']].constraints.new('SPLINE_IK');con.target=guide;con.chain_count=len(path['bones']);con.use_curve_radius=False;con.y_scale_mode='BONE_ORIGINAL';con.xz_scale_mode='NONE'
bpy.ops.object.select_all(action='DESELECT');first=guides.objects[0];first.select_set(True);bpy.context.view_layer.objects.active=first
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.region_3d.view_distance=23;sp.region_3d.view_location=(0,0,5);sp.region_3d.view_rotation=Vector((.12,1,-.12)).to_track_quat('-Z','Y');sp.region_3d.view_perspective='ORTHO';sp.shading.color_type='TEXTURE';sp.shading.type='MATERIAL'
bpy.context.view_layer.update()
for ob in meshes:
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());delta=max((v.co-ob.data.vertices[v.index].co).length for v in ev.data.vertices);print('REST ERROR',ob.name,delta,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Barouk-Cedar-Editable.blend'))
