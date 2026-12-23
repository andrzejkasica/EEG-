"""V2 step 2b: MOSI hop via 0.1 mm away from ADS_PWDN; CS jog starts before the START jog."""
from kipy import KiCad
from kipy.geometry import Vector2
b=KiCad().get_board(); V=lambda q:Vector2.from_xy(round(q[0]*1e6),round(q[1]*1e6))
at=lambda p,q:abs(p.x/1e6-q[0])<.006 and abs(p.y/1e6-q[1])<.006
M={'SPI1_MOSI':{(150.9,126.55):(150.9,126.45),(151.1,126.75):(151.2,126.75)},
   'ADS_CS':{(150.35,129.25):(150.05,129.25),(150.45,129.35):(150.15,129.35)}}
upd=[];hit=0
for v in b.get_vias():
    if v.net.name=='SPI1_MOSI' and at(v.position,(150.9,126.55)): v.position=V((150.9,126.45)); upd.append(v)
assert len(upd)==1
for t in b.get_tracks():
    ch=False
    for o,q in M.get(t.net.name,{}).items():
        if at(t.start,o): t.start=V(q); ch=True; hit+=1
        elif at(t.end,o): t.end=V(q); ch=True; hit+=1
    if ch: upd.append(t)
print('ends moved',hit); assert hit==8,hit
c=b.begin_commit()
try: b.update_items(upd); b.push_commit(c,'V2 MOSI hop / CS jog')
except Exception: b.drop_commit(c); raise
b.refill_zones()
