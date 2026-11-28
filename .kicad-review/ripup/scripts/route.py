"""Add tracks/vias from a spec. Lines:
T|NET|LAYER|WIDTH|x,y x,y ...      (polyline; NET may be short name, matched by suffix)
V|NET|x,y|size|drill
#comments, blank lines ignored.  Replaces nothing; run on a board."""
import re,sys,uuid
P,spec=sys.argv[1],sys.argv[2]; s=open(P).read()
nets=re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s)
def code(n):
    m=[c for c,nm in nets if nm==n] or [c for c,nm in nets if nm.endswith('/'+n)]
    assert len(m)==1,(n,m); return m[0]
add=[];nt=nv=0
for l in open(spec):
    l=l.split('#')[0].strip()
    if not l: continue
    f=l.split('|')
    if f[0]=='T':
        c=code(f[1]); pts=[tuple(map(float,p.split(','))) for p in f[4].split()]
        for a,b in zip(pts,pts[1:]):
            if a==b: continue
            add.append(f'\t(segment\n\t\t(start {a[0]:g} {a[1]:g})\n\t\t(end {b[0]:g} {b[1]:g})\n\t\t(width {f[3]})\n\t\t(layer "{f[2]}")\n\t\t(net {c})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n');nt+=1
    elif f[0]=='V':
        c=code(f[1]); x,y=map(float,f[2].split(','))
        add.append(f'\t(via\n\t\t(at {x:g} {y:g})\n\t\t(size {f[3]})\n\t\t(drill {f[4]})\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {c})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n');nv+=1
k=s.rfind('\n)'); s=s[:k+1]+''.join(add)+s[k+1:]
open(P,'w').write(s); print('tracks',nt,'vias',nv)
