import sys,math
sys.path.insert(0,'/home/andrzej/Documents/Repos/EEG-/.kicad-review/stitch/scripts')
sys.path.insert(0,'/tmp/claude-1000/s/199616982835/scratchpad/prefab/scripts')
from via_check import load,pip,pt_seg,pad_dist
from useredit import FILLS, items
HS=['U3','U2','U6','Y1','U7','J1','J2','J3','J4','J5']
rows=[]
for k,n,lays,g,desc in items:
    if k!='pad' or n not in ('GND','GND_PRI') or 'F.Cu' not in lays: continue
    ref=desc.split()[1].split('.')[0]
    fz=[(nm,poly,E) for nm,zn,lay,poly,E in FILLS if zn==n and lay=='F.Cu']
    import math as M
    a=M.radians(g['rot']); c=[]
    for sx,sy in ((1,1),(1,-1),(-1,1),(-1,-1)):
        lx,ly=sx*0.35*g['w'],sy*0.35*g['h']
        X=g['x']+lx*M.cos(a)+ly*M.sin(a); Y=g['y']-lx*M.sin(a)+ly*M.cos(a)
        c.append(any(pip(X,Y,poly) for nm,poly,E in fz))
    inside=sum(c)
    # nearest fill edge to pad edge
    dmin=min(min(pad_dist(a[0],a[1],g) for a,b in E) for nm,poly,E in fz)
    rows.append((ref in HS, desc, 'corners in fill %d/4'%inside, round(dmin,3)))
for r in sorted(rows):
    if r[0] or r[1].split()[1] in ('U1.18','C3.2','C4.2','C8.2','C14.2','U9.15','U3.51','Y1.4'): print(r)
