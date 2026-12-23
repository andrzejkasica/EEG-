"""V2-spi2: last label moves on the live board (also in route.py)."""
from kipy import KiCad
from kipy.geometry import Vector2
b=KiCad().get_board(); A={f.reference_field.text.value:f for f in b.get_footprints()}; u=[]
for r,(x,y,a) in {'R18':(149.9,126.3,0),'C9':(145.7,118.45,0)}.items():
    t=A[r].reference_field.text; t.position=Vector2.from_xy(round(x*1e6),round(y*1e6)); t.attributes.angle=a; u.append(A[r])
c=b.begin_commit(); b.update_items(u); b.push_commit(c,'V2-spi2 labels'); b.save()
