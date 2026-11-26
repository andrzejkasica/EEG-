# Re-place F.SilkS reference labels (size unchanged) clear of pads, silk and other labels; hide those with no room.
# usage: labels.py board.kicad_pcb silk_noref.dxf out.kicad_pcb   (silk_noref.dxf: kicad-cli pcb export dxf --layers F.SilkS --erd --output-units mm)
import sys,re,math,os
sys.path.insert(0,os.path.dirname(__file__));sys.path.insert(0,'.kicad-review/task4-2/scripts')
from geo import load
from dxf import ents
src,dxff,out=sys.argv[1:4]
t=open(src).read();F=load(src)
CW=float(os.environ.get('CW','0.82'));TH=1.15;PADM=float(os.environ.get('PADM','0.2'));SILKM=float(os.environ.get('SILKM','0.12'));LBLM=float(os.environ.get('LBLM','0.12'));LEND=float(os.environ.get('LEND','0.5'));EDGEM=0.4
SKIP=set(os.environ.get('SKIP','').split(','))
def xf(f,x,y):
    X,Y,a=f['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a));return X+x*c+y*s,Y-x*s+y*c
def inv(f,x,y):
    X,Y,a=f['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a));dx,dy=x-X,y-Y;return dx*c-dy*s,dx*s+dy*c
# obstacles: rects (x1,y1,x2,y2) and segment samples (x,y,r)
rects=[];pts=[]
for r,f in F.items():
    X,Y,a=f['at'][:3]
    for p in f['pads']:
        x,y=xf(f,p['x'],p['y']);tt=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(tt))/2+abs(p['h']*math.sin(tt))/2;hh=abs(p['w']*math.sin(tt))/2+abs(p['h']*math.cos(tt))/2
        rects.append((x-hw-PADM,y-hh-PADM,x+hw+PADM,y+hh+PADM))
def samp(x1,y1,x2,y2,r,acc):
    n=max(1,int(math.dist((x1,y1),(x2,y2))/0.1))
    for q in range(n+1):acc.append((x1+(x2-x1)*q/n,y1+(y2-y1)*q/n,r))
for e in ents(dxff):
    if e[0]=='L':samp(*e[1:5],0.08+SILKM,pts)
    elif e[0]=='C':
        for k in range(48):a1,a2=2*math.pi*k/48,2*math.pi*(k+1)/48;samp(e[1]+e[3]*math.cos(a1),e[2]+e[3]*math.sin(a1),e[1]+e[3]*math.cos(a2),e[2]+e[3]*math.sin(a2),0.08+SILKM,pts)
    else:
        a0,a1=math.radians(e[4]),math.radians(e[5])
        if a1<a0:a1+=2*math.pi
        for k in range(24):
            u,v=a0+(a1-a0)*k/24,a0+(a1-a0)*(k+1)/24;samp(e[1]+e[3]*math.cos(u),e[2]-e[3]*math.sin(u),e[1]+e[3]*math.cos(v),e[2]-e[3]*math.sin(v),0.08+SILKM,pts)
# board edge (gr_line / gr_rect on Edge.Cuts)
for kind,a,b,c,d in re.findall(r'\(gr_(line|rect)\s*\(start ([\d.-]+) ([\d.-]+)\)\s*\(end ([\d.-]+) ([\d.-]+)\)(?:(?!\(gr_).)*?\(layer "Edge.Cuts"\)',t,re.S):
    a,b,c,d=map(float,(a,b,c,d))
    for s_ in (((a,b,c,d),) if kind=='line' else ((a,b,c,b),(c,b,c,d),(c,d,a,d),(a,d,a,b))):samp(*s_,EDGEM,pts)
BX1,BY1,BX2,BY2=min(p[0] for p in pts if p[2]==EDGEM),min(p[1] for p in pts if p[2]==EDGEM),max(p[0] for p in pts if p[2]==EDGEM),max(p[1] for p in pts if p[2]==EDGEM)
print('pad rects',len(rects),'silk/edge samples',len(pts),'board',BX1,BY1,BX2,BY2)
# spatial hash
CS=1.0;grid={}
def gadd(kind,o,x1,y1,x2,y2):
    for i in range(int(x1//CS),int(x2//CS)+1):
        for j in range(int(y1//CS),int(y2//CS)+1):grid.setdefault((i,j),[]).append((kind,o))
for r_ in rects:gadd('R',r_,*r_)
for p in pts:gadd('P',p,p[0]-p[2],p[1]-p[2],p[0]+p[2],p[1]+p[2])
def free(b):
    x1,y1,x2,y2=b
    if x1<BX1 or y1<BY1 or x2>BX2 or y2>BY2:return False
    seen=set()
    for i in range(int(x1//CS),int(x2//CS)+1):
        for j in range(int(y1//CS),int(y2//CS)+1):
            for k,o in grid.get((i,j),()):
                if id(o) in seen:continue
                seen.add(id(o))
                if k=='R':
                    if o[0]<x2 and o[2]>x1 and o[1]<y2 and o[3]>y1:return False
                else:
                    dx=max(x1-o[0],0,o[0]-x2);dy=max(y1-o[1],0,o[1]-y2)
                    if dx*dx+dy*dy<o[2]*o[2]:return False
    return True
# labels
L=[]
for m in re.finditer(r'\(property "Reference" "([^"]+)"\n(\t+)\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\)\n\t+\(layer "F.SilkS"\)\n',t):
    L.append(m.group(1))
def body(f):
    if f['crt']:
        c=[xf(f,x,y) for x,y in ((f['crt'][0],f['crt'][1]),(f['crt'][2],f['crt'][3]),(f['crt'][0],f['crt'][3]),(f['crt'][2],f['crt'][1]))]
    else:c=[xf(f,p['x'],p['y']) for p in f['pads']]
    return min(q[0] for q in c),min(q[1] for q in c),max(q[0] for q in c),max(q[1] for q in c)
def cands(ref):
    f=F[ref];x1,y1,x2,y2=body(f);cx,cy=(x1+x2)/2,(y1+y2)/2;n=len(ref);out=[]
    for ang in (0,90):
        w,h=(n*CW,TH) if ang==0 else (TH,n*CW)
        P=[(cx,cy)]
        for g in (0.05,0.3,0.6,0.9,1.3):
            for s in (0,-0.4,0.4,-0.8,0.8,-1.2,1.2,-1.8,1.8):
                P+=[(cx+s,y1-g-h/2),(cx+s,y2+g+h/2),(x1-g-w/2,cy+s),(x2+g+w/2,cy+s)]
        for px,py in P:
            d=math.dist((px,py),(cx,cy))+(0.6 if ang else 0)
            ex,ey=(LEND/2,LBLM/2) if ang==0 else (LBLM/2,LEND/2)   # extra gap along the reading direction so labels don't run together
            out.append((d,ang,px,py,(px-w/2-ex,py-h/2-ey,px+w/2+ex,py+h/2+ey)))
    out.sort(key=lambda z:z[0]);return out
C={r:[c for c in cands(r) if free(c[4])] for r in L if r in F and r not in SKIP}
order=sorted(C,key=lambda r:(len(C[r]),r))
res={};hidden=[]
for r in order:
    ok=next((c for c in C[r] if free(c[4])),None)
    if ok is None:hidden.append(r);continue
    res[r]=ok;b=ok[4];gadd('R',b,*b)
print('placed',len(res),'hidden',len(hidden),sorted(hidden))
def sub(m):
    r=m.group(1)
    if r in res:
        _,ang,px,py,_b=res[r];lx,ly=inv(F[r],px,py)
        return f'(property "Reference" "{r}"\n{m.group(2)}(at {lx:.4f} {ly:.4f} {ang})\n{m.group(2)}(layer "F.SilkS")\n'
    if r in hidden:
        return f'(property "Reference" "{r}"\n{m.group(2)}(at {m.group(3)} {m.group(4)} {m.group(5) or 0})\n{m.group(2)}(layer "F.SilkS")\n{m.group(2)}(hide yes)\n'
    return m.group(0)
t2=re.sub(r'\(property "Reference" "([^"]+)"\n(\t+)\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\)\n\t+\(layer "F.SilkS"\)\n(?!\t+\(hide yes\))',sub,t)
open(out,'w').write(t2)
