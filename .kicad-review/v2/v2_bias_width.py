"""V2: E_BIAS 0.15 -> 0.20 mm from below C63 to J4, same as BIASOUT."""
from kipy import KiCad
from kipy.proto.board.board_types_pb2 import BL_F_Cu
b=KiCad().get_board()
t=[t for t in b.get_tracks() if t.net.name=='/ANALOG_IN/E_BIAS' and t.width==150000 and t.layer==BL_F_Cu and min(t.start.y,t.end.y)>=141.09e6]
assert len(t)==3,len(t)
for x in t: x.width=200000
c=b.begin_commit(); b.update_items(t); b.push_commit(c,'V2 E_BIAS 0.2 mm'); b.refill_zones()
