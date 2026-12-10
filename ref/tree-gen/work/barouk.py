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
 base=len(verts[0]); phase=R(0,6); grooves=[R(.91,1.09) for _ in range(n)]
 for k,(p,r) in enumerate(zip(points,radii)):
  d=unit(points[min(k+1,len(points)-1)]-points[max(0,k-1)])
  b=unit(np.cross(d,V(0,1,.04)));a=np.cross(b,d)
  for j in range(n):
   th=j*2*math.pi/n+phase; f=grooves[j];v=p+r*f*(a*math.cos(th)+b*math.sin(th))
   vertex(0,v,np.array([.155,.116,.081])*f**3.8*R(.86,1.13))
   if k:
    i=base+k*n+j; h=base+k*n+(j+1)%n;faces[0].extend([(i-n,h-n,h),(i-n,h,i)])
 faces[0].extend((base,base+j+1,base+j) for j in range(1,n-1))
def spray(p,d,L):
 side=V(-d[1],d[0],0); hue=R(.68,1.38); arch=L*R(.1,.31)
 for j in range(12):
  t=j/12; u=(j+1)/12
  def axis(t):return p+d*L*t+V(0,0,arch*math.sin(math.pi*t)-L*.33*t*t)
  for sign in [-1,1]:
   width=L*(.055+.16*math.sin(math.pi*(.10+.87*t)))*R(.75,1.23)
   q=axis(t)+side*sign*width+d*(.13*L)+V(0,0,-width*.30)
   c=np.array([.084,.132,.043])*hue*R(.73,1.22)
   i=vertex(1,axis(t),c*.77);vertex(1,q,c*1.14);vertex(1,axis(u),c)
   faces[1].append((i,i+1,i+2))

def wood(coords,radii,n):
 pts=list(map(lambda p:np.array(p,float),coords)); path=[]; sizes=[]
 for i in range(len(pts)-1):
  p0,p1,p2,p3=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(len(pts)-1,i+2)]
  for t in np.arange(0,1,.0625):
   path.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
   sizes.append(radii[i]*(1-t)+radii[i+1]*t)
 tube(path+[pts[-1]],sizes+[radii[-1]],n)
wood([(0,0,.03),(-.07,0,.4),(-.18,0,1.35),(.05,0,2.4),(.45,0,3.35)],[1.08,.96,.83,.80,.62],76)
for j in range(10):
 ang=j*.628+R(-.12,.12); d=V(math.cos(ang),math.sin(ang),0)
 wood([d*.57+V(0,0,.65),d*.9+V(0,0,.25),d*1.25+V(0,0,.12),d*R(1.5,2)+V(0,0,.01)],[.31,.27,.15,.018],11)
# Outward scaffolds, with measured setbacks and discrete foliage tiers.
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
def canopy(p,angle,L,rad):
 d=V(math.cos(angle),math.sin(angle),0);s=V(-d[1],d[0],0);bend=R(-.24,.24); rise=R(.13,.25)*L
 def axis(t):return p+d*L*t+s*(L*bend*t*t)+V(0,0,rise*math.sin(1.85*t)-.11*L*t*t)
 ts=np.linspace(0,1,9);tube([axis(t) for t in ts],[rad*(1-t)**1.17+.014 for t in ts],12)
 for j in range(19):
  t=.29+.70*(j+R(0,.65))/19; e=unit(d*R(.25,.87)+s*(-1)**j);span=L*R(.25,.50)*(1-.62*t)
  o=axis(t); arch=R(.10,.51)
  def arm(u):return o+e*span*u+V(0,0,span*(arch*math.sin(3*u)-.13*u))
  ts=np.linspace(0,1,5);tube([arm(u) for u in ts],[.095*(1-u)+.012 for u in ts],6)
  for k in range(12):
   u=.16+.82*k/12;h=unit(e*.66+V(-e[1],e[0],0)*(-1)**k*R(.5,1.2))
   length=span*R(.36,.63)*(1-.4*u)+.25
   for m in range(4):
    q=arm(u)+h*length*m*.18+V(0,0,.08*math.sin(m))
    v=unit(h+V(-h[1],h[0],0)*(-1)**m*R(.28,.92))
    spray(q,v,length*R(.48,.82))
for i,(coords,plan) in enumerate(zip(leaders,plans)):
 wood(coords,np.array([.68,.56,.45,.33,.23,.11])*(1 if i<2 else .72),40)
 for k,ang,L in plan:canopy(np.array(coords[k]),math.radians(ang),L,.30 if k<4 else .18)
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
 xy=np.column_stack([v[:,0],-v[:,2]-.09*v[:,1]])*85+[980,974]
 light=.52+.65*np.maximum(0,(np.abs(norm@unit(V(-.55,-.65,1))) if g else normals[f].mean(1)@unit(V(-.55,-.65,1)))); rgb=np.clip((c[f].mean(1)*light[:,None])**(1/2.2)*255,0,255).astype(int)
 draw.extend(zip(v[f,1].mean(1),xy.astype(int)[f].reshape(-1,6).tolist(),map(tuple,rgb.tolist())))
im=Image.new('RGB',(1920,1060),'#e9e7df');pen=ImageDraw.Draw(im)
for _,pts,col in sorted(draw,key=lambda x:-x[0]):pen.polygon(pts,fill=col)
im.resize((1344,742),Image.Resampling.LANCZOS).save(out/'Barouk-Cedar-preview.jpg',quality=92)
doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0,1])],nodes=[dict(mesh=i,name=n) for i,n in enumerate(['Furrowed trunk and branches','Cedar needle sprays'])],meshes=meshes,materials=[dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.94)) for n in ['Bark','Needles']],buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=access)
j=json.dumps(doc).encode();j+=b' '*(-len(j)%4)
data=struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob
(out/'Barouk-Cedar.glb').write_bytes(data)
assert len(data)==struct.unpack_from('<I',data,8)[0] and all(max(map(max,f))<len(v) for f,v in zip(faces,verts))
