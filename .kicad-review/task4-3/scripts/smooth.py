# Simplify staircase polylines of new segments for chosen nets. usage: smooth.py orig.pcb new.pcb out.pcb net1,net2,...
import re,sys,math,uuid
orig,new,out,nets=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4].split(',')
to=open(orig).read();t=open(new).read()
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
ids={code[n] for n in nets}
pat=re.compile(r'\t\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width ([\d.]+)\)\n\t\t\(layer "([^"]+)"\)\n\t\t\(net (\d+)\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n')
old=set(m.group(0) for m in pat.finditer(to))
segs=[];keep=t
for m in pat.finditer(t):
    if m.group(0) in old or int(m.group(7)) not in ids:continue
    segs.append((round(float(m.group(1)),4),round(float(m.group(2)),4),round(float(m.group(3)),4),round(float(m.group(4)),4),m.group(5),m.group(6),int(m.group(7))))
    keep=keep.replace(m.group(0),'',1)
# chain per (net,layer,width)
from collections import defaultdict
groups=defaultdict(list)
for s in segs:groups[(s[6],s[5],s[4])].append(s)
def dseg(p,a,b):
    ax,ay=a;bx,by=b;px,py=p;L=(bx-ax)**2+(by-ay)**2
    if L==0:return math.dist(p,a)
    u=max(0,min(1,((px-ax)*(bx-ax)+(py-ay)*(by-ay))/L));return math.dist(p,(ax+u*(bx-ax),ay+u*(by-ay)))
TOL=float(__import__('os').environ.get('TOL','0.04'))
add='';cnt=0
for (net,lay,w),ss in groups.items():
    adj=defaultdict(list)
    for s in ss:adj[(s[0],s[1])].append((s[2],s[3]));adj[(s[2],s[3])].append((s[0],s[1]))
    used=set()
    ends=[p for p in adj if len(adj[p])!=2] or [next(iter(adj))]
    for st in ends:
        for nx in adj[st]:
            if frozenset((st,nx)) in used:continue
            poly=[st];cur,prev=nx,st;used.add(frozenset((st,nx)))
            while True:
                poly.append(cur)
                if len(adj[cur])!=2:break
                n2=[q for q in adj[cur] if q!=prev][0]
                if frozenset((cur,n2)) in used:break
                used.add(frozenset((cur,n2)));prev,cur=cur,n2
            # greedy simplify
            i=0;res=[poly[0]]
            while i<len(poly)-1:
                j=len(poly)-1
                while j>i+1 and any(dseg(poly[k],poly[i],poly[j])>TOL for k in range(i+1,j)):j-=1
                res.append(poly[j]);i=j
            for a,b in zip(res,res[1:]):
                add+=f'\t(segment\n\t\t(start {a[0]} {a[1]})\n\t\t(end {b[0]} {b[1]})\n\t\t(width {w})\n\t\t(layer "{lay}")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n';cnt+=1
keep=keep.rstrip();keep=keep[:-1].rstrip('\n')+'\n'+add+')\n'
open(out,'w').write(keep);print('segments',len(segs),'->',cnt)
