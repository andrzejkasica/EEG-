"""Replace all segments of given nets (on a layer) with polylines. spec lines: NET|LAYER|WIDTH|x,y x,y ..."""
import re,sys,uuid
P,spec=sys.argv[1],sys.argv[2]; s=open(P).read()
code={b:a for a,b in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s)}
def block_end(t,i):
    d=0
    for k in range(i,len(t)):
        if t[k]=='(':d+=1
        elif t[k]==')':
            d-=1
            if d==0:return k+1
add='';rm=0
for l in open(spec):
    l=l.strip()
    if not l or l.startswith('#'): continue
    net,lay,w,pts=l.split('|'); pts=[tuple(map(float,p.split(','))) for p in pts.split()]
    c=code[net]
    while True:
        m=re.search(r'\n\t\(segment\s*\(start [^)]*\)\s*\(end [^)]*\)\s*\(width [^)]*\)\s*\(layer "%s"\)\s*\(net %s\)'%(re.escape(lay),c),s)
        if not m: break
        e=block_end(s,m.start()+2); s=s[:m.start()]+s[e:]; rm+=1
    for a,b in zip(pts,pts[1:]):
        add+=f'\n\t(segment\n\t\t(start {a[0]:g} {a[1]:g})\n\t\t(end {b[0]:g} {b[1]:g})\n\t\t(width {w})\n\t\t(layer "{lay}")\n\t\t(net {c})\n\t\t(uuid "{uuid.uuid4()}")\n\t)'
k=s.rfind('\n)'); s=s[:k]+add+s[k:]
open(P,'w').write(s); print('removed',rm,'added',add.count('(segment'))
