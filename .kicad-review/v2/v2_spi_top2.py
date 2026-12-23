"""V2: after v2_spi_top: R38 thermal relief, R16 GND by its track only, labels, keepout clear of TP6."""
from kipy import KiCad
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
from kipy.proto.board import board_types_pb2 as BT
b=KiCad().get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6))
A={f.reference_field.text.value:f for f in b.get_footprints()}
A['R38'].proto.overrides.zone_connection=BT.ZCS_THERMAL; A['R16'].proto.overrides.zone_connection=BT.ZCS_NONE
for r,fld,q,a in(('R15','r',(148.35,123.7),90),('R16','r',(148.35,126.4),90),('R38','r',(146.3,132.6),0),('C4','r',(145.7,123.4),90),('TP6','v',(144.1,126.1),90),('TP5','v',(143.6,130.6),0)):
    t=(A[r].value_field if fld=='v' else A[r].reference_field).text; t.position=V(q); t.attributes.angle=a
z=next(z for z in b.get_zones() if z.name=='SPI_NO_FINGER'); pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(q))) for q in((145.7,122.4),(146.1,122.4),(146.1,124.6),(145.7,124.6))]; pl.closed=True
G=PolygonWithHoles(); G.outline=pl; o=z.proto.outline.polygons; del o[:]; o.append(G.proto)
c=b.begin_commit()
try: b.update_items([A[r] for r in('R15','R16','R38','C4','TP5','TP6')]+[z]); b.push_commit(c,'V2 SPI labels and pad reliefs')
except Exception: b.drop_commit(c); raise
b.refill_zones()
