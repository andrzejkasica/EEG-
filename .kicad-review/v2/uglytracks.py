"""Live board: tracks at odd angles, very short jogs, and pieces lying inside a wider/equal track of the same net."""
import math
from kipy import KiCad
from kipy.proto.board.board_types_pb2 import BoardLayer as L
b=KiCad().get_board(); T=[(t.net.name,'F' if t.layer==L.BL_F_Cu else 'B',(t.start.x/1e6,t.start.y/1e6),(t.end.x/1e6,t.end.y/1e6),t.width/1e6) for t in b.get_tracks()]
f=lambda t:(t[0],t[1],tuple(round(v,3) for v in t[2]),tuple(round(v,3) for v in t[3]),t[4])
def d(p,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1]; q=dx*dx+dy*dy; k=0 if q==0 else max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/q)); return math.hypot(p[0]-a[0]-k*dx,p[1]-a[1]-k*dy)
print('ODD ANGLE'); 
for t in T:
    dx,dy=abs(t[2][0]-t[3][0]),abs(t[2][1]-t[3][1])
    if min(dx,dy)>.002 and abs(dx-dy)>.004: print('  ',f(t))
print('SHORT <0.12')
for t in T:
    if math.dist(t[2],t[3])<.12: print('  ',f(t))
print('COVERED')
for i,t in enumerate(T):
    for j,u in enumerate(T):
        if i!=j and t[0]==u[0] and t[1]==u[1] and u[4]>=t[4] and d(t[2],u[2],u[3])<.003 and d(t[3],u[2],u[3])<.003 and not(math.dist(t[2],t[3])==math.dist(u[2],u[3]) and i<j): print('  ',f(t),'in',f(u)); break
