"""Generate the Barouk cedar game GLB in the current folder. Requires NumPy and Pillow."""
from pathlib import Path
import math, json, struct, random, io
import numpy as np
from PIL import Image,ImageDraw
from collections import defaultdict
leaders=[
 [(-.1,0,1.9),(-.8,-.25,2.9),(-2.2,-.55,3.55),(-3.05,-.65,5.25),(-3.4,-.4,6.85),(-4.3,-.25,8.35)],
 [(0,0,2.1),(.85,.1,3.35),(1.2,.2,4.7),(2.65,.3,6.15),(3.1,.45,7.85),(4.15,.5,9.25)],
 [(.15,.16,2.6),(.2,.8,4.1),(-.24,1.4,5.5),(.7,1.6,7.15),(.55,1.8,8.3),(1.3,1.95,9.38)],
 [(.10,.12,2.5),(-.85,1.45,3.9),(-1.3,2.45,5.3),(-2.65,3.1,6.8),(-2.9,3.2,8.2),(-2.1,3.45,9.05)],
 [(.35,-.1,2.9),(.9,-1.2,3.9),(1.6,-2.05,4.5),(2.15,-3.15,5.8),(2.65,-3.55,6.75),(3.45,-4.05,7.25)]]
plans=[
 [(1,186,6.5),(2,145,4.8),(3,204,5.2),(4,160,4.1),(5,192,3.95),(5,30,3.1),(5,75,3.2)],
 [(1,-14,5.8),(2,45,5.0),(3,-7,4.9),(4,20,4.65),(5,-12,4.0),(5,148,3.35),(5,89,3.6)],
 [(2,80,4.8),(3,130,4.2),(4,30,3.8),(5,176,3.9),(5,-37,3.3)],
 [(1,115,4.4),(3,146,4.6),(4,106,4.2),(5,151,3.9),(5,35,3.8)],
 [(2,-74,4.1),(3,-31,4.25),(5,-48,3.6),(5,-140,3.3)]]
rng=random.Random(137); R=rng.uniform
def unit(a): return a/max(np.linalg.norm(a),1e-10)
def image_data(im):
 b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
# Tileable longitudinal fissures with varying width and fine grain.
N=512;y,x=np.mgrid[:N,:N]/N
warp=x+.012*np.sin(2*np.pi*(y*2+x*3))+.006*np.sin(2*np.pi*(y*5-x*4))
furrow=(.5+.5*np.cos(2*np.pi*(warp*19+.23*np.sin(2*np.pi*warp*7))))**7
grain=np.random.default_rng(42).normal(0,5,(N,N))
tone=12*np.sin(2*np.pi*(warp*28+y))+8*np.cos(2*np.pi*(warp*69-y*2))-41*furrow+grain
bark=Image.fromarray(np.uint8(np.clip(np.array([106,87,68])+tone[:,:,None],0,255)))
leaf=Image.new('RGBA',(512,512),(55,78,40,0));pen=ImageDraw.Draw(leaf)
def line(a,b,color,w):pen.line((tuple(a),tuple(b)),fill=(*color,255),width=w)
for k in range(32):
 t=(k+.5)/32; o=np.array([255+9*math.sin(5*t),486-455*t]); sign=(-1)**k
 dest=o+np.array([sign*(22+182*math.sin(math.pi*t)**.65)*R(.75,1.04),-R(32,74)])
 line(o,dest,(91,85,57),3)
 for u in np.linspace(.035,.98,26):
  p=o*(1-u)+dest*u
  for j in range(7):
   a=R(-2.8,-.25); l=R(5,19)*(1-.36*u); tint=R(.68,1.36)
   line(p,p+l*np.array([math.cos(a),math.sin(a)]),tuple(int(tint*n) for n in (71,97,51)),rng.choice((2,3)))
line((255,484),(248,30),(94,90,60),3)
images=[image_data(bark),image_data(leaf)]
# Use a custom needle texture if one sits next to this script (procedural one is still drawn above so the RNG, and thus the tree shape, stays the same).
custom=Path(__file__).resolve().with_name('Cedar-spray.png')
if custom.exists(): images[1]=image_data(Image.open(custom).convert('RGBA'))
paths=[]; bones=[]; batches=[defaultdict(list),defaultdict(list)]
def path(name,coords,radii,parent=-1):
 pts=np.array(coords,float); ids=[]
 for k in range(len(pts)-1):
  ids.append(len(bones)); bones.append(dict(name=f'{name}.{k+1:02}',head=pts[k].tolist(),tail=pts[k+1].tolist(),parent=ids[k-1] if k else parent))
 paths.append(dict(name=name,points=pts.tolist(),bones=ids,parent=parent))
 return pts,ids
def vertex(g,p,n,uv,j,w):
 b=batches[g]; i=len(b['p']);b['p'].append(p);b['n'].append(n);b['uv'].append(uv);b['j'].append(j);b['w'].append(w);return i
def binding(ids,t):
 a=min(int(t),len(ids)-1);f=t-a
 if f<.5: return [ids[max(0,a-1)],ids[a],0,0],[.5-f,.5+f,0,0]
 return [ids[a],ids[min(a+1,len(ids)-1)],0,0],[1.5-f,f-.5,0,0]
