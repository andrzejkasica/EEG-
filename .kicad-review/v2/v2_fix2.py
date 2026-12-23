"""V2 fix 2: R39 GND via out of the control ribbon; +3V3 link there is now carried by B_PWR_3V3."""
from kipy import KiCad
from kipy.board_types import Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
at=lambda p,x,y:abs(p.x/1e6-x)<.01 and abs(p.y/1e6-y)<.01
nets={n.name:n for n in b.get_nets()}
v=[v for v in b.get_vias() if at(v.position,147.5,118.25)]; assert len(v)==1; v[0].position=V(147.6,117.2)
old={((148.4,116.7),(148.4,117.0)),((148.4,117.0),(147.75,117.65)),((147.75,117.65),(145.45,117.65)),((145.45,117.65),(144.45,118.65))}
rm=[t for t in b.get_tracks() if t.layer==L.BL_B_Cu and ((t.net.name=='+3V3' and any((at(t.start,*a) and at(t.end,*c)) or (at(t.start,*c) and at(t.end,*a)) for a,c in old)) or (t.net.name=='GND' and at(t.end,147.5,118.25)))]
assert len(rm)==5,len(rm)
add=[]
for a,c in(((147.5,119.0025),(147.5,117.3)),((147.5,117.3),(147.6,117.2))):
    t=Track(); t.net=nets['GND']; t.layer=L.BL_B_Cu; t.width=250000; t.start=V(*a); t.end=V(*c); add.append(t)
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(v); b.create_items(add); b.push_commit(c,'V2 R39 GND via')
except Exception: b.drop_commit(c); raise
b.refill_zones()
