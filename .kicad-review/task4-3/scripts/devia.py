# Move vias that touch SMD pads off the pad (short F.Cu + B.Cu stubs keep connectivity). usage: devia.py in out
import sys,re,math,uuid
sys.path.insert(0,'.kicad-review/task4-2/scripts')
from geo import load
src,out=sys.argv[1:3]
t=open(src).read();F=load(src)
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)};inv={v:k for k,v in code.items()}
PL={'GND_PRI':(100,100,117.9,160),'+5V_PRI':(100,100,117.9,160),'GND':(124.1,100,180,160),'+3V3':(124.1,100,152,135),'+5V':(124.1,135,152,160),'+2V5':(152,117,166,130),'-2V5':(152,130,166,143)}
pads=[]
for r,fp in F.items():
    X,Y,a=fp['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in fp['pads']:
        x=X+p['x']*c+p['y']*s;y=Y-p['x']*s+p['y']*c;tt=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(tt))/2+abs(p['h']*math.sin(tt))/2;hh=abs(p['w']*math.sin(tt))/2+abs(p['h']*math.cos(tt))/2
        pads.append(dict(ref=r,n=p['n'],k=p['k'],net=p['net'],x=x,y=y,hw=hw,hh=hh))
segs=[[float(a),float(b),float(c_),float(d),float(w),l,inv[int(n)]] for a,b,c_,d,w,l,n in re.findall(r'\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width ([\d.]+)\)\n\t\t\(layer "([^"]+)"\)\n\t\t\(net (\d+)\)',t)]
vias=[[float(a),float(b),float(s),inv[int(n)]] for a,b,s,n in re.findall(r'\(via\n\t\t\(at ([\d.-]+) ([\d.-]+)\)\n\t\t\(size ([\d.]+)\)\n\t\t\(drill [\d.]+\)\n\t\t\(layers "F.Cu" "B.Cu"\)\n\t\t\(net (\d+)\)',t)]
def pr(x,y,q):return math.hypot(max(abs(x-q['x'])-q['hw'],0),max(abs(y-q['y'])-q['hh'],0))
def ps(x,y,s):
    ax,ay,bx,by=s[:4];dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    u=0 if L==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L));return math.hypot(x-ax-u*dx,y-ay-u*dy)
CL=0.2
def free(Q,net,P,ignore_via):
    x,y=Q;r=0.25
    if not(100.8<=x<=179.2 and 100.8<=y<=159.2) or 117.4<x<124.6 or any(math.hypot(x-hx,y-hy)<4.5 for hx,hy in((104,104),(176,104),(104,156),(176,156))):return False
    for q in pads:
        if q['k']=='smd' and pr(x,y,q)<r+0.05:return False   # never in or against any pad
        if q['k']!='smd' and q['net']!=net and pr(x,y,q)<r+CL+0.15:return False
        if q['net']!=net and pr(x,y,q)<r+CL:return False
    for v in vias:
        if v is ignore_via:continue
        d=math.hypot(x-v[0],y-v[1])
        if d<0.75 or (v[3]!=net and d<r+v[2]/2+CL):return False
    for s in segs:
        if s[6]!=net and ps(x,y,s)<r+s[4]/2+CL:return False
    return True
def stub_ok(P,Q,net,layer,w=0.2):
    n=max(2,int(math.dist(P,Q)/0.05))
    for i in range(n+1):
        x=P[0]+(Q[0]-P[0])*i/n;y=P[1]+(Q[1]-P[1])*i/n
        if layer=='F.Cu':
            for q in pads:
                if q['k']=='smd' and q['net']!=net and pr(x,y,q)<w/2+CL:return False
        for v in vias:
            if v[3]!=net and math.hypot(x-v[0],y-v[1])<w/2+v[2]/2+CL:return False
        for s in segs:
            if s[6]!=net and s[5]==layer and ps(x,y,s)<w/2+s[4]/2+CL:return False
    return True
bad=[v for v in vias if any(q['k']=='smd' and pr(v[0],v[1],q)<v[2]/2 for q in pads)]
add='';rm=[];fails=[]
for v in bad:
    net=v[3];P=(v[0],v[1]);reg=next((PL[net] for k in [net] if net in PL and PL[net][0]<=P[0]<=PL[net][2] and PL[net][1]<=P[1]<=PL[net][3]),None)
    best=None
    for rho in [0.15+0.05*i for i in range(70)]:
        for k in range(32):
            a=2*math.pi*k/32;Q=(round(P[0]+rho*math.cos(a),3),round(P[1]+rho*math.sin(a),3))
            if reg and not(reg[0]+0.6<=Q[0]<=reg[2]-0.6 and reg[1]+0.6<=Q[1]<=reg[3]-0.6):continue
            if not free(Q,net,P,v):continue
            if not stub_ok(P,Q,net,'F.Cu') or not stub_ok(P,Q,net,'B.Cu'):continue
            best=Q;break
        if best:break
    if not best:
        nf=sum(1 for rho in [0.15+0.05*i for i in range(70)] for k in range(32) if free((round(P[0]+rho*math.cos(2*math.pi*k/32),3),round(P[1]+rho*math.sin(2*math.pi*k/32),3)),net,P,v))
        fails.append((P,net,'free cands',nf));continue
    rm.append(P);vias.remove(v);vias.append([best[0],best[1],0.5,net])
    for L in('F.Cu','B.Cu'):
        segs.append([P[0],P[1],best[0],best[1],0.2,L,net])
        add+=f'\t(segment\n\t\t(start {P[0]} {P[1]})\n\t\t(end {best[0]} {best[1]})\n\t\t(width 0.2)\n\t\t(layer "{L}")\n\t\t(net {code[net]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
    add+=f'\t(via\n\t\t(at {best[0]} {best[1]})\n\t\t(size 0.5)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {code[net]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
for P in rm:
    pat=re.compile(r'\t\(via\n\t\t\(at %s %s\)\n.*?\n\t\)\n'%(re.escape(f'{P[0]:g}'),re.escape(f'{P[1]:g}')),re.S)
    t,n=pat.subn('',t,count=1)
    if n!=1:print('rm fail',P)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(t)
print('bad',len(bad),'moved',len(rm),'fails',fails)
