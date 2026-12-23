"""V2: GND via for the pour pocket beside R38; C4 and DRDY labels."""
import copy
from kipy import KiCad
from kipy.board_types import Via
from kipy.geometry import Vector2
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
A={f.reference_field.text.value:f for f in b.get_footprints()}
A['C4'].reference_field.text.position=V(145.9,123.4); A['TP5'].value_field.text.position=V(143.7,130.35)
g=next(v for v in b.get_vias() if v.net.name=='GND' and v.padstack.copper_layers[0].size.x==500000); d=copy.deepcopy(g.proto); d.ClearField('id'); v=Via(proto=d); v.position=V(145.45,129.7)
c=b.begin_commit()
try: b.update_items([A['C4'],A['TP5']]); b.create_items([v]); b.push_commit(c,'V2 GND via at R38')
except Exception: b.drop_commit(c); raise
b.refill_zones()
