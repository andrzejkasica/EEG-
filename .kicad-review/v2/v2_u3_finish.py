"""V2 U3: short -2V5 return for C42 under the VREFP track, wider pour above C47, labels of moved parts to free spots."""
import copy,math
from kipy import KiCad
from kipy.board_types import Track,Via
from kipy.geometry import Vector2,Angle
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
nets={n.name:n for n in b.get_nets()}; add=[]
src=next(v for v in b.get_vias() if v.net.name=='SPI1_MISO')
for x,y in((158.02,119.4),(160.75,119.4)):
    q=copy.deepcopy(src.proto); q.ClearField('id'); v=Via(proto=q); v.net=nets['-2V5']; v.position=V(x,y); add.append(v)
def tr(layer,w,a,c):
    t=Track(); t.net=nets['-2V5']; t.layer=layer; t.width=round(w*1e6); t.start=V(*a); t.end=V(*c); add.append(t)
tr(L.BL_B_Cu,.5,(158.02,119.4),(160.75,119.4)); tr(L.BL_F_Cu,.3,(160.75,119.4),(160.75,120.5))
z=next(z for z in b.get_zones() if z.name=='F_N2V5_N')
for n in z.proto.outline.polygons[0].outline.nodes:
    if n.point.y_nm==115100000: n.point.y_nm=114300000
c=b.begin_commit(); b.update_items([z]); b.create_items(add); b.push_commit(c,'V2 C42 return'); b.refill_zones()
# labels: boxes in mm
M='C31 C32 C33 C34 C35 C36 C37 C39 C41 C42 C43 C44 C45 C46 C47 C74 R13 R34 C63'.split()
H=.8; box=lambda cx,cy,w,h:(cx-w/2,cy-h/2,cx+w/2,cy+h/2); ob=[]
fps=b.get_footprints()
def bb(items,m):
    for r in b.get_item_bounding_box(items):
        if r: ob.append((r.pos.x/1e6-m,r.pos.y/1e6-m,(r.pos.x+r.size.x)/1e6+m,(r.pos.y+r.size.y)/1e6+m))
pads=[p for f in fps for p in f.definition.pads if f.layer==L.BL_F_Cu or p.padstack.drill.diameter.x>0]
for p in pads:
    s=p.padstack.copper_layers[0].size; a=math.radians(p.padstack.angle.degrees)
    w=abs(s.x*math.cos(a))+abs(s.y*math.sin(a)); h=abs(s.x*math.sin(a))+abs(s.y*math.cos(a)); ob.append(box(p.position.x/1e6,p.position.y/1e6,w/1e6+.3,h/1e6+.3))
for v in b.get_vias(): ob.append(box(v.position.x/1e6,v.position.y/1e6,.62,.62))
from kipy.board_types import BoardText
bb([t for t in b.get_text() if isinstance(t,BoardText) and t.layer==L.BL_F_SilkS],.1)
for f in fps:
    r=f.reference_field
    if r.text.layer==L.BL_F_SilkS and r.visible and r.text.value not in M:
        t=r.text; w=len(t.value)*t.attributes.size.x/1e6*.95; h=t.attributes.size.y/1e6*1.2
        if abs(t.attributes.angle%180-90)<1: w,h=h,w
        ob.append(box(t.position.x/1e6,t.position.y/1e6,w+.1,h+.1))
    if f.layer==L.BL_F_Cu:
        for s in f.definition.shapes:
            if s.layer==L.BL_F_SilkS:
                q=[getattr(s,k) for k in('start','end') if hasattr(s,k)]
                if len(q)==2: ob.append((min(p.x for p in q)/1e6-.17,min(p.y for p in q)/1e6-.17,max(p.x for p in q)/1e6+.17,max(p.y for p in q)/1e6+.17))
hit=lambda a:any(a[0]<o[2] and o[0]<a[2] and a[1]<o[3] and o[1]<a[3] for o in ob)
upd=[];far=[]
for f in sorted((f for f in fps if f.reference_field.text.value in M),key=lambda f:f.reference_field.text.value):
    t=f.reference_field.text; X,Y=f.position.x/1e6,f.position.y/1e6; n=len(t.value); best=None
    for ang in(0,90):
        w,h=(n*H*.95,H*1.2) if ang==0 else (H*1.2,n*H*.95)
        for i in range(-50,51):
            for j in range(-50,51):
                x,y=X+i*.1,Y+j*.1; d=math.hypot(i*.1,j*.1)+(.3 if ang else 0)
                if (best is None or d<best[0]) and not hit(box(x,y,w,h)): best=(d,x,y,ang,w,h)
    if best is None: far.append(t.value); f.reference_field.visible=False; upd.append(f); continue
    d,x,y,ang,w,h=best; ob.append(box(x,y,w+.1,h+.1)); a=t.attributes; a.size=Vector2.from_xy(800000,800000); a.stroke_width=120000; a.angle=ang; a.horizontal_alignment=2; a.vertical_alignment=2; a.keep_upright=True
    t.attributes=a; t.position=V(x,y); upd.append(f); print(t.value,round(d,1),end='  ')
print('\nhidden',far); c=b.begin_commit(); b.update_items(upd); b.push_commit(c,'V2 labels')
