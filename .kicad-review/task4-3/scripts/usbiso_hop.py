# Manual lead-in with one B.Cu hop for the isolated USB pair (R23/R24 -> pair start), run after route_pair START=133.0,118.5
import re,sys,uuid
src,out=sys.argv[1:3]
t=open(src).read()
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
DP,DM=code['USB_OTG_FS_DP'],code['USB_OTG_FS_DM']
add=''
def sg(a,b,c,d,net,L='F.Cu',w=0.2):
    global add;add+=f'\t(segment\n\t\t(start {a} {b})\n\t\t(end {c} {d})\n\t\t(width {w})\n\t\t(layer "{L}")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
def vi(x,y,net):
    global add;add+=f'\t(via\n\t\t(at {x} {y})\n\t\t(size 0.5)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
# DP: R23.1 (128.8,119.1) -> detour -> west line start (132.825,118.5)
for p,q in (((128.8,119.1),(129.9,120.2)),((129.9,120.2),(131.6,120.2)),((131.6,120.2),(132.825,118.5))):sg(*p,*q,DP)
# DM: R24.1 (128.8,117.9) -> via (131.4,117.9) -> B.Cu -> via (133.6,118.9) -> east line start (133.175,118.5)
sg(128.8,117.9,131.4,117.9,DM);vi(131.4,117.9,DM);sg(131.4,117.9,133.6,118.9,DM,'B.Cu');vi(133.6,118.9,DM);sg(133.6,118.9,133.175,118.5,DM)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
