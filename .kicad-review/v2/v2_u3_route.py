"""V2: final U3 placement (option C) and supply/reference routing with no supply via under the U3 body. Does not save."""
import copy
from kipy import KiCad
from kipy.board_types import Track,Via,Zone
from kipy.geometry import Vector2,Angle,PolygonWithHoles,PolyLine,PolyLineNode
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
F,B=L.BL_F_Cu,L.BL_B_Cu
T={'C74':(159.6,121.275,90),'C36':(161.15,121.275,90),'C41':(159.4,118.1,90),'C43':(156.03,120.725,90),'C34':(152.45,121.8,-90),'C32':(162.65,120.8,90),'C31':(164.15,120.8,90),
'C35':(156.3,138.65,-90),'C46':(157.85,138.65,-90),'C37':(159.4,138.65,-90),'C45':(157.5,141.62,-90),'R13':(155.6,141.25,-90)}
fps={f.reference_field.text.value:f for f in b.get_footprints()}; upd=[]
for r,(x,y,a) in T.items():
    f=fps[r]; assert f.layer==F,r+' not on top: run v2_place_trial.py first'
    f.orientation=Angle.from_degrees(a); f.position=V(x,y); upd.append(f)
nets={n.name:n for n in b.get_nets()}; A='/ANALOG_IN/'
p=lambda v:(v.x/1e6,v.y/1e6); near=lambda a,c:abs(a[0]-c[0])<.01 and abs(a[1]-c[1])<.01
rm=[]
full={A+'VREFP',A+'VCAP3',A+'VCAP4',A+'BIASOUT',A+'BIASINV','Net-(U3-CLKSEL)'}
oldv=[(157.4,132.9),(159.3,127.1),(157.0,130.65),(161.2,129.825),(161.25,130.95),(158.0,126.0)]
for t in b.get_tracks():
    n=t.net.name; s,e=p(t.start),p(t.end); ys=(s[1],e[1]); xs=(s[0],e[0]); k=False
    if n in full: k=not(n==A+'BIASOUT' and min(xs)>165.5)
    elif n==A+'E_BIAS' and t.layer==F and max(xs)<162: k=True
    elif n=='+2V5' and max(ys)<146.2 and min(xs)>151: k=not(t.layer==F and 134<min(ys) and max(xs)<157.8 and max(ys)<135.7)
    elif n=='-2V5' and max(ys)<145 and min(xs)>151:
        k=not(t.layer==F and min(ys)>124.3 and max(ys)<135.7 and min(xs)>154 and not any(near(s,o) or near(e,o) for o in oldv))
    elif n=='+3V3' and ((t.layer==B and min(xs)>154) or any(near(q,o) for q in(s,e) for o in((154.75,134.3),(155.55,138.9),(155.55,138.895),(153.6,138.9)))): k=True
    if k: rm.append(t)
# items of an earlier run of this script
mine=[(163.35,123.2),(162.6,118.9),(164.1,118.9),(152.5,116.9),(151.55,121.0),(162.65,118.9),(164.15,118.9)]
for t in b.get_tracks():
    s,e=p(t.start),p(t.end)
    if (t.net.name=='GND' and any(near(e,o) for o in mine)) or (t.net.name=='+3V3' and any(near(e,o) for o in((153.6,141.3),(154.15,141.85),(155.6,141.85)))): rm.append(t)
rm+=[z for z in b.get_zones() if z.name in('F_N2V5_N','F_N2V5_S')]
rm+=[v for v in b.get_vias() if (v.net.name=='GND' and any(near(p(v.position),o) for o in mine)) or v.net.name==A+'VREFP']
for v in b.get_vias():
    if near(p(v.position),(151.625,123.0)): v.position=V(151.45,123.0); upd.append(v)
for t in b.get_tracks():
    if near(p(t.end),(151.625,123.0)): t.end=V(151.45,123.0); upd.append(t)
for v in b.get_vias():
    q=p(v.position); n=v.net.name
    if (n in('+2V5','-2V5') and q[0]>151 and q[1]<145) or (n=='+3V3' and near(q,(154.75,134.3))) or (n=='GND' and near(q,(163.25,122.5))): rm.append(v)
add=[]
def tr(net,w,*P,layer=F):
    for a,c in zip(P,P[1:]):
        t=Track(); t.net=nets[net]; t.layer=layer; t.width=round(w*1e6); t.start=V(*a); t.end=V(*c); add.append(t)
def via(net,x,y):
    q=copy.deepcopy(next(v for v in b.get_vias() if v.net.name=='SPI1_MISO').proto); q.ClearField('id'); v=Via(proto=q); v.net=nets[net]; v.position=V(x,y); add.append(v)
