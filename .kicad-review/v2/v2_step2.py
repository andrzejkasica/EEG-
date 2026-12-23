"""V2 step 2: open the ADS control ribbon by 0.1 mm around the U3 CLK via (150.95, 128.25)."""
import copy
from kipy import KiCad
from kipy.board_types import Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
at=lambda p,q:abs(p.x/1e6-q[0])<.006 and abs(p.y/1e6-q[1])<.006
M={'ADS_RESET':{(148.3,127.25):(148.3,127.15),(148.65,127.6):(148.65,127.5),(151.35,127.6):(151.25,127.5)},
   'ADS_PWDN':{(149.3,127.05):(149.3,126.95),(149.5,127.25):(149.5,127.15)},
   'ADS_START':{(150.4,128.9):(150.5,129.0),(151.35,128.9):(151.25,129.0)}}
# last segment replaced by a polyline
R={'ADS_PWDN':((149.5,127.25),[(149.5,127.15),(151.4,127.15),(151.5,127.25),(152.338,127.25)]),
   'ADS_CS':((147.55,129.25),[(147.55,129.25),(150.35,129.25),(150.45,129.35),(151.4,129.35),(151.5,129.25),(152.338,129.25)])}
upd=[];rm=[];add=[];hit=0
for t in b.get_tracks():
    n=t.net.name
    if t.layer!=L.BL_F_Cu: continue
    if n in R and at(t.start,R[n][0]) and abs(t.end.x/1e6-152.338)<.006:
        rm.append(t); P=R[n][1]
        for a,c in zip(P,P[1:]):
            k=Track(); k.net=t.net; k.layer=t.layer; k.width=t.width; k.start=V(*a); k.end=V(*c); add.append(k)
        continue
    ch=False
    for o,q in M.get(n,{}).items():
        if at(t.start,o): t.start=V(*q); ch=True; hit+=1
        if at(t.end,o): t.end=V(*q); ch=True; hit+=1
    if ch: upd.append(t)
assert len(rm)==2 and hit==13,(len(rm),hit)
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd); b.create_items(add); b.push_commit(c,'V2 open ribbon at CLK via')
except Exception: b.drop_commit(c); raise
b.refill_zones()
