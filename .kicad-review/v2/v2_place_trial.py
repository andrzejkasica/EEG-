"""V2 trial placement: U3 decoupling to the top, next to its pins (TI ADS1299 layout figure). Placement only, does not save."""
import time
from kipy import KiCad
from kipy.geometry import Vector2,Angle
from kipy.proto.board.board_types_pb2 import BoardLayer as L
T={ # ref: x, y, rotation (all on F.Cu)
'C74':(159.6,121.575,90),'C36':(161.1,121.575,90),'C42':(158.02,121.425,90),'C41':(159.4,118.24,90),'C43':(156.1,120.725,90),
'C32':(162.6,120.8,90),'C31':(164.1,120.8,90),'C34':(152.5,121.8,-90),'C33':(152.5,118.7,-90),
'C35':(156.35,138.2,-90),'C46':(157.85,138.2,-90),'C37':(159.35,138.2,-90),'C39':(154.5,138.2,-90),
'C45':(157.85,141.3,-90),'R13':(155.6,141.0,-90),'R34':(161.25,137.7,0),'C63':(161.7,139.6,0)}
k=KiCad(); b=k.get_board()
fp=lambda:{f.reference_field.text.value:f for f in b.get_footprints()}
bot=[f for r,f in fp().items() if r in T and f.layer==L.BL_B_Cu]
if bot:
    b.clear_selection(); b.add_to_selection(bot); k.run_action('pcbnew.InteractiveEdit.flip'); time.sleep(1.5); b.clear_selection()
A=fp(); u=[]
for r,(x,y,a) in T.items():
    f=A[r]; assert f.layer==L.BL_F_Cu,r
    f.orientation=Angle.from_degrees(a); f.position=Vector2.from_xy(round(x*1e6),round(y*1e6)); u.append(f)
c=b.begin_commit()
try: b.update_items(u); b.push_commit(c,'V2 trial placement: U3 decoupling on top')
except Exception: b.drop_commit(c); raise
