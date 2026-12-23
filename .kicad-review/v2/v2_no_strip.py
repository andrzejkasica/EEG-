"""V2: rule area on F.Cu that blocks only the pour between ADS_CS and ADS_RESET (GND strip below R17)."""
import copy
from kipy import KiCad
from kipy.board_types import Zone
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
b=KiCad().get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6))
Z=b.get_zones(); assert not [z for z in Z if z.name=='R17_NO_POUR']
q=copy.deepcopy(next(z for z in Z if z.name=='U7_BODY').proto); q.ClearField('id'); q.name='R17_NO_POUR'
r=q.rule_area_settings; r.keepout_copper=True; r.keepout_vias=r.keepout_tracks=r.keepout_footprints=r.keepout_pads=False
pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(p))) for p in((147.5,118.5),(148.9,118.5),(148.9,127.15),(149.25,127.5),(150.95,127.5),(150.95,128.75),(147.75,128.75),(147.5,128.5))]; pl.closed=True
P=PolygonWithHoles(); P.outline=pl; del q.outline.polygons[:]; q.outline.polygons.append(P.proto); z=Zone(proto=q); assert list(z.layers)==[3]
c=b.begin_commit()
try: b.create_items([z]); b.push_commit(c,'V2 no pour below R17')
except Exception: b.drop_commit(c); raise
b.refill_zones()
