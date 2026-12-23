"""V2 fix 3: remove the orphaned +3V3 via at (148.4, 116.7)."""
from kipy import KiCad
b=KiCad().get_board()
v=[v for v in b.get_vias() if v.net.name=='+3V3' and abs(v.position.x/1e6-148.4)<.01 and abs(v.position.y/1e6-116.7)<.01]; assert len(v)==1
c=b.begin_commit(); b.remove_items(v); b.push_commit(c,'V2 remove orphan via'); b.refill_zones()
