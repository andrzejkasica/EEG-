"""V2: +3V3 spur to R15's via removed; the via now lies inside B_PWR_3V3."""
from kipy import KiCad
b=KiCad().get_board(); t=[t for t in b.get_tracks() if t.net.name=='+3V3' and t.layer==34 and abs(t.start.y-118e6)<1e4 and abs(t.end.y-118e6)<1e4]; assert len(t)==1
c=b.begin_commit(); b.remove_items(t); b.push_commit(c,'V2 3V3 spur')
