"""Critical tracks vs plane antipads (live board through the KiCad API).
Reports every critical track whose copper comes closer than MARGIN to the edge of a
non-GND via/THT antipad in the reference plane (F.Cu->In1, B.Cu->In2). Negative = over the hole."""
import math,sys,collections,re
from kipy import KiCad
from kipy.proto.board.board_types_pb2 import BoardLayer as L
MARGIN=float(sys.argv[1]) if len(sys.argv)>1 else 0.1
CLR=0.25
b=KiCad().get_board()
CR=re.compile(r'SPI1_|ADS_|DRDY|E_CH|E_REF|E_BIAS|SRB|IN\dP|CH\d|USB|UD|OSC|HSE|XTAL|VCAP|VREF|BIAS|D\+|D-|DP|DM')
nets=set()
holes=[]
for v in b.get_vias():
    holes.append((v.position.x/1e6,v.position.y/1e6,v.padstack.copper_layers[0].size.x/2e6,v.net.name,'via'))
for f in b.get_footprints():
    for p in f.definition.pads:
        if p.padstack.drill.diameter.x>0:
            s=p.padstack.copper_layers[0].size
            holes.append((p.position.x/1e6,p.position.y/1e6,max(s.x,s.y)/2e6,p.net.name,f.reference_field.text.value+'.'+p.number))
def d(px,py,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1];q=dx*dx+dy*dy
    t=0 if q==0 else max(0,min(1,((px-a[0])*dx+(py-a[1])*dy)/q))
    return math.hypot(px-a[0]-t*dx,py-a[1]-t*dy)
worst={}
for t in b.get_tracks():
    n=t.net.name
    if not CR.search(n): continue
    nets.add(n)
    a=(t.start.x/1e6,t.start.y/1e6);c=(t.end.x/1e6,t.end.y/1e6)
    for x,y,r,hn,k in holes:
        if hn.startswith('GND') or hn==n: continue
        m=d(x,y,a,c)-t.width/2e6-(r+CLR)
        if m<MARGIN:
            key=(n,hn,round(x,2),round(y,2),k)
            if key not in worst or m<worst[key][0]: worst[key]=(m,'F' if t.layer==L.BL_F_Cu else 'B')
print('critical nets:',len(nets),sorted(nets))
for k,(m,l) in sorted(worst.items(),key=lambda i:i[1][0]): print(f'{m:+.2f} mm {l} {k}')
print('count',len(worst),'over hole',sum(m<0 for m,_ in worst.values()))
