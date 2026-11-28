# viaspot.py board NET x,y size R : rank candidate via spots near (x,y) by pad gap (>=0.2) and other-net copper clearance
import re,sys,math,os;sys.path.insert(0,os.path.dirname(__file__));from pads import pads
B,NET,c,sz,RR=sys.argv[1:6];x0,y0=map(float,c.split(','));sz=float(sz);RR=float(RR)
s=open(B).read();nets=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s))
T=[(float(a),float(b),float(c_),float(d),float(w),nets[n]) for a,b,c_,d,w,l,n in re.findall(r'\(segment\s*\(start ([\d\.\-]+) ([\d\.\-]+)\)\s*\(end ([\d\.\-]+) ([\d\.\-]+)\)\s*\(width ([\d\.]+)\)\s*\(layer "([^"]+)"\)\s*\(net (\d+)',s)]
V=[(float(a),float(b),float(z),nets[n]) for a,b,z,n in re.findall(r'\(via\s*\(at ([\d\.\-]+) ([\d\.\-]+)\)\s*\(size ([\d\.]+)\)\s*\(drill [\d\.]+\)\s*\(layers[^)]*\)\s*\(net (\d+)',s)]
P=[(r,q) for r,L in pads(B).items() for q in L]
def dseg(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1;L2=dx*dx+dy*dy;t=0 if L2==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2));return math.hypot(px-x1-t*dx,py-y1-t*dy)
out=[]
for i in range(-int(RR/0.05),int(RR/0.05)+1):
  for j in range(-int(RR/0.05),int(RR/0.05)+1):
    x,y=round(x0+i*0.05,3),round(y0+j*0.05,3)
    pg=min(math.hypot(max(abs(x-q['x'])-q['w']/2,0),max(abs(y-q['y'])-q['h']/2,0))-sz/2 for r,q in P)
    og=min([dseg(x,y,*t[:4])-t[4]/2-sz/2 for t in T if t[5]!=NET]+[math.hypot(x-v[0],y-v[1])-v[2]/2-sz/2 for v in V if v[3]!=NET]+[math.hypot(max(abs(x-q['x'])-q['w']/2,0),max(abs(y-q['y'])-q['h']/2,0))-sz/2 for r,q in P if q['net']!=NET])
    vg=min([math.hypot(x-v[0],y-v[1]) for v in V if not (abs(v[0]-x0)<1e-3 and abs(v[1]-y0)<1e-3)])
    if pg>=0.199 and og>=0.2: out.append((round(math.hypot(x-x0,y-y0),3),x,y,round(pg,3),round(og,3),round(vg,2)))
for o in sorted(out)[:8]: print(o)
