"""Live board: copper gap from each via to the nearest SMD pads (hand soldering). viapads.py [max_gap_mm]"""
import math,sys
from collections import Counter
from kipy import KiCad
from kipy.proto.board.board_types_pb2 import BoardLayer as L
lim=float(sys.argv[1]) if len(sys.argv)>1 else .5
b=KiCad().get_board(); P=[]
for f in b.get_footprints():
    r=f.reference_field.text.value
    for p in f.definition.pads:
        if p.pad_type!=2 and p.padstack.drill.diameter.x: continue
        c=p.padstack.copper_layers[0]; P.append((r,p.number,p.net.name,p.position.x/1e6,p.position.y/1e6,c.size.x/1e6,c.size.y/1e6,p.padstack.angle.degrees,'B' if c.layer==L.BL_B_Cu or L.BL_B_Cu in p.padstack.layers and L.BL_F_Cu not in p.padstack.layers else 'F'))
T=b.get_tracks(); rows=[]
for v in b.get_vias():
    x,y=v.position.x/1e6,v.position.y/1e6; d=v.padstack.copper_layers[0].size.x/1e6; h=v.padstack.drill.diameter.x/1e6
    for r,n,net,px,py,w,hh,a,s in P:
        t=math.radians(a); dx,dy=x-px,y-py; u=abs(dx*math.cos(t)-dy*math.sin(t)); q=abs(dx*math.sin(t)+dy*math.cos(t))
        e=math.hypot(max(0,u-w/2),max(0,q-hh/2)); g=e-d/2
        if g<lim: rows.append((round(g,2),round(e-h/2,2),r+'.'+n,net,'same' if net==v.net.name else 'OTHER '+v.net.name,(round(x,2),round(y,2)),d,s))
rows.sort(); print(len(P),'smd pads;',len(rows),'pairs under',lim)
for r in rows: print(*r)
print('same-net gaps',sorted(Counter(math.floor(r[0]*10)/10 for r in rows if r[4]=='same').items()))
print('same-net by net',Counter(r[3] for r in rows if r[4]=='same').most_common(6))
