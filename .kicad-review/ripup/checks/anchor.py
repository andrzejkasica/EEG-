import re,sys,math
sys.path.insert(0,sys.argv[2]); from pads import pads
P=sys.argv[1]; s=open(P).read(); nets=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s))
zones=[]
for z in re.findall(r'\n\t\(zone(.*?)\n\t\)',s,re.S):
    nn=re.search(r'\(net_name "([^"]*)"',z); L=re.findall(r'"([FB]\.Cu|In\d\.Cu)"',re.search(r'\(layers? ([^)]*)\)',z).group(1))
    pr=int((re.search(r'\(priority (\d+)',z) or [0,0])[1]); poly=[(float(a),float(b)) for a,b in re.findall(r'\(xy ([\d\.\-]+) ([\d\.\-]+)\)',z.split('(polygon')[1])] if '(polygon' in z else []
    zones.append((nn.group(1) if nn else '',L,pr,poly,'keepout' in z))
def inside(p,poly):
    x,y=p;c=False
    for i in range(len(poly)):
        x1,y1=poly[i];x2,y2=poly[i-1]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def anchored(n,p,L):
    own=[pr for (zn,ZL,pr,poly,k) in zones if zn==n and L in ZL and inside(p,poly)]
    if not own: return False
    top=max(own)
    if any(zn not in (n,'') and L in ZL and inside(p,poly) and pr>top for (zn,ZL,pr,poly,k) in zones): return False
    if any(k and L in ZL and inside(p,poly) for (zn,ZL,pr,poly,k) in zones if zn==''): return False
    return True
items=[] # (net, layers, kind, geom)
for m in re.finditer(r'\(segment\s*\(start ([\d\.\-]+) ([\d\.\-]+)\)\s*\(end ([\d\.\-]+) ([\d\.\-]+)\)\s*\(width ([\d\.]+)\)\s*\(layer "([^"]+)"\)\s*\(net (\d+)',s):
    x1,y1,x2,y2,w=map(float,m.groups()[:5]); items.append((nets[m.group(7)],[m.group(6)],'T',(x1,y1,x2,y2,w)))
for a,b,n in re.findall(r'\(via\s*\(at ([\d\.\-]+) ([\d\.\-]+)\)\s*\(size [^)]*\)\s*\(drill [^)]*\)\s*\(layers[^)]*\)\s*\(net (\d+)',s):
    items.append((nets[n],['F.Cu','B.Cu','In1.Cu','In2.Cu'],'V',(float(a),float(b),.25)))
for ref,L in pads(P).items():
    for q in L:
        if not q['net']: continue
        lay=['F.Cu','B.Cu','In1.Cu','In2.Cu'] if q['typ']=='thru_hole' else [q['layer']]
        items.append((q['net'],lay,'P',(q['x'],q['y'],q['w']/2,q['h']/2,ref+'.'+q['p'])))
def pts(it):
    k,g=it[2],it[3]
    if k=='T': return [(g[0],g[1]),(g[2],g[3])]
    return [(g[0],g[1])]
def touch(a,b):
    if a[0]!=b[0] or not set(a[1])&set(b[1]): return False
    def near(p,it,tol):
        k,g=it[2],it[3]
        if k=='T':
            x1,y1,x2,y2,w=g; dx,dy=x2-x1,y2-y1;L2=dx*dx+dy*dy;t=0 if L2==0 else max(0,min(1,((p[0]-x1)*dx+(p[1]-y1)*dy)/L2))
            return math.hypot(p[0]-x1-t*dx,p[1]-y1-t*dy)<=w/2+tol
        if k=='V': return math.hypot(p[0]-g[0],p[1]-g[1])<=g[2]+tol
        return abs(p[0]-g[0])<=g[2]+tol and abs(p[1]-g[1])<=g[3]+tol
    return any(near(p,b,0.01) for p in pts(a)) or any(near(p,a,0.01) for p in pts(b))
plane={'GND','GND_PRI','+3V3','+5V','+5V_PRI','-2V5','+2V5'}
from collections import defaultdict
bynet=defaultdict(list)
for it in items:
    if it[0] in plane: bynet[it[0]].append(it)
for n,L in bynet.items():
    par=list(range(len(L)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for i in range(len(L)):
        for j in range(i+1,len(L)):
            if touch(L[i],L[j]): par[f(i)]=f(j)
    comps=defaultdict(list)
    for i,it in enumerate(L): comps[f(i)].append(it)
    for c in comps.values():
        ok=False
        for it in c:
            for lay in it[1]:
                for p in pts(it):
                    if anchored(n,p,lay): ok=True;break
                if ok:break
            if ok:break
        if not ok: print('UNANCHORED',n,[ (it[2],it[3][-1] if it[2]=='P' else tuple(round(v,2) for v in it[3][:2])) for it in c][:6])
print('done')
