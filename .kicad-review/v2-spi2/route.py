"""V2-spi2: placement and routing of the STM32-ADS1299 bundle with SPI on F.Cu only (START and DRDY hop once). Undoable, does not save."""
import copy,math,time
from kipy import KiCad
from kipy.board_types import Track,Via
from kipy.geometry import Vector2,Angle
from kipy.proto.board import board_types_pb2 as BT
k=KiCad(); b=k.get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6)); p=lambda v:(v.x/1e6,v.y/1e6); near=lambda a,c:math.dist(a,c)<.02
F,B=BT.BL_F_Cu,BT.BL_B_Cu
# ref: centre, pad net, wanted pad position (picks the rotation)
P={'C3':((139.5,127.4),'+3V3',(139.98,127.4)),'C1':((142.1,127.6),'+3V3',(141.325,127.6)),'C2':((131.7,127.75),'+3V3',(131.7,127.27)),
'Y1':((134.45,128.64),'/STM32/RCC_OSC_OUT',(135.55,127.79)),'C48':((130.6,129.6),'/STM32/RCC_OSC_IN',(131.375,129.6)),'C49':((137.3,128.565),'/STM32/RCC_OSC_OUT',(137.3,127.79)),'R14':((150.95,126.7),'Net-(U3-CLK)',(150.95,127.3)),
'R15':((148.2,119.5),'ADS_CS',(148.2,120.1)),'R17':((148.2,122.1),'ADS_RESET',(148.2,121.5)),'R39':((150.3,120.0),'SPI1_MOSI',(150.3,119.4)),'R18':((150.3,123.1),'ADS_PWDN',(150.3,123.7)),
'R16':((145.0,125.6),'ADS_START',(145.0,125.0)),'R38':((145.4,128.9),'SPI1_SCK',(146.0,128.9)),'R40':((140.2,130.8),'SPI1_MISO',(140.2,130.2)),
'TP5':((146.5,133.45),'ADS_DRDY',(146.5,133.45)),'TP6':((146.7,126.3),'SPI1_SCK',(146.7,126.3))}
fp=lambda:{f.reference_field.text.value:f for f in b.get_footprints()}
assert next(q for q in fp()['U1'].definition.pads if q.number=='36').net.name=='SPI1_MOSI','board not remapped'
bot=[f for r,f in fp().items() if r in P and r!='R14' and f.layer==B]
if bot: b.clear_selection(); b.add_to_selection(bot); k.run_action('pcbnew.InteractiveEdit.flip'); time.sleep(1.5); b.clear_selection()
A=fp(); upd=[];add=[];rm=[]; T=b.get_tracks(); vs=b.get_vias(); N={n.name:n for n in b.get_nets()}
for r,(c,net,want) in P.items():
    f=A[r]; assert f.layer==(B if r=='R14' else F),r; f.position=V(c)
    w=[(q.position.x/1e6-c[0],q.position.y/1e6-c[1]) for q in f.definition.pads if q.net.name==net]
    for a in(0,90,180,270):
        t=math.radians(a)
        if any(math.dist((x*math.cos(t)+y*math.sin(t),y*math.cos(t)-x*math.sin(t)),(want[0]-c[0],want[1]-c[1]))<.06 for x,y in w): break
    else: raise SystemExit(('rotation',r,w))
    if a: f.orientation=Angle.from_degrees(f.orientation.degrees+(a-360 if a>180 else a))
    for q in f.definition.pads: q.proto.pad_stack.angle.value_degrees%=360
    if r in('R16','R17','R38','R39','R40','R18'): f.proto.overrides.zone_connection=BT.ZCS_THERMAL
    upd.append(f)
def path(net,l,w,*q):
    for a,c in zip(q,q[1:]):
        t=Track(); t.net=N[net]; t.layer=l; t.width=round(w*1e6); t.start=V(a); t.end=V(c); add.append(t)
tmpl=next(v for v in vs if v.net.name=='GND' and v.padstack.copper_layers[0].size.x==500000)
def via(net,q): d=copy.deepcopy(tmpl.proto); d.ClearField('id'); v=Via(proto=d); v.net=N[net]; v.position=V(q); add.append(v)
SPI=('SPI1_MOSI','SPI1_MISO','SPI1_SCK','ADS_CS','ADS_START','ADS_RESET','ADS_PWDN','ADS_DRDY','/STM32/RCC_OSC_IN','/STM32/RCC_OSC_OUT')
rm+=[t for t in T if t.net.name in SPI]+[v for v in vs if v.net.name in SPI]
DV=[('GND',q) for q in((141.275,129.5),(136.9,130.7),(147.0,127.65),(147.6,117.2),(145.7,121.3),(145.45,129.7),(140.75,112.55),(145.4,112.55),(150.1,126.0),(151.6,123.4),(142.375,128.525),(131.825,128.23),(129.825,129.6))]+[('+3V3',q) for q in((147.0,122.2),(140.825,128.525),(131.825,127.27))]
for net,q in DV:
    v=[v for v in vs if v.net.name==net and math.dist(p(v.position),q)<.03]; assert len(v)==1,(net,q); rm+=v
