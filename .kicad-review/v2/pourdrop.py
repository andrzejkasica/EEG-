"""DC drop in the outer supply pours: 0.1 mm grid Laplace solve on the filled polygons (35 um Cu, 0.5 mOhm/sq).
Load currents are pessimistic assumptions, not measurements. Usage: pourdrop.py board.kicad_pcb"""
import re,sys,numpy as np
s=open(sys.argv[1]).read(); H=.1; RS=.5e-3
CASES={ # zone: (sources, {sink: amps})
'B_PWR_3V3':([(144.2,134.5),(145.0,134.5)],{(141.3,122.75):.05,(140.825,128.525):.05,(144.4,114.325):.05,(129.4,124.75):.03,(131.825,127.27):.03,(131.5,113.15):.05,(126.9,113.45):.05,(139.125,107.0):.01,(150.2,103.0):.2,(127.5,103.0):.05}),
'B_PWR_5V':([(128.62,142.0)],{(138.0,138.25):.35,(134.9,142.75):.1}),
'B_5V_PRI':([(108.4,127.6),(108.4,132.4)],{(115.92,142.0):.5,(113.125,111.72):.03}),
'B_PWR_N2V5':([(157.0,151.225),(158.4,151.3)],{(161.2,129.825):.02,(161.25,130.95):.02,(153.55,123.8):.02}),
'B_PWR_2V5':([(156.6,146.15)],{(159.5,125.75):.02,(161.0,125.75):.01,(159.75,134.3):.02,(157.25,134.25):.02})}
THT={(150.2,103.0),(127.5,103.0),(128.62,142.0),(115.92,142.0)} # pads joined by thermal spokes
def block(i):
    d=0;q=False
    for j in range(i,len(s)):
        c=s[j]
        if c=='"' and s[j-1]!='\\': q=not q
        if q: continue
        d+=(c=='(')-(c==')')
        if d==0: return s[i:j+1]
Z={}
for m in re.finditer(r'\n\t\(zone\b',s):
    z=block(m.start()+2); n=re.search(r'\(name "([^"]*)"',z)
    if n and n[1] in CASES: Z[n[1]]=[np.array([[float(a),float(b)] for a,b in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)',f)]) for f in z.split('(filled_polygon')[1:]]
for name,(src,snk) in CASES.items():
    P=Z[name]; A=np.vstack(P); x0,y0=A.min(0)-H; x1,y1=A.max(0)+H
    X=np.arange(x0,x1,H);Y=np.arange(y0,y1,H); M=np.zeros((len(Y),len(X)),bool)
    for p in P:
        q=np.roll(p,-1,0)
        for r,y in enumerate(Y):
            k=(p[:,1]>y)!=(q[:,1]>y)
            if k.any():
                xs=p[k,0]+(y-p[k,1])*(q[k,0]-p[k,0])/(q[k,1]-p[k,1]); M[r]^=((xs[:,None]>X).sum(0)%2==1)
    XX,YY=np.meshgrid(X,Y); disc=lambda c:M&((XX-c[0])**2+(YY-c[1])**2<(1.4 if c in THT else .3)**2)
    I=np.zeros(M.shape); S=np.zeros_like(M)
    for c in src: S|=disc(c)
    for c,a in snk.items():
        d=disc(c); assert d.any(),(name,'no copper at',c); I[d]-=a/d.sum()
    # keep only copper reachable from the source
    R=S.copy()
    while True:
        N=R.copy(); N[1:]|=R[:-1];N[:-1]|=R[1:];N[:,1:]|=R[:,:-1];N[:,:-1]|=R[:,1:]; N&=M
        if (N==R).all(): break
        R=N
    for c in snk: assert (disc(c)&R).any(),(name,'sink not reached',c)
    F=R&~S; I=np.where(F,I,0); h=(R[:,1:]&R[:,:-1])/RS; v=(R[1:]&R[:-1])/RS
    D=np.zeros(M.shape);D[:,1:]+=h;D[:,:-1]+=h;D[1:]+=v;D[:-1]+=v; D[D==0]=1
    def L(u):
        o=np.zeros_like(u);g=h*(u[:,1:]-u[:,:-1]);o[:,1:]+=g;o[:,:-1]-=g;g=v*(u[1:]-u[:-1]);o[1:]+=g;o[:-1]-=g;return np.where(F,o,0)
    u=np.zeros(M.shape);r=I.copy();z=r/D;p=z.copy();rz=(r*z).sum();r0=np.abs(r).sum()
    for it in range(6000):
        q=L(p);a=rz/(p*q).sum();u+=a*p;r-=a*q
        if np.abs(r).sum()<1e-5*r0: break
        z=r/D;n=(r*z).sum();p=z+n/rz*p;rz=n
    gx=np.abs(h*(u[:,1:]-u[:,:-1]))/H; gy=np.abs(v*(u[1:]-u[:-1]))/H   # A per mm of width
    away=(~S)[:,1:]
    j=np.unravel_index(gx.argmax(),gx.shape);k=np.unravel_index(gy.argmax(),gy.shape)
    print(f'{name}: {sum(snk.values()):.2f} A, iterations {it}, worst drop {-u.min()*1e3:.2f} mV; max density {max(gx.max(),gy.max()):.2f} A/mm')
    print('   ',{c:round(-u[disc(c)].mean()*1e3,2) for c in snk},'mV')
