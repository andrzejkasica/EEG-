# Fan-out vias (+short F.Cu stubs) from plane-net SMD pads, plus edge stitching. usage: vias.py in.pcb out.pcb
import sys,re,math,uuid,json
sys.path.insert(0,'.kicad-review/task4-2/scripts')
from geo import load
src,out=sys.argv[1:3]
F=load(src);t=open(src).read()
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
PL={'GND_PRI':(100,100,117.9,160),'+5V_PRI':(100,100,117.9,160),'GND':(124.1,100,180,160),
    '+3V3':(124.1,100,152,135),'+5V':(124.1,135,152,160),'+2V5':(152,117,166,130),'-2V5':(152,130,166,143)}
VS,VD,SW=0.6,0.3,0.25; CLR=0.25
pads=[]
for r,f in F.items():
    X,Y,a=f['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in f['pads']:
        x=X+p['x']*c+p['y']*s;y=Y-p['x']*s+p['y']*c;tt=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(tt))/2+abs(p['h']*math.sin(tt))/2;hh=abs(p['w']*math.sin(tt))/2+abs(p['h']*math.cos(tt))/2
        pads.append(dict(ref=r,n=p['n'],k=p['k'],net=p['net'],x=x,y=y,hw=hw,hh=hh))
def dr(px,py,q):
    dx=max(abs(px-q['x'])-q['hw'],0);dy=max(abs(py-q['y'])-q['hh'],0);return math.hypot(dx,dy)
holes=[(104,104),(176,104),(104,156),(176,156)]
V=[]
def okpt(x,y,own=None):
    if not(100.8<=x<=179.2 and 100.8<=y<=159.2):return False
    if 117.4<x<124.6:return False
    if any(math.hypot(x-hx,y-hy)<4.5 for hx,hy in holes):return False
    if 113.4<x<133.9 and 147.0<y<149.7:return False
    for q in pads:
        if q is own:continue
        if dr(x,y,q)-VS/2<CLR:return False
    for v in V:
        if math.hypot(x-v[0],y-v[1])<VS+0.25:return False
    return True
def okseg(p0,p1,own):
    n=max(2,int(math.dist(p0,p1)/0.05))
    for i in range(n+1):
        x=p0[0]+(p1[0]-p0[0])*i/n;y=p0[1]+(p1[1]-p0[1])*i/n
        for q in pads:
            if q is own or q['net']==own['net']:continue
            if dr(x,y,q)-SW/2<0.2:return False
        for v in V:
            if (v[0],v[1])!=p1 and math.hypot(x-v[0],y-v[1])-VS/2-SW/2<0.2:return False
    return True
S=[];skipped=[]
order=sorted([p for p in pads if p['k']=='smd' and p['net'] in PL],key=lambda q:(q['net'],q['ref'],q['n']))
for q in order:
    px0,py0,px1,py1=PL[q['net']]
    if not(px0<=q['x']<=px1 and py0<=q['y']<=py1):skipped.append((q['ref'],q['n'],q['net'],'pad outside its plane'));continue
    best=None
    for rho in [0.5+0.1*i for i in range(36)]:
        for k in range(24):
            ang=2*math.pi*k/24
            x=q['x']+rho*math.cos(ang);y=q['y']+rho*math.sin(ang)
            if dr(x,y,q)<VS/2+0.1:continue
            if not(px0+0.6<=x<=px1-0.6 and py0+0.6<=y<=py1-0.6):continue
            if not okpt(x,y,q):continue
            if not okseg((q['x'],q['y']),(x,y),q):continue
            best=(round(x,3),round(y,3));break
        if best:break
    if not best:skipped.append((q['ref'],q['n'],q['net'],'no free spot'));continue
    V.append((best[0],best[1],q['net']));S.append(((round(q['x'],3),round(q['y'],3)),best,q['net']))
nf=len(V);cand=[]
for y in range(103,158,5): cand+=[(101.6,y,'GND_PRI'),(179.0,y,'GND')]
for x in [102+5*i for i in range(16)]:
    n='GND_PRI' if x<117 else None
    cand+=[(x,101.6,n),(x,158.4,n)]
for x in [125+5*i for i in range(11)]: cand+=[(x,101.6,'GND'),(x,158.4,'GND')]
for x,y,n in cand:
    if n and okpt(x,y):V.append((x,y,n))
def vs(v):return f'\t(via\n\t\t(at {v[0]} {v[1]})\n\t\t(size {VS})\n\t\t(drill {VD})\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {code[v[2]]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
def sg(s):return f'\t(segment\n\t\t(start {s[0][0]} {s[0][1]})\n\t\t(end {s[1][0]} {s[1][1]})\n\t\t(width {SW})\n\t\t(layer "F.Cu")\n\t\t(net {code[s[2]]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
add=''.join(sg(s) for s in S)+''.join(vs(v) for v in V)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
print('vias',len(V),'fanout',nf,'stitch',len(V)-nf,'skipped',len(skipped))
for s in skipped:print(s)
