"""V2 step 3: direct -2V5 return from the reference caps to U3 pins 23/25 (tongue in the B.Cu ring + via)."""
import copy
from kipy import KiCad
from kipy.board_types import Via
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
PN=[(156.4,152),(160.3,152),(160.3,138),(164.4,137.6),(164.4,114.6),(153,114.6),(153,125.05),(157.3,125.05),(157.3,127.35),(158.95,127.35),(158.95,125.05),(161.75,125.05),(161.75,129.2),(159.7,129.2),(159.7,130.5),(160.95,130.5),(160.95,131.35),(161.75,131.35),(161.75,134.95),(157.6,134.95),(157.6,147.2),(156.4,147.6)]
z=next(z for z in b.get_zones() if z.name=='B_PWR_N2V5')
pl=PolyLine()
for q in PN: pl.append(PolyLineNode.from_point(V(*q)))
pl.closed=True; g=PolygonWithHoles(); g.outline=pl
del z.proto.outline.polygons[:]; z.proto.outline.polygons.append(g.proto)
p=copy.deepcopy(next(v for v in b.get_vias() if v.net.name=='-2V5').proto); p.ClearField('id'); v=Via(proto=p); v.position=V(158.0,126.0)
c=b.begin_commit()
try: b.update_items([z]); b.create_items([v]); b.push_commit(c,'V2 direct VREFN return')
except Exception: b.drop_commit(c); raise
b.refill_zones()
