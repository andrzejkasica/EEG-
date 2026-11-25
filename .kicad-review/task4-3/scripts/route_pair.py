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
        pads.append(dict(ref=r,n=p['n'],k=p['k'],net=p['net'],x=x,y=y,hw=hw,hh=hh))
nid={n:i+1 for i,n in enumerate(sorted({p['net'] for p in pads if p['net']}))}
for _pp in os.environ.get('PAIRS','').split(','):
    if '|' in _pp:
        _P,_N=_pp.split('|');nid[_N]=nid[_P]
# existing vias / segments
vias=[(float(a),float(b),int(n)) for a,b,n in re.findall(r'\(via\n\t\t\(at ([\d.]+) ([\d.]+)\)\n\t\t\(size [\d.]+\)\n\t\t\(drill [\d.]+\)\n\t\t\(layers "F.Cu" "B.Cu"\)\n\t\t\(net (\d+)\)',t)]
inv={v:k for k,v in code.items()}
SEGS=[(float(a),float(b),float(c_),float(d),float(w),l,inv[int(n)]) for a,b,c_,d,w,l,n in re.findall(r'\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width ([\d.]+)\)\n\t\t\(layer "([^"]+)"\)\n\t\t\(net (\d+)\)',t)]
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
            for kd,r in ((0,CLR+TW['default']/2),(1,CLR+VS/2)):
                paint(A[L][kd],q['x']-q['hw']-r,q['y']-q['hh']-r,q['x']+q['hw']+r,q['y']+q['hh']+r,n)
    for x,y,n in vias:
        nn=nid.get(inv[n],-1)
        for L in (0,1):
            for kd,r in ((0,CLR+TW['default']/2+0.3),(1,CLR+VS/2+0.3)):
                paint(A[L][kd],x-r,y-r,x+r,y+r,nn)
    for (sx1,sy1,sx2,sy2,sw,sl,snet) in SEGS:
        L=0 if sl=='F.Cu' else 1;nn=nid.get(snet,-1);m=max(2,int(math.dist((sx1,sy1),(sx2,sy2))/0.05))
        for q in range(m+1):
            x=sx1+(sx2-sx1)*q/m;y=sy1+(sy2-sy1)*q/m
            r0=CLR+TW['default']/2+sw/2;r1=CLR+VS/2+sw/2
            paint(A[L][0],x-r0,y-r0,x+r0,y+r0,nn);paint(A[L][1],x-r1,y-r1,x+r1,y+r1,nn)
    for (x1,y1,x2,y2,layers) in extra:   # hard keepouts
        for L in layers:
            for kd in (0,1):A[L][kd][max(0,int((x1-X0)/G)):int((x2-X0)/G)+1,max(0,int((y1-Y0)/G)):int((y2-Y0)/G)+1]=-1
    return A
keep=[(117.9,100,124.1,160,(0,1)),(113.4,147.0,133.9,149.8,(0,)) ]
for hx,hy in ((104,104),(176,104),(104,156),(176,156)):keep.append((hx-4,hy-4,hx+4,hy+4,(0,1)))
keep+=[(99,99,180.8,100.7,(0,1)),(99,159.3,180.8,161,(0,1)),(99,99,100.7,161,(0,1)),(179.3,99,181,161,(0,1))]
A=build(keep)
d=json.load(open(drcf));need=[]
for u in d['unconnected_items']:
    it=u['items']
    m=re.search(r'\[([^\]]+)\]',it[0]['description'])
    if not m or m.group(1) not in ROUTE or len(it)<2:continue
    need.append((m.group(1),[(i['pos']['x'],i['pos']['y']) for i in it[:2]]))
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
        if not FONLY and o in(0,n) and o2 in(0,n):
            kk=(i,j,1-L);c=g+VCOST
            if kk not in par and c<best.get(kk,1e18):
                best[kk]=c;heapq.heappush(open_,(c+0.9*math.hypot(i-ci,j-cj),i,j,1-L,k))
    return None,None
def core(q):
    hw=q['hw']-TW['default']/2+1e-6;hh=q['hh']-TW['default']/2+1e-6
    if hw<0 or hh<0:return [cell(q['x'],q['y'])]
    i1,j1=cell(q['x']-hw,q['y']-hh);i2,j2=cell(q['x']+hw,q['y']+hh)
    cs=[(i,j) for i in range(i1,i2+1) for j in range(j1,j2+1) if abs(X0+i*G-q['x'])<=hw and abs(Y0+j*G-q['y'])<=hh]
    return cs or [cell(q['x'],q['y'])]
def pad_cells(q):
    i1,j1=cell(q['x']-q['hw'],q['y']-q['hh']);i2,j2=cell(q['x']+q['hw'],q['y']+q['hh'])
    cs=[(i,j) for i in range(i1,i2+1) for j in range(j1,j2+1) if abs(X0+i*G-q['x'])<=q['hw']+1e-9 and abs(Y0+j*G-q['y'])<=q['hh']+1e-9]
    return cs or [cell(q['x'],q['y'])]

