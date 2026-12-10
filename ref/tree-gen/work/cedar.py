import numpy as np, random, math, json, struct
from PIL import Image,ImageDraw
from pathlib import Path
random.seed(43)
R=random.uniform
V=lambda *p:np.array(p,float)
def unit(v):return v/(np.linalg.norm(v)+1e-12)
verts=[[],[]]; faces=[[],[]]; colors=[[],[]]
def vertex(g,p,c):
 i=len(verts[g]);verts[g].append(p);colors[g].append(c);return i
def tube(points,radii,n):
 base=len(verts[0]); phase=R(0,6); grooves=[R(.78,1.22) for _ in range(n)]
 for k,(p,r) in enumerate(zip(points,radii)):
  d=unit(points[min(k+1,len(points)-1)]-points[max(0,k-1)])
  b=unit(np.cross(d,V(0,1,.04)));a=np.cross(b,d)
  for j in range(n):
   th=j*2*math.pi/n+phase; f=grooves[j];v=p+r*f*(a*math.cos(th)+b*math.sin(th))
   vertex(0,v,np.array([.147,.099,.063])*f**3*R(.87,1.1))
   if k:
    i=base+k*n+j; h=base+k*n+(j+1)%n;faces[0].extend([(i-n,h-n,h),(i-n,h,i)])
 faces[0].extend((base,base+j+1,base+j) for j in range(1,n-1))
def spray(p,d,L):
 side=V(-d[1],d[0],0); hue=R(.68,1.38); arch=L*R(.07,.18)
 for j in range(12):
  t=j/12; u=(j+1)/12
  def axis(t):return p+d*L*t+V(0,0,arch*math.sin(math.pi*t)-L*.15*t*t)
  for sign in [-1,1]:
   width=L*(.055+.16*math.sin(math.pi*(.10+.87*t)))*R(.75,1.23)
   q=axis(t)+side*sign*width+d*(.13*L)+V(0,0,-width*.30)
   c=np.array([.070,.135,.041])*hue*R(.73,1.22)
   i=vertex(1,axis(t),c*.77);vertex(1,q,c*1.14);vertex(1,axis(u),c)
   faces[1].append((i,i+1,i+2))
def bough(p,angle,L,lift,r):
 d=V(math.cos(angle),math.sin(angle),0);s=V(-d[1],d[0],0);bend=R(-.15,.15)
 def pos(t):return p+L*(d*t+s*bend*t*t)+V(0,0,lift*(1-(1-t)**2)-.08*L*t*t)
 ts=np.linspace(0,1,7);tube([pos(t) for t in ts],[r*(1-t)**1.25+.018 for t in ts],8)
 for j in range(13):
  t=.18+.79*j/13;sg=(-1)**j; e=unit(d*R(.35,.8)+s*sg); span=L*(.12+.25*math.sin(math.pi*t))*R(.72,1.1)
  o=pos(t);mid=o+e*span*.50+V(0,0,.22*span);end=o+e*span+V(0,0,.13*span)
  tube([o,mid,end],[r*.24+.02,.057,.012],5)
  for k in range(13):
   u=k/13; pt=o*(1-u)+end*u+V(0,0,.125*span*math.sin(math.pi*u))
   h=unit(e*.65+V(-e[1],e[0],0)*(-1)**k*R(.55,1.3)); spray(pt,h,span*R(.35,.65)*(1-.45*u)+.23)
trunk=[V(0,0,0),V(-.12,.04,.65),V(-.10,.09,1.7),V(.18,0,3.05),V(.15,0,3.75)]
tube(trunk,[1.34,1.1,.94,.85,.66],28)
for j in range(10):
 a=j*.628+R(-.2,.2);d=V(math.cos(a),math.sin(a),0);tube([d*.57+V(0,0,.95),d*1.05+V(0,0,.34),d*R(1.7,2.4)+V(0,0,.03)],[.47,.36,.025],9)
for idx,(x,y,H) in enumerate([(-4,.2,9.8),(3.5,.9,11.9),(.6,-.65,13.1),(-1.9,2.8,11.6),(2.2,-2.5,9.1)]):
 start=V(.07,0,2.6+.2*idx); tip=V(x,y,H)
 def leader(t):return start+(tip-start)*t+V(x*.15*math.sin(math.pi*2*t),y*.12*math.sin(math.pi*t),0)
 ts=np.linspace(0,1,10);tube([leader(t) for t in ts],[.71*(1-t)**1.2+.034 for t in ts],15)
 for j in range(15):
  t=.10+.89*j/15;ang=math.atan2(y,x)+j*2.399+R(-.3,.3)
  L=(6.4-3.85*t)*R(.84,1.2)
  bough(leader(t),ang,L,L*R(.13,.33),.34*(1-t)+.11)
out=Path('outputs');blob=bytearray();views=[];access=[]; meshes=[]
def buf(arr,typ,comp):
 arr=np.ascontiguousarray(arr); idx=len(views);views.append(dict(buffer=0,byteOffset=len(blob),byteLength=arr.nbytes));blob.extend(arr.tobytes());blob.extend(bytes(-len(blob)%4))
 ac=dict(bufferView=idx,componentType=comp,count=len(arr),type=typ)
 if typ=='VEC3':ac.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
 access.append(ac);return idx
draw=[]
for g in range(2):
 v=np.array(verts[g]); f=np.array(faces[g]); c=np.array(colors[g]);norm=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9)
 normals=np.zeros_like(v)
 for k in range(3):np.add.at(normals,f[:,k],norm)
 normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
 def y_up(a):return a[:,[0,2,1]]*[1,1,-1]
 prim=dict(attributes=dict(POSITION=buf(y_up(v).astype('<f4'),'VEC3',5126),NORMAL=buf(y_up(normals).astype('<f4'),'VEC3',5126),COLOR_0=buf(c.astype('<f4'),'VEC3',5126)),indices=buf(f.astype('<u4').ravel(),'SCALAR',5125),material=g)
 meshes.append(dict(primitives=[prim]))
 xy=np.column_stack([v[:,0],-v[:,2]-.09*v[:,1]])*77+[850,1100]
 light=.52+.48*np.abs(norm@unit(V(-.45,-.55,1))); rgb=np.clip((c[f].mean(1)*light[:,None])**(1/2.2)*255,0,255).astype(int)
 draw.extend(zip(v[f,1].mean(1),xy.astype(int)[f].reshape(-1,6).tolist(),map(tuple,rgb.tolist())))
im=Image.new('RGB',(1700,1180),'#e9e7df');pen=ImageDraw.Draw(im)
for _,pts,col in sorted(draw,key=lambda x:-x[0]):pen.polygon(pts,fill=col)
im.resize((1020,708),Image.Resampling.LANCZOS).save(out/'Cedar-preview.jpg',quality=92)
doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0,1])],nodes=[dict(mesh=i,name=n) for i,n in enumerate(['Furrowed trunk and branches','Cedar needle sprays'])],meshes=meshes,materials=[dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.94)) for n in ['Bark','Needles']],buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=access)
j=json.dumps(doc).encode();j+=b' '*(-len(j)%4)
data=struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob
(out/'Lebanese-Cedar.glb').write_bytes(data)
assert len(data)==struct.unpack_from('<I',data,8)[0] and all(max(map(max,f))<len(v) for f,v in zip(faces,verts))
