import re,math,sys
s=open(sys.argv[1]).read(); nets=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s))
vias=[(float(a),float(b),nets[n]) for a,b,n in re.findall(r'\(via\s*\(at ([\d\.\-]+) ([\d\.\-]+)\)\s*\(size [^)]*\)\s*\(drill [^)]*\)\s*\(layers[^)]*\)\s*\(net (\d+)',s)]
segs=[(float(a),float(b),float(c),float(d),L,nets[n]) for a,b,c,d,w,L,n in re.findall(r'\(segment\s*\(start ([\d\.\-]+) ([\d\.\-]+)\)\s*\(end ([\d\.\-]+) ([\d\.\-]+)\)\s*\(width ([\d\.]+)\)\s*\(layer "([^"]+)"\)\s*\(net (\d+)',s)]
def d(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1;L=dx*dx+dy*dy;t=0 if L==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L));return math.hypot(px-x1-t*dx,py-y1-t*dy)
for n in sys.argv[2].split(','):
    res=set()
    for x1,y1,x2,y2,L,nn in segs:
        if nn!=n: continue
        for vx,vy,vn in vias:
            if vn in ('GND',n): continue
            dd=d(vx,vy,x1,y1,x2,y2)
            if dd<1.0: res.add((round(dd,2),L,vn,(vx,vy)))
    print(n, sorted(res) or 'clear (>=1.0 mm)')
