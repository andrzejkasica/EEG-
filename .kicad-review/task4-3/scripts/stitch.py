# Add GND stitching vias within R mm of selected signal vias that lack one. usage: stitch.py in out [R=1.5] [net-prefixes comma]
import sys,re,math,uuid
sys.path.insert(0,'.kicad-review/task4-2/scripts')
from geo import load
src,out=sys.argv[1:3];R=float(sys.argv[3]) if len(sys.argv)>3 else 1.5
pref=tuple((sys.argv[4] if len(sys.argv)>4 else 'SPI1_,ADS_').split(','))
t=open(src).read();F=load(src)
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)};inv={v:k for k,v in code.items()}
pads=[]
for r,fp in F.items():
    X,Y,a=fp['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in fp['pads']:
        x=X+p['x']*c+p['y']*s;y=Y-p['x']*s+p['y']*c;tt=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(tt))/2+abs(p['h']*math.sin(tt))/2;hh=abs(p['w']*math.sin(tt))/2+abs(p['h']*math.cos(tt))/2
        if r.startswith('JP'):hw+=0.4;hh+=0.4
        pads.append(dict(k=p['k'],net=p['net'],x=x,y=y,hw=hw,hh=hh))
segs=[[float(a),float(b),float(c_),float(d),float(w),l,inv[int(n)]] for a,b,c_,d,w,l,n in re.findall(r'\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width ([\d.]+)\)\n\t\t\(layer "([^"]+)"\)\n\t\t\(net (\d+)\)',t)]
vias=[[float(a),float(b),float(s),inv[int(n)]] for a,b,s,n in re.findall(r'\(via\n\t\t\(at ([\d.-]+) ([\d.-]+)\)\n\t\t\(size ([\d.]+)\)\n\t\t\(drill [\d.]+\)\n\t\t\(layers "F.Cu" "B.Cu"\)\n\t\t\(net (\d+)\)',t)]
def pr(x,y,q):return math.hypot(max(abs(x-q['x'])-q['hw'],0),max(abs(y-q['y'])-q['hh'],0))
def ps(x,y,s):
    ax,ay,bx,by=s[:4];dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    u=0 if L==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L));return math.hypot(x-ax-u*dx,y-ay-u*dy)
def free(x,y):
    if not(100.8<=x<=179.2 and 100.8<=y<=159.2) or x<124.6 or any(math.hypot(x-hx,y-hy)<4.5 for hx,hy in((104,104),(176,104),(104,156),(176,156))):return False
    for q in pads:
        if pr(x,y,q)<0.3+(0.2 if q['net']!='GND' else 0.05):return False   # via r=0.3
        if q['k']!='smd' and pr(x,y,q)<0.3+0.25+0.15:return False
    for v in vias:
        d=math.hypot(x-v[0],y-v[1])
        if d<0.8 or (v[3]!='GND' and d<0.3+v[2]/2+0.2):return False
    for s in segs:
        if s[6]!='GND' and ps(x,y,s)<0.3+s[4]/2+0.2:return False
        if s[6]!='GND' and ps(x,y,s)<0.4+s[4]/2:return False
    return True
sig=[v for v in vias if v[3].startswith(pref)]
add='';n=0
for v in sig:
    if any(g[3]=='GND' and math.hypot(g[0]-v[0],g[1]-v[1])<=R for g in vias):continue
    best=None
    for rho in [0.8+0.1*i for i in range(int((R-0.8)/0.1)+1)]:
        for k in range(24):
            a=2*math.pi*k/24;x,y=round(v[0]+rho*math.cos(a),3),round(v[1]+rho*math.sin(a),3)
            if free(x,y):best=(x,y);break
        if best:break
    if not best:print('no spot near',v[:2],v[3]);continue
    vias.append([best[0],best[1],0.6,'GND']);n+=1
    add+=f'\t(via\n\t\t(at {best[0]} {best[1]})\n\t\t(size 0.6)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {code["GND"]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
print('signal vias',len(sig),'stitch added',n)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
