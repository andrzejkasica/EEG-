"""V2 step 4: second GND_PRI via at C53, remove three leftover track pieces near U7.2 (after the user's U7/C53 edit)."""
import copy
from kipy import KiCad
from kipy.board_types import Via,Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
at=lambda p,q:abs(p.x/1e6-q[0])<.006 and abs(p.y/1e6-q[1])<.006
old=[((117.2,140.5),(117.2,140.55)),((117.2,140.5),(117.25,140.45)),((117.25,139.3),(117.25,140.45))]
rm=[t for t in b.get_tracks() if t.net.name=='GND_PRI' and t.layer==L.BL_F_Cu and any((at(t.start,a) and at(t.end,c)) or (at(t.start,c) and at(t.end,a)) for a,c in old)]
assert len(rm)==3,len(rm)
g=next(v for v in b.get_vias() if v.net.name=='GND_PRI')
p=copy.deepcopy(g.proto); p.ClearField('id'); v=Via(proto=p); v.position=V(116.35,138.0)
t=Track(); t.net=g.net; t.layer=L.BL_F_Cu; t.width=400000; t.start=V(116.35,139.3); t.end=V(116.35,138.0)
c=b.begin_commit()
try: b.remove_items(rm); b.create_items([v,t]); b.push_commit(c,'V2 GND_PRI via at C53, clean-up')
except Exception: b.drop_commit(c); raise
b.refill_zones()
