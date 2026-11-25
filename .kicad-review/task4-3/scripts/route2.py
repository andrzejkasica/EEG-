# Grid A* power router (F.Cu/B.Cu, via changes). usage: route.py in.pcb drc.json out.pcb
import sys,re,math,uuid,json,heapq
import numpy as np
sys.path.insert(0,'.kicad-review/task4-2/scripts')
from geo import load
src,drcf,out=sys.argv[1:4]
t=open(src).read();F=load(src)
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
import os
G=float(os.environ.get('G','0.1'));X0,Y0=100.0,100.0;W,H=int(80/G),int(60/G)
ROUTE0={'+2V5','-2V5','+3V3','/POWER_SUPPLY/5V_REG','-5V','Net-(D3-K)','Net-(U4-OUT)','Net-(U2-OUT)','/USBC/VDD1_ISO1','/POWER_SUPPLY/5V_L1','Net-(U2-C_{FLY+})','Net-(U2-C_{FLY-})','Net-(U4-NR)','Net-(U6-NR)'}
import os
ROUTE=set(os.environ['ROUTE'].split(',')) if os.environ.get('ROUTE') else ROUTE0
TW={'default':float(os.environ.get('TW','0.25'))};CLR=float(os.environ.get('CLR','0.2'));VS=float(os.environ.get('VS','0.6'));VCOST=float(os.environ.get('VCOST','25'));FONLY=os.environ.get('FONLY')=='1'
pads=[]
for r,f in F.items():
    X,Y,a=f['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in f['pads']:
        x=X+p['x']*c+p['y']*s;y=Y-p['x']*s+p['y']*c;tt=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(tt))/2+abs(p['h']*math.sin(tt))/2;hh=abs(p['w']*math.sin(tt))/2+abs(p['h']*math.cos(tt))/2
        if r.startswith('JP'):hw+=0.4;hh+=0.4   # solder-jumper pads are custom shapes wider than their size field
        pads.append(dict(ref=r,n=p['n'],k=p['k'],net=p['net'],x=x,y=y,hw=hw,hh=hh))
nid={n:i+1 for i,n in enumerate(sorted({p['net'] for p in pads if p['net']}))}
# existing vias / segments
vias=[(float(a),float(b),int(n)) for a,b,n in re.findall(r'\(via\n\t\t\(at ([\d.]+) ([\d.]+)\)\n\t\t\(size [\d.]+\)\n\t\t\(drill [\d.]+\)\n\t\t\(layers "F.Cu" "B.Cu"\)\n\t\t\(net (\d+)\)',t)]
inv={v:k for k,v in code.items()}
SEGS=[(float(a),float(b),float(c_),float(d),float(w),l,inv[int(n)]) for a,b,c_,d,w,l,n in re.findall(r'\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width ([\d.]+)\)\n\t\t\(layer "([^"]+)"\)\n\t\t\(net (\d+)\)',t)]
POWERSET={'+5V','+5V_PRI','/POWER_SUPPLY/5V_REG','/POWER_SUPPLY/5V_L1','+3V3','+2V5','-2V5','-5V','GND','GND_PRI'}
NARROW=set(os.environ.get('NARROW','').split(','))
HC=float(os.environ.get('HC','0.4'))   # via centre to copper edge: hole clearance 0.25 + drill radius 0.15
def rc(net):
    if net in POWERSET:return 0.2
    if net and net.startswith('/ANALOG_IN/'):return CLR
    if net and net in NARROW:return CLR
    return max(CLR,0.15)
def cell(x,y):return int(round((x-X0)/G)),int(round((y-Y0)/G))
def paint(arr,x1,y1,x2,y2,net):
    i1,j1=max(0,int(math.floor((x1-X0)/G+.5))),max(0,int(math.floor((y1-Y0)/G+.5)))
    i2,j2=min(W,int(math.ceil((x2-X0)/G-.5))+1),min(H,int(math.ceil((y2-Y0)/G-.5))+1)
    if i2<=i1 or j2<=j1:return
    sub=arr[i1:i2,j1:j2]
    sub[(sub==0)]=net
    sub[(sub!=net)&(sub!=0)]=-1
