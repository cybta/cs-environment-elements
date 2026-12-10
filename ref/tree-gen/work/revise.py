from pathlib import Path
src=Path('work/cedar.py').read_text()
a=src[:src.index('def bough')].replace('np.array([.147,.099,.063])','np.array([.155,.116,.081])').replace('f**3','f**3.8').replace('np.array([.070,.135,.041])','np.array([.084,.132,.043])').replace('-.15','-.15')
b=r'''
def wood(coords,radii,n):
 pts=list(map(lambda p:np.array(p,float),coords)); path=[]; sizes=[]
 for i in range(len(pts)-1):
  p0,p1,p2,p3=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(len(pts)-1,i+2)]
  for t in (0,.25,.5,.75):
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
 [(1,186,6.5),(2,145,4.8),(3,204,5.2),(4,160,4.1),(5,192,3.55),(5,75,3.2)],
 [(1,-14,5.8),(2,45,5.0),(3,-7,4.9),(4,20,4.65),(5,-12,4.0),(5,148,3.35)],
 [(2,80,4.8),(3,130,4.2),(4,30,3.8),(5,176,3.9),(5,-37,3.3)],
 [(1,115,4.4),(3,146,4.6),(4,106,4.2),(5,151,3.9),(5,35,3.8)],
 [(2,-74,4.1),(3,-31,4.25),(5,-48,3.6),(5,-140,3.3)]]
def canopy(p,angle,L,rad):
 d=V(math.cos(angle),math.sin(angle),0);s=V(-d[1],d[0],0);bend=R(-.24,.24); rise=R(.13,.25)*L
 def axis(t):return p+d*L*t+s*(L*bend*t*t)+V(0,0,rise*math.sin(1.85*t)-.11*L*t*t)
 ts=np.linspace(0,1,9);tube([axis(t) for t in ts],[rad*(1-t)**1.17+.014 for t in ts],12)
 for j in range(19):
  t=.29+.70*(j+R(0,.65))/19; e=unit(d*R(.25,.87)+s*(-1)**j);span=L*R(.25,.50)*(1-.62*t)
  o=axis(t); arch=R(.14,.36)
  def arm(u):return o+e*span*u+V(0,0,span*(arch*math.sin(2.4*u)-.08*u))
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
'''
c=src[src.index("out=Path"):].replace("*77+[850,1100]","*85+[980,974]").replace("(1700,1180)","(1920,1060)").replace("(1020,708)","(1344,742)").replace("Cedar-preview","Barouk-Cedar-preview").replace("Lebanese-Cedar.glb","Barouk-Cedar.glb").replace("light=.52+.48*np.abs(norm@unit(V(-.45,-.55,1)))","light=.52+.65*np.maximum(0,(np.abs(norm@unit(V(-.55,-.65,1))) if g else norm@unit(V(-.55,-.65,1))))")
Path('work/barouk.py').write_text(a+b+c)