DT=[(138.75,125.675,138.75,127.25),(140.375,129.5,141.275,129.5),(136.6,129.6,136.9,129.9),(136.9,129.9,136.9,130.7),(134.2,128.23,132.6,128.23),(132.6,128.23,131.825,128.23),(142.375,127.6,142.375,128.525),(147.0,126.698,147.0,127.65),(147.5,119.002,147.5,117.3),(147.5,117.3,147.6,117.2),(142.3,123.0,142.3,123.45),(142.3,123.45,142.0,123.75),(142.0,123.75,141.4,123.75),
(150.798,123.0,151.2,123.0),(151.2,123.0,151.6,123.4),(139.25,125.675,139.25,127.25),(139.25,127.25,140.48,127.25),(140.48,127.25,140.825,127.595),(140.825,127.595,140.825,127.6),(140.825,127.6,140.825,128.525),(147.0,122.2,147.0,123.103),(144.45,118.65,144.45,121.7),(144.45,121.7,144.95,122.2),(144.95,122.2,147.0,122.2),(132.6,127.27,131.825,127.27),(133.25,125.675,133.25,126.62),(133.25,126.62,132.6,127.27)]
for x in DT:
    t=[t for t in T if t.net.name in('GND','+3V3') and any(near(p(m),x[:2]) and near(p(n),x[2:]) for m,n in((t.start,t.end),(t.end,t.start)))]
    if len(t)!=1: print('track not found',x,len(t))
    rm+=t
