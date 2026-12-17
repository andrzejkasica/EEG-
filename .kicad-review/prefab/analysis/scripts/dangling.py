import sys,math,re
sys.path.insert(0,'/home/andrzej/Documents/Repos/EEG-/.kicad-review/stitch/scripts')
from via_check import load,pt_seg,pad_dist
items,drills,fps,zones=load(sys.argv[1])
segs=[(n,lays[0],g,d) for k,n,lays,g,d in items if k=='seg']
vias=[(n,g) for k,n,lays,g,d in items if k=='via']
pads=[(n,lays,g,d) for k,n,lays,g,d in items if k=='pad']
bad=[];short=[]
for n,L,g,d in segs:
    if math.hypot(g[1][0]-g[0][0],g[1][1]-g[0][1])<0.05: short.append(d)
    for e in g[:2]:
        ok=any(m==n and l==L and (h is not g) and (pt_seg(e[0],e[1],h[0],h[1])<1e-3) for m,l,h,dd in segs)
        ok=ok or any(m==n and math.hypot(e[0]-v[0],e[1]-v[1])<v[2] for m,v in vias)
        ok=ok or any(m==n and L in ls and pad_dist(e[0],e[1],p)<=1e-3 for m,ls,p,dd in pads)
        if not ok: bad.append((e,d))
print('dangling track ends:',len(bad))
for b in bad: print(' ',b)
print('segments <0.05 mm:',len(short),short[:5])
# vias with only one connection and not in any same-net fill
