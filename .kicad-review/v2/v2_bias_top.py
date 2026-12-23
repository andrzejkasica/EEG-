"""V2: E_BIAS on F.Cu from U3.62 between the C63 pads to J4.19 (no via); +5V_PRI edge nick; odd-angle tracks to 45 degrees."""
import math
from kipy import KiCad
from kipy.board_types import Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6)); p=lambda v:(v.x/1e6,v.y/1e6)
near=lambda q,o:abs(q[0]-o[0])<.01 and abs(q[1]-o[1])<.01
EB='/ANALOG_IN/E_BIAS'; rm=[];add=[];upd=[]
def tr(like,pts):
    for a,c in zip(pts,pts[1:]):
        t=Track(); t.net=like.net; t.layer=like.layer; t.width=like.width; t.start=V(*a); t.end=V(*c); add.append(t)
for v in b.get_vias():
    q=p(v.position)
    if v.net.name==EB: assert near(q,(161.2,138.5)); rm.append(v)
    if v.net.name=='GND' and near(q,(162.5,141.75)): v.position=V(164.2,141.2); upd.append(v)
    if v.net.name=='GND_PRI' and near(q,(108.45,126.8)): v.position=V(108.45,126.7); upd.append(v)
assert len(rm)==1 and len(upd)==2
for t in b.get_tracks():
    s,e=p(t.start),p(t.end); n=t.net.name
    if n==EB and t.layer==L.BL_B_Cu and near(e,(165.71,143.01)) or n==EB and near(s,(165.71,143.01)): rm.append(t)
    elif n==EB and near(s,(161.25,138.45)):
        rm.append(t); tr(t,[(161.25,138.45),(161.7,138.9),(161.7,141.1),(165.6,145.0),(174.16,145.0),(175.45,143.71)])
    else:
        dx,dy=e[0]-s[0],e[1]-s[1]; m=min(abs(dx),abs(dy))
        if m>.03 and abs(abs(dx)-abs(dy))>.004:
            # diagonal first from the start point, then straight into the end point
            tr(t,[s,(s[0]+math.copysign(m,dx),s[1]+math.copysign(m,dy)),e]); rm.append(t); print('45:',n,s,e)
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd); b.create_items(add); b.push_commit(c,'V2 E_BIAS on top, 45 degree clean-up')
except Exception: b.drop_commit(c); raise
b.refill_zones()