# ---- differential pair routing: fat centre-line, then two offset lines ----
PAIRS=[tuple(x.split('|')) for x in os.environ['PAIRS'].split(',')]   # P|N
W1=float(os.environ.get('PW','0.28'));GAP=float(os.environ.get('PGAP','0.2'))
OFF=(W1+GAP)/2
def mid(a,b):return ((a['x']+b['x'])/2,(a['y']+b['y'])/2)
def offs(pts,d):
    out=[]
    for k,(x,y) in enumerate(pts):
        if k==0:dx,dy=pts[1][0]-x,pts[1][1]-y;nx,ny=-dy,dx;l=math.hypot(nx,ny);out.append((x+d*nx/l,y+d*ny/l));continue
        if k==len(pts)-1:dx,dy=x-pts[k-1][0],y-pts[k-1][1];nx,ny=-dy,dx;l=math.hypot(nx,ny);out.append((x+d*nx/l,y+d*ny/l));continue
        ax,ay=x-pts[k-1][0],y-pts[k-1][1];bx,by=pts[k+1][0]-x,pts[k+1][1]-y
        la,lb=math.hypot(ax,ay),math.hypot(bx,by);n1=(-ay/la,ax/la);n2=(-by/lb,bx/lb)
        mx,my=n1[0]+n2[0],n1[1]+n2[1];ml=math.hypot(mx,my);c=(mx*n1[0]+my*n1[1])/ml
        out.append((x+d*mx/ml/c,y+d*my/ml/c))
    return out
res={}
TWfat=2*W1+GAP
TW['default']=TWfat
for Pn,Nn in PAIRS:
    # ends: pads of P and N
    pp=sorted([q for q in pads if q['net']==Pn],key=lambda q:q['x']);nn_=[q for q in pads if q['net']==Nn]
    # find the two ends from the DRC pair list of net P
    pr=[(p1,p2) for net,(p1,p2) in need if net==Pn]
    if not pr:continue
    a=padat(pr[0][0],Pn);b=padat(pr[0][1],Pn)
    na=min(nn_,key=lambda q:math.hypot(q['x']-a['x'],q['y']-a['y']));nb=min(nn_,key=lambda q:math.hypot(q['x']-b['x'],q['y']-b['y']))
    m1=mid(a,na);m2=mid(b,nb)
    if os.environ.get('START'):m1=tuple(map(float,os.environ['START'].split(',')))
    # alias both nets to one owner id so the fat track passes over both pads of this pair
    idp=nid[Pn]
    c1=cell(*m1);c2=cell(*m2)
    if os.environ.get('BLOCK'):
        bx1,by1,bx2,by2=map(float,os.environ['BLOCK'].split(','))
        for L in(0,1):
            for kd in(0,1):
                A[L][kd][int((bx1-X0)/G):int((bx2-X0)/G)+1,int((by1-Y0)/G):int((by2-Y0)/G)+1]=-1
    PASS.clear()
    for dx in range(-8,9):
        for dy in range(-8,9):
            if math.hypot(dx*G,dy*G)<=0.45:PASS.add((c1[0]+dx,c1[1]+dy));PASS.add((c2[0]+dx,c2[1]+dy))
    k,par=astar(Pn,[c1],[c2],idp)
    if not k:
        if os.environ.get('DBG'):
            for nm,(cx,cy) in (('c2',c2),('c1',c1)):
                print(nm,m1 if nm=='c1' else m2)
                for dy in range(-16,17,2):
                    print(''.join('#' if A[0][0][cx+dx,cy+dy] not in (0,idp) else ('.' if (cx+dx,cy+dy) not in PASS else 'o') for dx in range(-30,31)))
        fails.append((Pn,Nn,'no path'));continue
    path=[];cur=k
    while cur is not None:path.append(cur);cur=par[cur]
    path.reverse()
    pts=[(X0+i*G,Y0+j*G) for i,j,L in path]
    # reduce to corner points
    cp=[pts[0]]
    for u in range(1,len(pts)-1):
        d1=(round(pts[u][0]-pts[u-1][0],3),round(pts[u][1]-pts[u-1][1],3));d2=(round(pts[u+1][0]-pts[u][0],3),round(pts[u+1][1]-pts[u][1],3))
        if d1!=d2:cp.append(pts[u])
    cp.append(pts[-1])
    o1=offs(cp,OFF);o2=offs(cp,-OFF)
    # which line serves P at end A: the one nearer pad a
    d1=math.dist(o1[0],(a['x'],a['y']));d2=math.dist(o2[0],(a['x'],a['y']))
    lineP,lineN=(o1,o2) if d1<=d2 else (o2,o1)
    def emit(line,net,pa,pb):
        pl=([] if os.environ.get('START') else [(pa['x'],pa['y'])])+line+[(pb['x'],pb['y'])]
        print('line',net,[tuple(round(v,3) for v in q) for q in line[:3]])
        for u in range(len(pl)-1):
            SEG.append(((pl[u][0],pl[u][1],0),(pl[u+1][0],pl[u+1][1],0),net))
        return sum(math.dist(pl[u],pl[u+1]) for u in range(len(pl)-1))
    lp=emit(lineP,Pn,a,b);ln=emit(lineN,Nn,na,nb)
    res[(Pn,Nn)]=(round(lp,2),round(ln,2),round(abs(lp-ln),2))
    # stamp fat path
    for u in range(len(cp)-1):
        m=max(2,int(math.dist(cp[u],cp[u+1])/0.05))
        for q in range(m+1):
            x=cp[u][0]+(cp[u+1][0]-cp[u][0])*q/m;y=cp[u][1]+(cp[u+1][1]-cp[u][1])*q/m
            r=CLR+TWfat;paint(A[0][0],x-r,y-r,x+r,y+r,idp);paint(A[0][1],x-r,y-r,x+r,y+r,idp)
    nid[Nn]=nid[Nn]
TW['default']=W1
def sg(s):
    (x1,y1,L),(x2,y2,_),nm=s
    if (round(x1,3),round(y1,3))==(round(x2,3),round(y2,3)):return ''
    return f'\t(segment\n\t\t(start {x1:.3f} {y1:.3f})\n\t\t(end {x2:.3f} {y2:.3f})\n\t\t(width {W1})\n\t\t(layer "F.Cu")\n\t\t(net {code[nm]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
add=''.join(sg(s) for s in SEG)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
print('pairs',res,'fails',fails)
