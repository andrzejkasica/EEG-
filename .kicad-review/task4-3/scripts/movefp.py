# usage: movefp.py in out REF:x,y[,rot] ...   (moves footprints; a rotation change also rotates pad angles)
import sys,re
src,out=sys.argv[1:3];t=open(src).read()
mv={}
for a in sys.argv[3:]:
    r,v=a.split(':');v=v.split(',');mv[r]=(float(v[0]),float(v[1]),float(v[2]) if len(v)>2 else None)
seen=set()
def fp(m):
    b=m.group(0);r=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
    if r not in mv:return b
    seen.add(r);x,y,a=mv[r]
    at=re.search(r'\n\t\t\(at ([^)]*)\)',b);old=at.group(1).split();o=float(old[2]) if len(old)>2 else 0
    na=o if a is None else a
    b=b[:at.start()]+f'\n\t\t(at {x:g} {y:g}'+(f' {na:g}' if na else '')+')'+b[at.end():]
    d=na-o
    if d:
        def pad(q):
            v=q.group(2).split();rr=((float(v[2]) if len(v)>2 else 0)+d)%360
            return f'{q.group(1)}(at {v[0]} {v[1]}'+(f' {rr:g}' if rr else '')+')'
        b=re.sub(r'(\n\t\t\(pad "[^"]*" \w+ \w+\n\t\t\t)\(at ([^)]*)\)',pad,b)
    return b
t=re.sub(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',fp,t,flags=re.S)
assert set(mv)<=seen,set(mv)-seen
open(out,'w').write(t)
