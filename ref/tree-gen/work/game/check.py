from pathlib import Path
import numpy as np, struct,json,io
from PIL import Image
p=Path('outputs/Barouk-Cedar-Game.glb');b=p.read_bytes()
header=struct.unpack_from('<4sIIII',b);assert header[:3]==(b'glTF',2,len(b))
n=header[3];doc=json.loads(b[20:20+n]);raw=b[28+n:]
def view(i):
 a=doc['bufferViews'][i];return raw[a['byteOffset']:a['byteOffset']+a['byteLength']]
def vals(i):
 a=doc['accessors'][i];return np.frombuffer(view(a['bufferView']),dtype={5126:'<f4',5123:'<u2'}[a['componentType']]).reshape(a['count'],-1)
trans={}
def traverse(i,pos):
 node=doc['nodes'][i];pos=pos+node.get('translation',[0,0,0]);trans[i]=pos
 for child in node.get('children',[]):traverse(child,pos)
traverse(0,np.zeros(3))
skin=doc['skins'][0]; inv=vals(skin['inverseBindMatrices']).reshape(-1,4,4);assert np.allclose(inv[:,3,:3],-np.array([trans[j] for j in skin['joints']]),atol=1e-5)
for pr in doc['meshes'][0]['primitives']:
 a=pr['attributes'];pos=vals(a['POSITION']);weights=vals(a['WEIGHTS_0']);joints=vals(a['JOINTS_0'])
 assert joints.max()<len(inv) and np.allclose(weights.sum(1),1) and vals(pr['indices']).max()<len(pos)
 assert np.allclose(np.linalg.norm(vals(a['NORMAL']),axis=1),1)
for a in doc['images']:Image.open(io.BytesIO(view(a['bufferView']))).verify()
assert doc['materials'][1]['alphaMode']=='MASK'
print('Skin bind transforms, weights, indices, normals and packed textures passed;',len(b),'bytes')
