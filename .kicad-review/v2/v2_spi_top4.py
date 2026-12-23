"""V2: ADS_RESET via (148.40, 121.85) -> (148.40, 121.70), 0.2 mm+ from R17."""
import math
from kipy import KiCad
from kipy.geometry import Vector2
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6)); n=lambda v,x,y:math.dist((v.x/1e6,v.y/1e6),(x,y))<.01
v=[v for v in b.get_vias() if n(v.position,148.4,121.85)]; T=[t for t in b.get_tracks() if t.net.name=='ADS_RESET' and t.layer==34]
v[0].position=V(148.4,121.7); u=v; assert len(v)==1 and len(T)==2
for t in T:
    for e in('start','end'):
        q=getattr(t,e)
        if n(q,148.4,121.85): setattr(t,e,V(148.4,121.7))
        elif n(q,149.0025,122.4525): setattr(t,e,V(149.0025,122.3025))
c=b.begin_commit(); b.update_items(u+T); b.push_commit(c,'V2 RESET via'); b.refill_zones()
