"""V2: C34.1 GND via to (151.60, 120.30): 0.2 mm from the pad and clear of SPI1_MOSI."""
import math
from kipy import KiCad
from kipy.geometry import Vector2
b=KiCad().get_board(); V=lambda x,y:Vector2.from_xy(round(x*1e6),round(y*1e6)); near=lambda v:math.dist((v.x/1e6,v.y/1e6),(151.5,121.025))<.01
v=[v for v in b.get_vias() if near(v.position)]; t=[t for t in b.get_tracks() if near(t.start) or near(t.end)]; assert len(v)==len(t)==1
v[0].position=V(151.6,120.3); t[0].start=V(152.325,121.025); t[0].end=V(151.6,120.3)
c=b.begin_commit(); b.update_items(v+t); b.push_commit(c,'V2 C34 via'); b.refill_zones()