P2,N2='+2V5','-2V5'
# north
tr(P2,.25,(160.75,124.338),(160.75,123.4),(161.1,123.05),(161.15,122.05)); via(P2,161.1,123.05)
tr(P2,.25,(159.25,124.338),(159.25,123.4),(159.6,123.05),(159.6,122.05)); tr(P2,.25,(159.75,124.338),(159.75,123.2),(159.6,123.05)); via(P2,159.6,123.05)
tr(P2,.3,(161.15,121.85),(164.15,121.85))
tr(N2,.2,(160.25,124.338),(160.25,123.3),(160.375,123.175),(160.375,120.5)); tr(N2,.3,(159.6,120.5),(161.15,120.5))
tr(N2,.25,(154.25,124.338),(154.25,123.9),(153.6,123.25),(153.0,123.25),(152.45,122.7)); tr(N2,.2,(153.225,123.25),(153.225,121.0),(153.475,120.75),(154.0,120.75)); tr(N2,.3,(158.02,120.65),(158.02,119.2))
tr(A+'VREFP',.25,(158.25,124.338),(158.25,122.25)); tr(A+'VREFP',.2,(158.25,122.25),(158.81,121.69),(158.81,119.64),(159.4,119.05))
tr(A+'VCAP4',.2,(157.25,124.338),(157.235,123.0),(157.235,118.015),(157.65,117.6))
# south
tr(P2,.25,(156.75,135.662),(156.75,136.72),(156.55,136.92),(156.3,137.17),(156.3,137.875)); via(P2,156.55,136.92)
tr(P2,.25,(159.25,135.662),(159.25,136.82),(159.35,136.92),(159.4,137.875)); via(P2,159.35,136.92)
tr(N2,.2,(158.75,135.662),(158.75,136.6),(158.625,136.725),(158.625,139.425)); tr(N2,.3,(157.85,139.425),(159.4,139.425)); tr(N2,.3,(156.3,139.425),(156.3,140.6))
tr(A+'VCAP3',.2,(157.25,135.662),(157.25,137.5),(157.075,137.675),(157.075,140.42),(157.5,140.845)); tr(A+'VCAP3',.2,(157.25,137.5),(157.85,137.875))
tr('Net-(U3-CLKSEL)',.2,(155.75,135.662),(155.75,136.65),(155.5,136.9),(155.5,140.55),(155.6,140.65))
tr('+3V3',.3,(153.6,137.0),(153.6,141.3),(154.15,141.85),(155.6,141.85))
tr(A+'BIASINV',.2,(160.25,135.662),(160.25,137.45),(160.5,137.7),(160.5,139.175),(160.925,139.6))
tr(A+'E_BIAS',.15,(160.75,135.662),(160.75,136.75),(161.25,137.25),(161.25,138.45),(161.2,138.5))
tr(A+'BIASOUT',.2,(161.25,135.662),(161.25,136.5),(161.8475,137.0975),(161.8475,138.4),(162.475,139.0275),(162.475,140.575),(165.61,143.71))
for x,y in((158.0,143.45),(158.9,143.45)): via(N2,x,y)
for x,y in((163.35,123.2),(162.65,118.9),(164.15,118.9),(152.5,116.9),(151.55,121.0)): via('GND',x,y)
tr('GND',.4,(162.65,120.025),(162.65,118.9)); tr('GND',.4,(164.15,120.025),(164.15,118.9)); tr('GND',.4,(152.5,117.925),(152.5,116.9)); tr('GND',.3,(152.45,121.025),(151.55,121.0))
# zones
Z={z.name:z for z in b.get_zones()}
def shape(z,pts):
    pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(*q))) for q in pts]; pl.closed=True
    g=PolygonWithHoles(); g.outline=pl; del z.proto.outline.polygons[:]; z.proto.outline.polygons.append(g.proto)
shape(Z['B_PWR_2V5'],[(155.6,146.9),(157.3,146.9),(157.3,137.8),(160.4,137.8),(161.0,137.2),(161.0,124.2),(161.6,123.6),(161.6,122.5),(159.1,122.5),(159.1,136.3),(155.6,136.3)])
shape(Z['B_PWR_N2V5'],[(156.4,152),(160.3,152),(160.3,142.9),(157.6,142.9),(157.6,147.2),(156.4,147.6)])
def new(name,pts):
    q=copy.deepcopy(Z['F_U3_N2V5'].proto); q.ClearField('id'); q.ClearField('filled_polygons'); q.filled=False; q.name=name; z=Zone(proto=q); shape(z,pts); add.append(z)
new('F_N2V5_N',[(151.8,118.9),(153.2,118.9),(153.2,115.1),(161.8,115.1),(161.8,121.1),(153.1,121.1),(153.1,120.1),(151.8,120.1)])
new('F_N2V5_S',[(156.0,138.7),(159.95,138.7),(159.95,144.0),(156.0,144.0)])
print('remove',len(rm),'add',len(add))
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd+[Z['B_PWR_2V5'],Z['B_PWR_N2V5']]); b.create_items(add); b.push_commit(c,'V2 U3 supplies on top, no vias under chip')
except Exception: b.drop_commit(c); raise
b.refill_zones()
