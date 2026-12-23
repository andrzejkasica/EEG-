"""V2: tidy pour outlines (straight edges, 45 degree corners, no edge through a foreign via). Without 'apply' it only checks."""
import sys,math
from kipy import KiCad
from kipy.geometry import Vector2,PolygonWithHoles,PolyLine,PolyLineNode
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6))
O={
'B_PWR_3V3':('B',[(125.4,102.2),(128.4,102.2),(128.9,102.7),(131.9,105.7),(131.9,119.3),(133.1,120.5),(136.0,120.5),(136.6,119.9),(136.6,106.6),(137.1,106.1),(148.4,106.1),(148.9,105.6),(148.9,102.2),(149.3,101.8),(151.0,101.8),(151.4,102.2),(151.4,108.7),(150.9,109.2),(140.1,109.2),(139.4,109.9),(140.1,110.6),(140.6,110.1),(145.68,110.1),(146.18,110.6),(146.18,118.6),(144.5,120.28),(144.5,122.5),(143.5,123.5),(143.5,131.8),(147.2,131.8),(147.8,132.4),(147.8,135.2),(146.8,136.2),(126.1,136.2),(125.6,135.7),(125.6,126.7),(124.9,126.0),(124.9,102.7)]),
'B_PWR_5V':('B',[(127.6,137.3),(138.4,137.3),(139.0,137.9),(139.0,143.0),(137.4,144.6),(137.4,148.7),(136.9,149.2),(135.5,149.2),(135.0,148.7),(135.0,144.4),(134.2,143.6),(127.6,143.6),(127.0,143.0),(127.0,137.9)]),
'B_5V_PRI':('B',[(112.8,110.9),(113.5,110.9),(114.0,111.4),(114.0,126.5),(114.8,127.3),(115.7,127.3),(116.2,127.8),(116.2,136.6),(115.7,137.1),(115.7,140.3),(116.7,141.3),(116.7,143.1),(116.2,143.6),(114.9,143.6),(113.4,142.1),(113.4,134.4),(112.5,133.5),(109.8,133.5),(109.4,133.1),(108.1,133.1),(107.6,132.6),(107.6,127.8),(108.1,127.3),(111.5,127.3),(112.3,126.5),(112.3,111.4)]),
'B_PWR_N2V5':('B',[(158.1,142.9),(158.8,142.9),(159.3,143.4),(159.3,151.3),(158.8,151.8),(157.1,151.8),(156.6,151.3),(156.6,150.7),(157.6,149.7),(157.6,143.4)]),
'B_PWR_2V5':('B',[(156.1,136.3),(158.6,136.3),(159.1,135.8),(159.1,123.0),(159.6,122.5),(161.1,122.5),(161.6,123.0),(161.6,137.3),(161.1,137.8),(157.9,137.8),(157.2,138.5),(157.2,146.2),(156.7,146.7),(156.1,146.7),(155.6,146.2),(155.6,136.8)]),
'F_N2V5_N':('F',[(154.2,114.3),(161.3,114.3),(161.8,114.8),(161.8,120.6),(161.3,121.1),(153.6,121.1),(153.6,120.6),(153.1,120.1),(152.2,120.1),(151.8,119.7),(151.8,119.3),(152.2,118.9),(153.3,118.9),(153.8,118.4),(153.8,114.7)]),
'F_N2V5_S':('F',[(156.4,138.7),(159.55,138.7),(159.95,139.1),(159.95,143.6),(159.55,144.0),(156.4,144.0),(156.0,143.6),(156.0,139.1)]),
'F_U3_N2V5':('F',[(156.25,125.45),(161.5,125.45),(161.9,125.85),(161.9,134.0),(161.5,134.4),(155.9,134.4),(155.9,133.4),(155.5,133.0),(154.6,133.0),(154.2,132.6),(154.2,126.9),(154.6,126.5),(155.2,126.5)])}
net={z.name:z.net.name for z in b.get_zones() if z.net}
def d(p,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1]; t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))); return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def inside(p,P):
    r=False
    for a,c in zip(P,P[1:]+P[:1]):
        if (a[1]>p[1])!=(c[1]>p[1]) and p[0]<a[0]+(p[1]-a[1])*(c[0]-a[0])/(c[1]-a[1]): r=not r
    return r
vias=[((v.position.x/1e6,v.position.y/1e6),v.padstack.copper_layers[0].size.x/2e6,v.net.name) for v in b.get_vias()]
for n,(l,P) in O.items():
    E=list(zip(P,P[1:]+P[:1]))
    odd=[(a,c) for a,c in E if not(abs(a[0]-c[0])<1e-6 or abs(a[1]-c[1])<1e-6 or abs(abs(a[0]-c[0])-abs(a[1]-c[1]))<1e-6)]
    nib=[(q,m) for q,r,m in vias if m!=net[n] and min(d(q,a,c) for a,c in E)<r+.249]
    own=[q for q,r,m in vias if m==net[n] and inside(q,P) and min(d(q,a,c) for a,c in E)<r]
    lost=[q for q,r,m in vias if m==net[n] and not inside(q,P)] if l=='B' else []
    print(n,'odd angles',odd,'| foreign vias on edge',nib,'| own on edge',own,'| own outside',lost)
if 'apply' in sys.argv:
    Z={z.name:z for z in b.get_zones()}; u=[]
    for n,(l,P) in O.items():
        pl=PolyLine(); [pl.append(PolyLineNode.from_point(V(*q))) for q in P]; pl.closed=True
        g=PolygonWithHoles(); g.outline=pl; z=Z[n]; del z.proto.outline.polygons[:]; z.proto.outline.polygons.append(g.proto); u.append(z)
    c=b.begin_commit()
    from kipy.board_types import Track
    from kipy.proto.board.board_types_pb2 import BoardLayer as L
    n={n.name:n for n in b.get_nets()}['-2V5']; k=[]
    if not any(t.net.name=='-2V5' and abs(t.end.y/1e6-127.2)<.01 for t in b.get_tracks()):
        t=Track(); t.net=n; t.layer=L.BL_F_Cu; t.width=250000; t.start=V(154.25,124.338); t.end=V(154.25,127.2); k=[t]   # pin 32 to the island
    try: b.update_items(u); k and b.create_items(k); b.push_commit(c,'V2 tidy pours')
    except Exception: b.drop_commit(c); raise
    b.refill_zones()
