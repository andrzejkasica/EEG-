"""U3 pin to nearest pad of each capacitor on the same net: OLD board vs NEW board (centre to centre, mm)."""
import sys,math,re,os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'boarddiff.py')).read().split('a,b=load')[0]; exec(src)
def pads(f):
    b=tok(open(f).read()); N={x[1]:x[2] for x in b if x[0]=='net' and len(x)>2}; o=[]
    for q in b:
        if q[0]!='footprint': continue
        a=[float(v) for v in g(q,'at')[1:]]+[0]; t=math.radians(a[2])
        ref=[p[2] for p in q if isinstance(p,list) and p[0]=='property' and p[1]=='Reference'][0]
        for p in q:
            if isinstance(p,list) and p[0]=='pad' and g(p,'net'):
                x,y=map(float,g(p,'at')[1:3]); n=g(p,'net')[-1]
                o.append((ref,p[1],N.get(n,n),a[0]+x*math.cos(t)+y*math.sin(t),a[1]-x*math.sin(t)+y*math.cos(t),g(q,'layer')[1][0]))
    return o
O,W=pads(sys.argv[1]),pads(sys.argv[2])
def near(P,pin):
    u=next(p for p in P if p[0]=='U3' and p[1]==pin)
    return u[2],sorted((round(math.hypot(p[3]-u[3],p[4]-u[4]),2),p[0],p[5]) for p in P if p[2]==u[2] and re.match(r'C\d',p[0]))[:2]
for pin in '19 20 21 22 24 26 28 30 32 50 53 54 55 56 57 58 59'.split():
    n,a=near(O,pin); _,c=near(W,pin); print(f'pin {pin:>2} {n:20} old {a}  new {c}')
