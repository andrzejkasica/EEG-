"""V2 hand soldering: thermal relief on GND pads that joined the top pour solid; six vias moved to >= 0.2 mm from pads."""
import math
from kipy import KiCad
from kipy.board_types import Track
from kipy.geometry import Vector2
from kipy.proto.board import board_types_pb2 as BT
b=KiCad().get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6)); p=lambda v:(v.x/1e6,v.y/1e6); near=lambda a,c:math.dist(a,c)<.01
REF={'C31','C32','C33','C34','C39','D4','R43','U4','U5','U8','U9'}|{f'C{i}' for i in range(64,73)}
fps=[f for f in b.get_footprints() if f.reference_field.text.value in REF]; assert len(fps)==len(REF)==20
for f in fps: f.proto.overrides.zone_connection=BT.ZCS_THERMAL
T=b.get_tracks(); vs=b.get_vias(); upd=[];add=[];rm=[]
F,B=BT.BL_F_Cu,BT.BL_B_Cu
def via(net,a,c):
    v=[v for v in vs if v.net.name==net and near(p(v.position),a)]; assert len(v)==1,a; v[0].position=V(c); upd.append(v[0]); return v[0]
def drop(a,c,l=F):
    t=[t for t in T if t.layer==l and (near(p(t.start),a) and near(p(t.end),c) or near(p(t.start),c) and near(p(t.end),a))]; assert len(t)==1,(a,c); rm.append(t[0]); return t[0]
def path(net,l,w,*q):
    for a,c in zip(q,q[1:]):
        t=Track(); t.net=net; t.layer=l; t.width=round(w*1e6); t.start=V(a); t.end=V(c); add.append(t)
v=via('GND',(154.3,139.75),(154.5,140.0)); path(v.net,F,.3,(154.5,138.975),(154.5,140.0))
v=via('Net-(D3-K)',(147.4,153.1),(147.2,152.75)); drop((147.4,153.1),(147.4,152.4)); path(v.net,F,.3,(147.2,152.75),(147.2,152.4))
drop((146.4,154.1),(147.4,153.1),B); drop((146.4,157.6),(146.4,154.1),B); path(v.net,B,.3,(146.4,157.6),(146.4,153.55),(147.2,152.75))
v=via('+3V3',(126.9,113.45),(127.05,113.5)); drop((126.9,114.095),(126.9,113.45)); path(v.net,F,.25,(126.9,114.095),(126.9,113.65),(127.05,113.5))
v=via('GND',(136.9,130.6),(136.9,130.7)); drop((136.9,129.9),(136.9,130.6)); path(v.net,F,.25,(136.9,129.9),(136.9,130.7))
v=via('GND',(151.55,121.0),(151.5,121.025)); drop((152.45,121.025),(151.55,121.0)); path(v.net,F,.3,(152.45,121.025),(151.5,121.025))
v=via('GND',(151.6,123.3),(151.6,123.4)); drop((151.3,123.0),(151.6,123.3)); drop((150.798,123.0),(151.3,123.0)); path(v.net,F,.25,(150.7975,123.0),(151.2,123.0),(151.6,123.4))
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd+fps); b.create_items(add); b.push_commit(c,'V2 hand soldering')
except Exception: b.drop_commit(c); raise
b.refill_zones()
