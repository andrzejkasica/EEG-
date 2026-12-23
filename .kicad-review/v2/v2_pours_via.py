"""V2: GND stitching via (145.70, 112.55) -> (145.40, 112.55), off the B_PWR_3V3 edge."""
from kipy import KiCad
from kipy.geometry import Vector2
b=KiCad().get_board()
v=[v for v in b.get_vias() if v.net.name=='GND' and abs(v.position.x/1e6-145.7)<.01 and abs(v.position.y/1e6-112.55)<.01]; assert len(v)==1
assert not [t for t in b.get_tracks() if any(abs(p.x/1e6-145.7)<.01 and abs(p.y/1e6-112.55)<.01 for p in(t.start,t.end))]
v[0].position=Vector2.from_xy(145400000,112550000)
c=b.begin_commit(); b.update_items(v); b.push_commit(c,'V2 stitching via'); b.refill_zones()
