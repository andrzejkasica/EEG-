"""V2: S-G-P-S -> S-G-G-S. Edits the board open in KiCad through the API, as one undo step."""
import copy
from kipy import KiCad
from kipy.board_types import Zone,Via,Track
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board()
V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
Z={z.name:z for z in b.get_zones()}
nets={n.name:n for n in b.get_nets()}
def clone(src,name,net,layer,prio,pts):
    p=copy.deepcopy(Z[src].proto); p.ClearField('id'); p.ClearField('filled_polygons'); p.filled=False
    p.name=name; p.priority=prio; del p.layers[:]; p.layers.append(layer)
    z=Zone(proto=p)
    z.proto.copper_settings.net.CopyFrom(nets[net].proto)
    if pts: z.proto.outline.CopyFrom(outline(pts))
    return z
def outline(pts):
    pl=PolyLine()
    for q in pts: pl.append(PolyLineNode.from_point(V(*q)))
    pl.closed=True
    g=PolygonWithHoles(); g.outline=pl
    from kipy.proto.common.types.base_types_pb2 import PolySet
    s=PolySet(); s.polygons.append(g.proto); return s
P3V3=[(124.6,102),(129,102),(129,110),(131.9,110),(131.9,119.6),(136.6,119.6),(136.6,104.8),(148.9,104.8),(148.9,101.8),(151.4,101.8),(151.4,109.1),(149.4,110),(149.4,120.2),(143.5,120.4),(143.5,131.7),(147.9,131.7),(147.9,135.2),(145.9,136.4),(124.6,136.4)]
P5V=[(127,139.6),(129,137.4),(139.2,137.4),(139.2,143.2),(137.2,144.4),(137.2,149.3),(135.2,149.3),(134,143.8),(127,143.4)]
P5P=[(112.3,111),(114,111),(114,126.6),(116.2,126.6),(116.2,140.5),(116.9,141),(116.9,143),(114.9,143),(113.4,141.4),(113.4,133.2),(107.6,133.2),(107.6,126.6),(112.3,126.6)]
PN=[(156.4,152),(160.3,152),(160.3,138),(164.4,137.6),(164.4,114.6),(153,114.6),(153,125.05),(161.75,125.05),(161.75,129.2),(159.7,129.2),(159.7,130.5),(160.95,130.5),(160.95,131.35),(161.75,131.35),(161.75,134.95),(157.6,134.95),(157.6,147.2),(156.4,147.6)]
PP=[(155.85,125.3),(161.5,125.3),(161.5,134.65),(157.3,134.65),(157.3,146.9),(155.2,146.9),(155.2,134),(155.85,134)]
PF=[(154.2,125.45),(161.9,125.45),(161.9,134.4),(154.2,134.4)]
new=[clone('B_U3_2V5','B_PWR_3V3','+3V3',L.BL_B_Cu,1,P3V3),
 clone('B_U3_2V5','B_PWR_5V','+5V',L.BL_B_Cu,1,P5V),
 clone('In2_5V_PRI','B_5V_PRI','+5V_PRI',L.BL_B_Cu,1,P5P),
 clone('B_U3_2V5','B_PWR_N2V5','-2V5',L.BL_B_Cu,3,PN),
 clone('B_U3_2V5','B_PWR_2V5','+2V5',L.BL_B_Cu,2,PP),
 clone('B_U3_2V5','F_U3_N2V5','-2V5',L.BL_F_Cu,2,PF),
 clone('In1_GND_PRI','In2_GND_PRI','GND_PRI',L.BL_In2_Cu,0,None)]
rm=[Z[n] for n in('In2_5V_PRI','In2_PWR_3V3','In2_PWR_5V','In2_PWR_N2V5','In2_SPI_GND','B_U3_2V5')]
vias=b.get_vias(); near=lambda a,x,y:abs(a.x-x*1e6)<2000 and abs(a.y-y*1e6)<2000
miso=[v for v in vias if v.net.name=='SPI1_MISO' and near(v.position,143.85,121.25)]
tr=[]
for t in b.get_tracks():
    if t.net.name=='SPI1_MISO':
        e=[(t.start.x/1e6,t.start.y/1e6),(t.end.x/1e6,t.end.y/1e6)]
        if any(abs(x-143.85)<.01 and abs(y-121.25)<.01 for x,y in e): tr.append(t); print('del',e,t.layer)
assert len(miso)==1 and tr
def via(net,x,y):
    p=copy.deepcopy(next(v for v in vias if v.net.name==net).proto); p.ClearField('id'); v=Via(proto=p); v.position=V(x,y); return v
def track(net,layer,w,*pts):
    o=[]
    for a,c in zip(pts,pts[1:]):
        t=Track(); t.net=nets[net]; t.layer=layer; t.width=round(w*1e6); t.start=V(*a); t.end=V(*c); o.append(t)
    return o
add=[via('SPI1_MISO',141.4,121.25),via('GND',141.4,119.9),via('-2V5',161.2,131.0),via('-2V5',158.5,136.85)]
add+=track('SPI1_MISO',L.BL_F_Cu,.2,(142.675,121.25),(141.4,121.25))
add+=track('SPI1_MISO',L.BL_B_Cu,.2,(141.4,121.25),(142.0,121.25),(143.75,123.0),(143.85,123.1),(143.85,131.25))
add+=track('-2V5',L.BL_F_Cu,.25,(158.25,135.662),(158.25,136.6),(158.5,136.85),(158.75,136.6),(158.75,135.662))
c=b.begin_commit()
try:
    b.remove_items(rm+miso+tr); r=b.create_items(new+add); print('created',len(r),'of',len(new+add)); b.push_commit(c,'V2 stackup: In2 to GND, rails to outer layers')
except Exception: b.drop_commit(c); raise
b.refill_zones()
for z in b.get_zones(): print(z.name,z.net.name if z.net else '',list(z.layers),z.priority)