def build(extra=()):
    # arrays [layer][radius kind]: 0 track,1 via ; owner net id, -1 multi
    A=[[np.zeros((W,H),np.int16) for _ in range(2)] for _ in range(2)]
    for q in pads:
        n=nid.get(q['net'],-1 if q['net'] else 0) if q['net'] else -1  # no-net pad blocks all
        for L in ((0,) if q['k']=='smd' else (0,1)):
            c_=rc(q['net']) if q['net'] else CLR
            for kd,r in ((0,c_+TW['default']/2),(1,max(c_+VS/2,HC))):
                paint(A[L][kd],q['x']-q['hw']-r,q['y']-q['hh']-r,q['x']+q['hw']+r,q['y']+q['hh']+r,n)
    for x,y,n in vias:
        nn=nid.get(inv[n],-1)
        for L in (0,1):
            c_=rc(inv[n])
            for kd,r in ((0,c_+TW['default']/2+0.3),(1,c_+VS/2+0.3)):
                paint(A[L][kd],x-r,y-r,x+r,y+r,nn)
    for (sx1,sy1,sx2,sy2,sw,sl,snet) in SEGS:
        L=0 if sl=='F.Cu' else 1;nn=nid.get(snet,-1);m=max(2,int(math.dist((sx1,sy1),(sx2,sy2))/0.05))
        for q in range(m+1):
            x=sx1+(sx2-sx1)*q/m;y=sy1+(sy2-sy1)*q/m
            c_=rc(snet);r0=c_+TW['default']/2+sw/2;r1=max(c_+VS/2+sw/2,HC+sw/2)
            paint(A[L][0],x-r0,y-r0,x+r0,y+r0,nn);paint(A[L][1],x-r1,y-r1,x+r1,y+r1,nn)
    for (x1,y1,x2,y2,layers) in extra:   # hard keepouts
        for L in layers:
            for kd in (0,1):A[L][kd][max(0,int((x1-X0)/G)):int((x2-X0)/G)+1,max(0,int((y1-Y0)/G)):int((y2-Y0)/G)+1]=-1
    return A
keep=[(117.9,100,124.1,160,(0,1)),(113.4,147.0,133.9,149.8,(0,)) ]
for hx,hy in ((104,104),(176,104),(104,156),(176,156)):keep.append((hx-4,hy-4,hx+4,hy+4,(0,1)))
keep+=[(99,99,180.8,100.7,(0,1)),(99,159.3,180.8,161,(0,1)),(99,99,100.7,161,(0,1)),(179.3,99,181,161,(0,1))]
A=build(keep)
NOVIA=np.zeros((W,H),bool)
for q in pads:
    if q['k']=='smd':
        r=VS/2+0.05
        i1,j1=max(0,int((q['x']-q['hw']-r-X0)/G)),max(0,int((q['y']-q['hh']-r-Y0)/G));i2,j2=min(W,int((q['x']+q['hw']+r-X0)/G)+2),min(H,int((q['y']+q['hh']+r-Y0)/G)+2)
        NOVIA[i1:i2,j1:j2]=True
d=json.load(open(drcf));need=[]
for u in d['unconnected_items']:
    it=u['items']
    m=re.search(r'\[([^\]]+)\]',it[0]['description'])
    if not m or m.group(1) not in ROUTE or len(it)<2:continue
    need.append((m.group(1),[(i['pos']['x'],i['pos']['y']) for i in it[:2]]))
if os.environ.get('ORDER'):
    _o=os.environ['ORDER'].split(',');need.sort(key=lambda x:_o.index(x[0]) if x[0] in _o else 99)
def padat(pos,net):
    return min((q for q in pads if q['net']==net),key=lambda q:math.hypot(q['x']-pos[0],q['y']-pos[1]))
SEG=[];VIA=[];fails=[]
PASS=set()
def astar(net,src_cells,dst_cells,n):
    dst=set(dst_cells);gx=[c for c in dst]
    h=lambda i,j:min(abs(i-a)+abs(j-b) for a,b in gx[:1])*1.0
    ci,cj=next(iter(dst))
    open_=[];best={}
    for c in src_cells:
        best[(c[0],c[1],0)]=0;heapq.heappush(open_,(0,c[0],c[1],0,None))
    par={};cnt=0
    while open_:
        f,i,j,L,pr=heapq.heappop(open_)
        k=(i,j,L)
        if k in par:continue
        par[k]=pr;g=best[k]
        if (i,j) in dst and L==0:return k,par
        cnt+=1
        if cnt>400000:return None,None
        for di,dj in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            a,b=i+di,j+dj
            if not(0<=a<W and 0<=b<H):continue
            o=A[L][0][a,b]
            if o!=0 and o!=n and (a,b) not in dst and (a,b) not in PASS:continue
            if di and dj:
                o1=A[L][0][i+di,j];o2=A[L][0][i,j+dj]
                if ((o1 not in(0,n)) and (i+di,j) not in PASS) or ((o2 not in(0,n)) and (i,j+dj) not in PASS):continue
            c=g+(1.414 if di and dj else 1)
            kk=(a,b,L)
            if kk not in par and c<best.get(kk,1e18):
                best[kk]=c;heapq.heappush(open_,(c+0.9*math.hypot(a-ci,b-cj),a,b,L,k))
        # via
        o=A[0][1][i,j];o2=A[1][1][i,j]
        if not FONLY and not NOVIA[i,j] and o in(0,n) and o2 in(0,n):
            kk=(i,j,1-L);c=g+VCOST
            if kk not in par and c<best.get(kk,1e18):
                best[kk]=c;heapq.heappush(open_,(c+0.9*math.hypot(i-ci,j-cj),i,j,1-L,k))
    return None,None
