"""V2 fix 1: DRC clean-up after v2_edit.py (via nudges, GND for R39/R40, thermal reliefs)."""
import copy
from kipy import KiCad
from kipy.board_types import Via,Track
from kipy.geometry import Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer as L, ZoneConnectionStyle as ZC
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
nets={n.name:n for n in b.get_nets()}
at=lambda p,x,y:abs(p.x/1e6-x)<.01 and abs(p.y/1e6-y)<.01
upd=[];add=[]
def mv(x,y,X,Y):
    n=0
    for v in b.get_vias():
        if at(v.position,x,y): v.position=V(X,Y); upd.append(v); n+=1
    for t in b.get_tracks():
        c=False
        if at(t.start,x,y): t.start=V(X,Y); c=True
        if at(t.end,x,y): t.end=V(X,Y); c=True
        if c: upd.append(t)
    assert n==1
mv(158.5,136.85,158.5,136.74); mv(161.2,131.0,161.25,130.95)
g=next(v for v in b.get_vias() if v.net.name=='GND')
for x,y in((141.4,123.75),(147.5,118.25)):
    p=copy.deepcopy(g.proto); p.ClearField('id'); v=Via(proto=p); v.position=V(x,y); add.append(v)
def tr(*pts):
    for a,c in zip(pts,pts[1:]):
        t=Track(); t.net=nets['GND']; t.layer=L.BL_B_Cu; t.width=250000; t.start=V(*a); t.end=V(*c); add.append(t)
tr((142.3025,123.0),(142.3025,123.45),(142.0,123.75),(141.4,123.75)); tr((147.5,119.0025),(147.5,118.25))
for z in b.get_zones():
    if z.name in('B_PWR_3V3','B_PWR_5V','B_5V_PRI','B_PWR_N2V5','B_PWR_2V5','B_GND'):
        c=z.proto.copper_settings.connection; print(z.name,ZC.Name(c.zone_connection),c.thermal_spokes)
        if z.name in('B_PWR_3V3','B_PWR_5V','B_5V_PRI'):
            c.zone_connection=ZC.ZCS_THERMAL; c.thermal_spokes.width.value_nm=500000; c.thermal_spokes.gap.value_nm=250000; upd.append(z)
c=b.begin_commit()
try: b.update_items(upd); b.create_items(add); b.push_commit(c,'V2 DRC clean-up')
except Exception: b.drop_commit(c); raise
b.refill_zones()
