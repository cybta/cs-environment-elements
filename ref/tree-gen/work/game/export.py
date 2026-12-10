from pathlib import Path
import pickle,struct,json
import numpy as np
base=Path('work/game'); paths,bones,bat=pickle.loads((base/'tree.pkl').read_bytes())
blob=bytearray();views=[];acc=[];images=[]
def view(data):
 i=len(views);views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(data)));blob.extend(data);blob.extend(b'\0'*(-len(blob)%4));return i
def buf(data,typ,dtype,ct,bounds=False):
 a=np.array(data,dtype=dtype); ac=dict(bufferView=view(a.tobytes()),componentType=ct,count=len(a),type=typ)
 if bounds:ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 acc.append(ac);return len(acc)-1
def yup(v):
 v=np.array(v);return v[..., [0,2,1]]*[1,1,-1]
for name in ['Cedar bark','Cedar spray']:
 images.append(dict(name=name,mimeType='image/png',bufferView=view((base/(name+'.png')).read_bytes())))
nodes=[dict(name='Barouk cedar',children=[1,2]),dict(name='Tree mesh',mesh=0,skin=0)]
inverse=[]
for i,b in enumerate(bones):
 pos=yup(b['head']); par=b['parent'];offset=pos-yup(bones[par]['head']) if par>=0 else pos
 nodes.append(dict(name=b['name'],translation=offset.tolist()))
 if par>=0:nodes[par+2].setdefault('children',[]).append(i+2)
 mat=np.eye(4);mat[3,:3]=-pos;inverse.append(mat.ravel())
skin=dict(joints=list(range(2,len(nodes))),skeleton=2,inverseBindMatrices=buf(inverse,'MAT4','<f4',5126))
prim=[]
for m,b in enumerate(bat):
 a={key:buf(data,typ,dtype,ct,key=='POSITION') for key,data,typ,dtype,ct in [
 ('POSITION',yup(b['p']),'VEC3','<f4',5126),('NORMAL',yup(b['n']),'VEC3','<f4',5126),('TEXCOORD_0',b['uv'],'VEC2','<f4',5126),('JOINTS_0',b['j'],'VEC4','<u2',5123),('WEIGHTS_0',b['w'],'VEC4','<f4',5126)]}
 prim.append(dict(attributes=a,indices=buf(b['f'],'SCALAR','<u2',5123),material=m))
mats=[dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=i),metallicFactor=0,roughnessFactor=.92)) for i,n in enumerate(['Fissured bark','Cedar needles'])]
mats[1].update(alphaMode='MASK',alphaCutoff=.42)
doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=[dict(primitives=prim)],skins=[skin],materials=mats,images=images,textures=[dict(source=i,sampler=0) for i in [0,1]],samplers=[dict(magFilter=9729,minFilter=9987)],buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=acc)
j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
dest=Path('outputs/Barouk-Cedar-Game.glb');dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob)
