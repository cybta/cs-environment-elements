exec(open('work/game/export.py').read().split('for name in')[0])
from PIL import Image,ImageFilter
from numpy.linalg import norm
def unit(a):return a/norm(a)
textures=[np.array(Image.open(base/(n+'.png')).convert('RGBA')) for n in ('Cedar bark','Cedar spray')]
groups=[{k:np.asarray(v) for k,v in b.items()} for b in bat]
sun=unit(np.array([-.65,-.7,.98]));target=np.array([0,0,4.9])
def basis(axis):
 u=unit(np.cross([0,0,1],axis));return np.array([u,-np.cross(axis,u),axis]).T
light=basis(sun);view=basis(unit(np.array([.08,-1,.12])))
def render(shadow):
 W,H=(950,840) if shadow else (1560,970);scale=46 if shadow else 74
 mat=light if shadow else view; buf=np.full((H,W),-1e6); img=np.full((H,W,3),[236,234,225],np.uint8)
 for g,b in enumerate(groups):
  pts=b['p'];proj=(pts-target)@mat;proj[:,:2]=proj[:,:2]*scale+[W/2,H/2];tex=textures[g]
  sh=(pts-target)@light;sh[:,:2]=sh[:,:2]*46+[475,420]
  for ids in b['f'].reshape(-1,3):
   tri=proj[ids];x,y,z=tri.T;x0=max(0,int(np.floor(x.min())));x1=min(W,int(x.max())+1);y0=max(0,int(np.floor(y.min())));y1=min(H,int(y.max())+1)
   if x1<=x0 or y1<=y0:continue
   yy,xx=np.ogrid[y0:y1,x0:x1];xx=xx+.5-x[0];yy=yy+.5-y[0];ex=x[1:]-x[0];ey=y[1:]-y[0];den=ex[0]*ey[1]-ex[1]*ey[0]
   if abs(den)<1e-8:continue
   v=(xx*ey[1]-yy*ex[1])/den;w=(yy*ex[0]-xx*ey[0])/den;u=1-v-w
   depth=u*z[0]+v*z[1]+w*z[2];patch=buf[y0:y1,x0:x1];mask=(u>=0)&(v>=0)&(w>=0)&(depth>patch)
   if not mask.any():continue
   bary=np.stack((u,v,w),axis=-1);uv=(bary@b['uv'][ids])%1;rgba=tex[(uv[:,:,1]*512).astype(int),(uv[:,:,0]*512).astype(int)];mask&=rgba[:,:,3]>107;patch[mask]=depth[mask]
   if not shadow:
    sv=bary@sh[ids];cast=shadowmap[np.clip(sv[:,:,1].astype(int),0,839),np.clip(sv[:,:,0].astype(int),0,949)]>sv[:,:,2]+.16
    diffuse=np.maximum(0,(bary@b['n'][ids])@sun);lighting=(.73+.54*diffuse)*np.where(cast,.72,1.);img[y0:y1,x0:x1][mask]=np.clip(rgba[:,:,:3][mask]*lighting[mask,None],0,255)
 return buf if shadow else Image.fromarray(img)
shadowmap=render(True);render(False).resize((1170,728),Image.Resampling.LANCZOS).save('outputs/Barouk-Cedar-Game-preview.jpg',quality=94)