def core(q):
    hw=q['hw']-TW['default']/2+1e-6;hh=q['hh']-TW['default']/2+1e-6
    if hw<0 or hh<0:return [cell(q['x'],q['y'])]
    i1,j1=cell(q['x']-hw,q['y']-hh);i2,j2=cell(q['x']+hw,q['y']+hh)
    cs=[(i,j) for i in range(i1,i2+1) for j in range(j1,j2+1) if abs(X0+i*G-q['x'])<=hw and abs(Y0+j*G-q['y'])<=hh]
    def okc(c):
        x=X0+c[0]*G;y=Y0+c[1]*G
        for o in pads:
            if o is q or o['net']==q['net'] or o['k']!='smd' and False:continue
            if abs(o['x']-q['x'])>3 or abs(o['y']-q['y'])>3:continue
            d=math.hypot(max(abs(x-o['x'])-o['hw'],0),max(abs(y-o['y'])-o['hh'],0))
            if d<rc(o['net'])+TW['default']/2-1e-6:return False
        return True
    cs=[c for c in cs if okc(c)]
    return cs or [cell(q['x'],q['y'])]
def pad_cells(q):
    i1,j1=cell(q['x']-q['hw'],q['y']-q['hh']);i2,j2=cell(q['x']+q['hw'],q['y']+q['hh'])
    cs=[(i,j) for i in range(i1,i2+1) for j in range(j1,j2+1) if abs(X0+i*G-q['x'])<=q['hw']+1e-9 and abs(Y0+j*G-q['y'])<=q['hh']+1e-9]
    return cs or [cell(q['x'],q['y'])]
for net,(p1,p2) in need:
    n=nid[net];a=padat(p1,net);b=padat(p2,net);nv0=len(VIA)
    PASS.clear();PASS.update(core(a));PASS.update(core(b))
    k,par=astar(net,core(a),core(b),n)
    if not k:fails.append((net,f"{a['ref']}.{a['n']}",f"{b['ref']}.{b['n']}"));continue
    path=[];cur=k
    while cur is not None:path.append(cur);cur=par[cur]
    path.reverse()
    pts=[(X0+i*G,Y0+j*G,L) for i,j,L in path]
    mine=[];st=pts[0]
    for u in range(1,len(pts)):
        pr,cu=pts[u-1],pts[u]
        if cu[2]!=pr[2]:
            mine_v=(round(cu[0],3),round(cu[1],3),net);VIA.append(mine_v)
            if (st[0],st[1])!=(pr[0],pr[1]):mine.append((st,pr,net))
            st=cu;continue
        if u+1<len(pts) and pts[u+1][2]==cu[2]:
            d1=(round(cu[0]-pr[0],3),round(cu[1]-pr[1],3));d2=(round(pts[u+1][0]-cu[0],3),round(pts[u+1][1]-cu[1],3))
            if d1==d2:continue
        if (st[0],st[1])!=(cu[0],cu[1]):mine.append((st,cu,net))
        st=cu
    mine.append(((a['x'],a['y'],pts[0][2]),pts[0],net));mine.append((pts[-1],(b['x'],b['y'],pts[-1][2]),net))
    SEG+=mine
    for (s0,s1,_) in mine:
        L=s0[2];m=max(2,int(math.dist(s0[:2],s1[:2])/0.05))
        for q in range(m+1):
            x=s0[0]+(s1[0]-s0[0])*q/m;y=s0[1]+(s1[1]-s0[1])*q/m
            paint(A[L][0],x-CLR-TW['default'],y-CLR-TW['default'],x+CLR+TW['default'],y+CLR+TW['default'],n)
            paint(A[L][1],x-max(CLR+TW['default']/2+VS/2,HC+TW['default']/2),y-max(CLR+TW['default']/2+VS/2,HC+TW['default']/2),x+max(CLR+TW['default']/2+VS/2,HC+TW['default']/2),y+max(CLR+TW['default']/2+VS/2,HC+TW['default']/2),n)
    for v in VIA[nv0:]:
        if True:
            for L in (0,1):
                rr=max(CLR+TW['default']/2+VS/2,HC+TW['default']/2)
                paint(A[L][0],v[0]-rr,v[1]-rr,v[0]+rr,v[1]+rr,n)
                paint(A[L][1],v[0]-CLR-VS,v[1]-CLR-VS,v[0]+CLR+VS,v[1]+CLR+VS,n)
def sg(s):
    (x1,y1,L),(x2,y2,_),nm=s
    if (round(x1,3),round(y1,3))==(round(x2,3),round(y2,3)):return ''
    return f'\t(segment\n\t\t(start {x1:.3f} {y1:.3f})\n\t\t(end {x2:.3f} {y2:.3f})\n\t\t(width {TW["default"]})\n\t\t(layer "{"F.Cu" if L==0 else "B.Cu"}")\n\t\t(net {code[nm]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
def vs(v):return f'\t(via\n\t\t(at {v[0]} {v[1]})\n\t\t(size {VS})\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {code[v[2]]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
add=''.join(sg(s) for s in SEG)+''.join(vs(v) for v in VIA)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
print('needs',len(need),'routed',len(need)-len(fails),'fails',len(fails),'segs',len(SEG),'vias',len(VIA))
for f in fails:print('FAIL',f)