def tube(pts,rad,n,bind):
 start=len(batches[0]['p']); dist=0;phase=R(0,6);prev=None
 for k,p in enumerate(pts):
  if k:dist+=np.linalg.norm(p-pts[k-1])
  tangent=unit(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)])
  b=unit(np.cross(tangent,[0,1,.12])) if prev is None else unit(prev-tangent*np.dot(tangent,prev))
  a=np.cross(b,tangent);prev=b
  for h in range(n+1):
   th=2*math.pi*(h%n)/n; normal=math.cos(th)*a+math.sin(th)*b
   vertex(0,p+rad[k]*(1+.045*math.cos(5*th+phase))*normal,normal,(h/n*max(1,round(rad[0]*5)),dist/1.1),*bind(k))
   if k and h:
    q=start+k*(n+1)+h;u=q-n-1;batches[0]['f']+= [u-1,u,q,q-1,u-1,q]
 # Cap exposed ends.
 for k,reverse in [(0,True),(len(pts)-1,False)]:
  ring=start+k*(n+1)
  for h in range(1,n-1):batches[0]['f']+=([ring,ring+h+1,ring+h] if reverse else [ring,ring+h,ring+h+1])
def branch(name,points,radii,parent,n):
 pts,ids=path(name,points,radii,parent);tube(pts,radii,n,lambda k:binding(ids,k));return pts,ids
tr,ti=branch('Trunk',[(0,0,.03),(-.08,0,.5),(-.14,0,1.5),(.05,0,2.4),(.45,0,3.35)],[1.05,.95,.83,.8,.60],-1,18)
for j in range(9):
 ang=j*.698+R(-.12,.12);d=np.array([math.cos(ang),math.sin(ang),0])
 tube(np.array([d*.57+[0,0,.65],d*.94+[0,0,.25],d*1.28+[0,0,.12],d*R(1.5,2)+[0,0,.015]]),[.33,.27,.15,.02],8,lambda k:([0,0,0,0],[1,0,0,0]))
def card(o,d,L,width,bind,tilt):
 s=np.array([-d[1],d[0],0.]); start=len(batches[1]['p'])
 for t in (0,.50,1):
  c=o+d*L*t+np.array([0,0,L*(.18*math.sin(math.pi*t)-.24*t*t)])
  for sign in (-1,1):
   offset=sign*width*(.63+.37*math.sin(math.pi*t))
   vertex(1,c+s*offset+[0,0,tilt*offset],unit(np.array([0,0,1])-s*tilt),(0 if sign<0 else 1,1-t),*bind)
 for k in [0,2]:
  i=start+k;batches[1]['f'] += [i,i+2,i+1,i+1,i+2,i+3]
for i,(coords,plan) in enumerate(zip(leaders,plans)):
 pts,ids=branch(f'Leader {i+1}',coords,np.array([.68,.56,.45,.33,.23,.11])*(1 if i<2 else .72),ti[2 if i<2 else 3],12)
 for m,(k,ang,L) in enumerate(plan):
  ang=math.radians(ang);d=np.array([math.cos(ang),math.sin(ang),0]);s=np.array([-d[1],d[0],0]);rise=L*R(.14,.25);bend=R(-.23,.23)
  def axis(t):return pts[k]+L*(d*t+s*bend*t*t)+[0,0,rise*math.sin(1.85*t)-.11*L*t*t]
  ts=np.linspace(0,1,5); _,bid=branch(f'Bough {i+1}-{m+1}',[axis(t) for t in ts],[(.3 if k<4 else .18)*(1-t)**1.17+.014 for t in ts],ids[k-1],8)
  for j in range(21):
   t=.26+.74*(j+R(.05,.85))/21; e=unit(d*R(.22,.94)+s*(-1)**j);span=L*R(.27,.53)*(1-.60*t);origin=axis(t);arch=R(.13,.41);bind=binding(bid,4*t)
   def arm(u):return origin+e*span*u+[0,0,span*(arch*math.sin(3*u)-.14*u)]
   tube(np.array([arm(u) for u in (0,.45,1)]),[.069,.041,.009],4,lambda k:bind)
   for z in range(9):
    u=.06+.91*z/9; h=unit(e*.7+np.array([-e[1],e[0],0])*(-1)**z*R(.44,1.25));length=span*R(.53,.85)*(1-.43*u)+.25
    card(arm(u),h,length,length*R(.28,.48),bind,R(-.65,.65))

texture_bytes = images
bat = batches
blob=bytearray();views=[];acc=[];images=[]
def view(data):
 i=len(views);views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(data)));blob.extend(data);blob.extend(b'\0'*(-len(blob)%4));return i
def buf(data,typ,dtype,ct,bounds=False):
 a=np.array(data,dtype=dtype); ac=dict(bufferView=view(a.tobytes()),componentType=ct,count=len(a),type=typ)
 if bounds:ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 acc.append(ac);return len(acc)-1
def yup(v):
 v=np.array(v);return v[..., [0,2,1]]*[1,1,-1]
for name, data in zip(['Cedar bark','Cedar spray'], texture_bytes):
 images.append(dict(name=name,mimeType='image/png',bufferView=view(data)))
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
dest=Path('Barouk-Cedar-Game.glb');dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob)