rm+=[t for t in T if t.net.name=='GND' and t.layer==F and near(p(t.end),(129.825,129.6)) or t.net.name=='GND' and near(p(t.start),(129.825,129.6))]
rm+=[t for t in T if t.net.name=='Net-(U3-CLK)' and t.layer==B]
rm+=[z for z in b.get_zones() if z.name=='SPI_NO_FINGER']
s=.2
path('SPI1_MOSI',F,s,(139.25,114.325),(139.25,112.0),(139.65,111.6),(150.6,111.6),(151.0,112.0),(151.0,126.45),(151.3,126.75),(152.338,126.75))
path('ADS_PWDN',F,s,(139.75,114.325),(139.75,112.5),(140.15,112.1),(149.2,112.1),(149.6,112.5),(149.6,126.85),(149.9,127.15),(151.4,127.15),(151.5,127.25),(152.338,127.25))
path('ADS_RESET',F,s,(140.25,114.325),(140.25,113.0),(140.65,112.6),(148.5,112.6),(148.9,113.0),(148.9,127.15),(149.25,127.5),(151.25,127.5),(151.5,127.75),(152.338,127.75))
path('ADS_CS',F,s,(140.75,114.325),(140.75,113.5),(141.15,113.1),(147.1,113.1),(147.5,113.5),(147.5,128.5),(148.25,129.25),(150.05,129.25),(150.15,129.35),(151.4,129.35),(151.5,129.25),(152.338,129.25))
path('SPI1_SCK',F,s,(142.675,117.75),(143.6,117.75),(144.05,118.2),(146.3,118.2),(146.7,118.6),(146.7,129.05),(147.4,129.75),(152.338,129.75))
path('ADS_START',F,s,(142.675,118.25),(143.55,118.25),(144.0,118.7),(145.5,118.7),(145.9,119.1),(145.9,127.4)); via('ADS_START',(145.9,127.4)); path('ADS_START',B,s,(145.9,127.4),(146.7,128.2),(148.2,128.2)); via('ADS_START',(148.2,128.2))
path('ADS_START',F,s,(148.2,128.2),(148.75,128.75),(150.25,128.75),(150.5,129.0),(151.25,129.0),(151.5,128.75),(152.338,128.75))
path('SPI1_MISO',F,s,(137.75,125.675),(137.75,126.55),(138.1,126.9),(138.1,129.1),(138.5,129.5),(142.6,129.5),(144.47,131.37),(151.3,131.37),(151.42,131.25),(152.338,131.25))
path('ADS_DRDY',F,s,(142.675,123.75),(143.45,123.75),(143.9,124.2),(143.9,128.6)); via('ADS_DRDY',(143.9,128.6)); path('ADS_DRDY',B,s,(143.9,128.6),(143.9,132.2)); via('ADS_DRDY',(143.9,132.2)); path('ADS_DRDY',F,s,(143.9,132.2),(145.15,133.45),(151.35,133.45),(151.55,133.25),(152.338,133.25))
# stubs of the pull resistors
path('ADS_CS',F,s,(147.5,120.1),(148.2,120.1)); path('ADS_RESET',F,s,(148.2,121.5),(148.9,121.5)); path('SPI1_MOSI',F,s,(150.3,119.4),(151.0,119.4)); path('ADS_PWDN',F,s,(149.6,123.7),(150.3,123.7))
path('ADS_START',F,s,(145.0,125.0),(145.9,125.0)); path('SPI1_SCK',F,s,(146.0,128.9),(146.55,128.9)); path('SPI1_SCK',F,s,(146.55,128.9),(146.7,129.05)) if 0 else None; path('SPI1_SCK',F,s,(146.55,128.9),(146.7,128.9)); path('SPI1_MISO',F,s,(140.2,129.5),(140.2,130.2))
via('+3V3',(148.2,118.0)); path('+3V3',F,.25,(148.2,118.0),(148.2,118.9)); path('+3V3',B,.25,(145.5,118.0),(148.2,118.0))
via('GND',(150.3,121.55)); path('GND',F,.25,(150.3,120.6),(150.3,122.5)); via('GND',(148.2,123.65)); path('GND',F,.25,(148.2,122.7),(148.2,123.65)); via('GND',(145.0,127.1)); path('GND',F,.25,(145.0,126.2),(145.0,127.1))
via('GND',(144.8,129.8)); path('GND',F,.25,(144.8,128.9),(144.8,129.8)); via('GND',(140.2,132.3)); path('GND',F,.25,(140.2,131.4),(140.2,132.3))
for q in((143.0,114.3),(146.4,114.6),(144.9,121.0),(150.3,125.0)): via('GND',q)
path('Net-(U3-CLK)',B,s,(150.95,127.3),(150.95,128.25))
# crystal, C1-C3
O='/STM32/RCC_OSC_'
path(O+'IN',F,.15,(135.25,125.675),(135.25,126.445),(134.45,127.245),(134.45,128.99),(133.95,129.49)); path(O+'IN',F,s,(133.95,129.49),(131.375,129.49)); path(O+'OUT',F,s,(135.75,125.675),(135.75,127.79),(137.3,127.79))
via('GND',(136.75,130.5)); path('GND',F,.25,(135.55,129.49),(135.74,129.49),(136.75,130.5)); path('GND',F,.25,(137.3,129.34),(137.3,129.95),(136.75,130.5))
via('GND',(128.925,129.6)); path('GND',F,.25,(129.825,129.6),(128.925,129.6))
path('+3V3',F,.25,(133.25,125.675),(133.25,126.3),(132.7,126.85),(132.12,126.85),(131.7,127.27),(130.925,127.27)); via('+3V3',(130.925,127.27)); path('GND',F,.25,(133.35,128.23),(131.7,128.23),(130.925,128.23)); via('GND',(130.925,128.23))
path('GND',F,.25,(138.75,125.675),(138.75,127.13),(139.02,127.4)); path('+3V3',F,.25,(139.25,125.675),(139.25,126.57),(139.98,127.3),(139.98,127.4),(141.325,127.4),(141.325,128.525)); via('+3V3',(141.325,128.525))
path('GND',F,.25,(142.875,127.6),(142.875,128.525)); via('GND',(142.875,128.525))
LBL={'R15':(147.1,120.3,90),'R17':(147.1,123.0,90),'R39':(149.3,117.4,90),'R18':(149.9,126.3,0),'C9':(145.7,118.45,0),'C3':(140.0,128.45,0),'C8':(130.6,125.1,0),'R16':(143.7,125.6,90),'C4':(145.9,122.5,90),'C1':(142.0,126.2,0),'C2':(131.3,126.35,0),'C49':(138.5,129.4,90),'R40':(141.6,130.9,90),'R38':(146.0,130.75,0),'Y1':(134.43,131.7,90)}
for r,(x,y,a) in LBL.items():
    t=A[r].reference_field.text; t.position=V((x,y)); t.attributes.angle=a
    if r not in P: upd.append(A[r])
for r,(x,y,a) in {'TP5':(146.6,132.15,0),'TP6':(147.4,125.0,0)}.items(): t=A[r].value_field.text; t.position=V((x,y)); t.attributes.angle=a
u={};rm=[u.setdefault(x.id.value,x) for x in rm if x.id.value not in u]
c=b.begin_commit()
try: b.remove_items(rm); b.update_items(upd); b.create_items(add); b.push_commit(c,'V2-spi2 routing')
except Exception: b.drop_commit(c); raise
b.refill_zones()
