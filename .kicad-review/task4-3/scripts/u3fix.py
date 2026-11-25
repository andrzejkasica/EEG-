# Manual fan-outs for U3 pins 20 (-2V5), 50 (+3V3), 56 (+2V5), run after route.py. usage: u3fix.py in out
import re,sys,uuid
t=open(sys.argv[1]).read()
def rm_seg(x1,y1,x2,y2):
    global t
    pat=re.compile(r'\t\(segment\n\t\t\(start %s %s\)\n\t\t\(end %s %s\)\n.*?\n\t\)\n'%(re.escape(x1),re.escape(y1),re.escape(x2),re.escape(y2)),re.S)
    t,n=pat.subn('',t,count=1);assert n==1,(x1,y1,x2,y2)
def rm_via(x,y):
    global t
    pat=re.compile(r'\t\(via\n\t\t\(at %s %s\)\n.*?\n\t\)\n'%(re.escape(x),re.escape(y)),re.S)
    t,n=pat.subn('',t,count=1);assert n==1,(x,y)
add=''
def sg(a,b,c,d,net,L='F.Cu',w=0.2):
    global add;add+=f'\t(segment\n\t\t(start {a} {b})\n\t\t(end {c} {d})\n\t\t(width {w})\n\t\t(layer "{L}")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
def vi(x,y,net):
    global add;add+=f'\t(via\n\t\t(at {x} {y})\n\t\t(size 0.5)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
P,N2,N3=33,42,57
# pins 19/21: relocate their pour vias so pin 20 can pass between
rm_seg('159.75','124.338','159.75','125.538');rm_via('159.75','125.538')
rm_seg('160.75','124.338','160.75','125.538');rm_via('160.75','125.538')
vi(159.25,127.0,P)
# pin 19 joins C35.1 (+2V5) on the north side, which already has the pour via
sg(160.75,124.3375,160.75,123.6,P);sg(160.75,123.6,161.2,122.7,P)
# pin 20
sg(160.25,124.3375,160.25,126.0,N2);vi(160.25,126.0,N2);sg(160.25,126.0,160.25,130.7,N2,'B.Cu');vi(160.25,130.7,N2)
# pin 50 -> existing pin 48 via at (149.95,133.35)
sg(154.75,135.6625,154.75,135.1,N3);sg(154.75,135.1,154.4,133.9,N3);vi(154.4,133.9,N3);sg(154.4,133.9,153.9,133.35,N3,"B.Cu");sg(153.9,133.35,149.95,133.35,N3,"B.Cu")
# pin 56 (+2V5) left for the user: boxed in by pins 55/57 and the -2V5 line at x=157.75
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(sys.argv[2],'w').write(t)
