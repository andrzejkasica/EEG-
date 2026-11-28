"""Snap footprint origins to a grid (default 0.05 mm), skipping refs given with --skip and refs listed in a placement spec."""
import re,sys
P=sys.argv[1]; G=float(sys.argv[2]); skip=set(sys.argv[3].split(',')); spec=sys.argv[4]
for l in open(spec):
    l=l.split('#')[0].strip()
    if l: skip.add(l.split(':')[0])
s=open(P).read(); moved=[]
def fix(m):
    b=m.group(0); ref=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
    if ref in skip: return b
    a=re.search(r'\n\t\t\(at ([\d\.\-]+) ([\d\.\-]+)( [\d\.\-]+)?\)',b)
    x,y=float(a.group(1)),float(a.group(2)); nx,ny=round(round(x/G)*G,4),round(round(y/G)*G,4)
    if abs(nx-x)<1e-6 and abs(ny-y)<1e-6: return b
    moved.append((ref,x,y,nx,ny))
    return b[:a.start()]+f'\n\t\t(at {nx:g} {ny:g}{a.group(3) or ""})'+b[a.end():]
s=re.sub(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',fix,s,flags=re.S)
open(P,'w').write(s)
for m in moved: print('%-5s (%g,%g) -> (%g,%g)'%m)
print(len(moved),'snapped')
