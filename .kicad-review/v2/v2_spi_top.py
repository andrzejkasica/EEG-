"""V2: R15 (CS), R16 (START), R38 (SCK) and TP6 to F.Cu; their three signal vias removed; CS-START pitch widened to 1.4 mm."""
import copy,math,time
from kipy import KiCad
from kipy.board_types import Track,Via
from kipy.geometry import Vector2,Angle,PolygonWithHoles,PolyLine,PolyLineNode
from kipy.proto.board import board_types_pb2 as BT
k=KiCad(); b=k.get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6)); p=lambda v:(v.x/1e6,v.y/1e6); near=lambda a,c:math.dist(a,c)<.012
F,B=BT.BL_F_Cu,BT.BL_B_Cu
P={'R15':(147.0,123.7,-90,'+3V3'),'R16':(147.0,126.1,-90,'ADS_START'),'R38':(146.3,130.8,-90,'SPI1_SCK'),'TP6':(145.5,126.0,0,None)}
LBL={'R15':(148.35,123.7,90),'R16':(148.35,126.1,90),'R38':(146.3,132.3,0),'TP6':(144.35,126.0,90)}
fp=lambda:{f.reference_field.text.value:f for f in b.get_footprints()}
bot=[f for r,f in fp().items() if r in P and f.layer==B]
if bot: b.clear_selection(); b.add_to_selection(bot); k.run_action('pcbnew.InteractiveEdit.flip'); time.sleep(1.5); b.clear_selection()
A=fp(); upd=[];add=[];rm=[]; T=b.get_tracks(); vs=b.get_vias(); N={n.name:n for n in b.get_nets()}
for r,(x,y,a,top) in P.items():
    f=A[r]; assert f.layer==F,r; f.orientation=Angle.from_degrees(a); f.position=V((x,y))
    if top:
        q={d.net.name:d.position.y for d in f.definition.pads}
        if q[top]!=min(q.values()): f.orientation=Angle.from_degrees(a+180)
        q={d.net.name:d.position.y for d in f.definition.pads}; assert q[top]==min(q.values()),(r,q)
    t=(f.value_field if r=='TP6' else f.reference_field).text; t.position=V(LBL[r][:2]); t.attributes.angle=LBL[r][2]; upd.append(f)
def path(net,l,w,*q):
    for a,c in zip(q,q[1:]):
        t=Track(); t.net=N[net]; t.layer=l; t.width=round(w*1e6); t.start=V(a); t.end=V(c); add.append(t)
def drop(l,*q):
    for a,c in zip(q,q[1:]):
        t=[t for t in T if t.layer==l and (near(p(t.start),a) and near(p(t.end),c) or near(p(t.start),c) and near(p(t.end),a))]; assert len(t)==1,(a,c,len(t)); rm.append(t[0])
def via(a): v=[v for v in vs if near(p(v.position),a)]; assert len(v)==1,a; return v[0]
def newvia(net,q): d=copy.deepcopy(via((146.05,121.45)).proto); d.ClearField('id'); v=Via(proto=d); v.net=N[net]; v.position=V(q); add.append(v)
# SCK
drop(F,(143.6,121.9),(145.5,121.9),(145.9,122.3),(145.9,128.95),(146.7,129.75)); drop(B,(145.9,126.6),(145.9,128.4)); drop(B,(145.9,126.6),(146.752,126.6)); rm.append(via((145.9,126.6)))
path('SPI1_SCK',F,.2,(143.6,121.9),(145.1,121.9),(145.5,122.3),(145.5,128.55),(146.7,129.75)); path('SPI1_SCK',F,.2,(146.3,129.35),(146.3,130.2025))
# CS
drop(F,(143.712,119.95),(146.25,119.95),(146.8,120.5),(146.8,128.5),(147.55,129.25),(150.05,129.25)); drop(B,(146.8,124.9),(145.998,124.9)); rm.append(via((146.8,124.9)))
path('ADS_CS',F,.2,(143.712,119.95),(145.75,119.95),(146.3,120.5),(146.3,128.5),(147.05,129.25),(150.05,129.25)); path('ADS_CS',F,.2,(146.3,124.2975),(147.0,124.2975))
# START
drop(F,(142.675,119.25),(146.9,119.25),(147.5,119.85),(147.5,128.0),(148.25,128.75),(150.25,128.75)); drop(B,(147.5,123.7),(148.403,123.7)); rm.append(via((147.5,123.7)))
path('ADS_START',F,.2,(142.675,119.25),(147.1,119.25),(147.7,119.85),(147.7,128.05),(148.4,128.75),(150.25,128.75)); path('ADS_START',F,.2,(147.0,125.5025),(147.7,125.5025))
# RESET
drop(F,(142.675,118.75),(147.5,118.75),(148.3,119.55),(148.3,127.15),(148.65,127.5),(151.25,127.5)); drop(B,(148.95,122.5),(148.3,121.85)); drop(B,(149.0,122.5),(149.002,122.5)); drop(B,(149.002,122.5),(148.95,122.5))
path('ADS_RESET',F,.2,(142.675,118.75),(147.6,118.75),(148.4,119.55),(148.4,127.15),(148.75,127.5),(151.25,127.5)); path('ADS_RESET',B,.2,(148.4,121.85),(149.0025,122.4525),(149.0025,122.5))
v=via((148.3,121.85)); v.position=V((148.4,121.85)); upd.append(v)
# supplies of the pull resistors
drop(B,(144.45,118.65),(144.45,124.55),(144.803,124.9)); path('+3V3',B,.25,(144.45,118.65),(144.45,121.7),(144.95,122.2),(147.0,122.2)); newvia('+3V3',(147.0,122.2)); path('+3V3',F,.25,(147.0,122.2),(147.0,123.1025))
newvia('GND',(147.0,127.65)); path('GND',F,.25,(147.0,126.6975),(147.0,127.65))
v=via((146.05,121.45)); v.position=V((145.7,121.3)); upd.append(v)
z=next(z for z in b.get_zones() if z.name=='SPI_NO_FINGER'); pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(q))) for q in((145.7,122.4),(146.1,122.4),(146.1,125.3),(145.7,125.3))]; pl.closed=True
G=PolygonWithHoles(); G.outline=pl; o=z.proto.outline.polygons; del o[:]; o.append(G.proto); upd.append(z)
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd); b.create_items(add); b.push_commit(c,'V2 R15 R16 R38 TP6 on top')
except Exception: b.drop_commit(c); raise
b.refill_zones()
