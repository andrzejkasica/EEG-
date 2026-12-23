"""V2 U3: R18 GND via clear of the MOSI B.Cu track; reference labels of the moved parts onto free spots."""
from kipy import KiCad
from kipy.board_types import Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
near=lambda p,x,y:abs(p.x/1e6-x)<.01 and abs(p.y/1e6-y)<.01
upd=[];add=[]
for v in b.get_vias():
    if near(v.position,151.45,123.0): v.position=V(151.6,123.3); upd.append(v)
for t in b.get_tracks():
    if near(t.end,151.45,123.0):
        t.end=V(151.3,123.0); upd.append(t)
        n=Track(); n.net=t.net; n.layer=t.layer; n.width=t.width; n.start=V(151.3,123.0); n.end=V(151.6,123.3); add.append(n)
assert len(upd)==2,len(upd)
c=b.begin_commit()
try: b.update_items(upd); b.create_items(add); b.push_commit(c,'V2 R18 GND via')
except Exception: b.drop_commit(c); raise
b.refill_zones()
for f in b.get_footprints():
    r=f.reference_field.text.value
    if r in 'C31 C32 C33 C34 C35 C36 C37 C39 C41 C42 C43 C44 C45 C46 C47 C74 R13 R34 C63'.split():
        t=f.reference_field.text; print(r,L.Name(t.layer) if hasattr(t,'layer') else '',t.position.x/1e6,t.position.y/1e6,'visible',f.reference_field.visible,t.attributes.size.x/1e6)
