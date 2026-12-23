"""V2: GND between BIASOUT and E_BIAS, no dead-end GND finger between SCK and CS, redundant -2V5 track at C36 removed."""
import copy
from kipy import KiCad
from kipy.board_types import Via,Zone
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6)); near=lambda p,x,y:abs(p.x/1e6-x)<.01 and abs(p.y/1e6-y)<.01
g=next(v for v in b.get_vias() if v.net.name=='GND'); add=[]
for x in(166.4,171.2):
    q=copy.deepcopy(g.proto); q.ClearField('id'); v=Via(proto=q); v.position=V(x,144.355); add.append(v)
rm=[t for t in b.get_tracks() if t.net.name=='-2V5' and near(t.start,160.75,119.4) and near(t.end,160.75,120.5)]; assert len(rm)==1
q=copy.deepcopy(next(z for z in b.get_zones() if z.name=='U7_BODY').proto); q.ClearField('id'); q.name='SPI_NO_FINGER'
print(str(q.rule_area_settings).replace('\n',' '))
pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(*p))) for p in((146.15,122.2),(146.55,122.2),(146.55,125.2),(146.15,125.2))]; pl.closed=True
P=PolygonWithHoles(); P.outline=pl; del q.outline.polygons[:]; q.outline.polygons.append(P.proto); add.append(Zone(proto=q))
c=b.begin_commit()
try: b.remove_items(rm); b.create_items(add); b.push_commit(c,'V2 polish')
except Exception: b.drop_commit(c); raise
b.refill_zones()
