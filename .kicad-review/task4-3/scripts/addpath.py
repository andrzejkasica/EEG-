# Add hand-planned tracks/vias, optionally delete segments/vias. usage: addpath.py in.pcb spec.json out.pcb
# spec: {"paths":[{"net":"X","layer":"F.Cu","w":0.15,"pts":[[x,y],...]}], "vias":[{"net":"X","at":[x,y],"size":0.5,"drill":0.3}],
#        "del_segs":[{"net":"X","near":[x,y]}], "del_vias":[{"at":[x,y]}], "move_vias":[{"from":[x,y],"to":[x,y]}]}
import sys,re,json,uuid,math
src,specf,out=sys.argv[1:4];t=open(src).read();sp=json.load(open(specf))
code={n:int(c) for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
segre=re.compile(r'\t\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width [\d.]+\)\n\t\t\(layer "[^"]+"\)\n\t\t\(net (\d+)\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n')
viare=re.compile(r'\t\(via\n\t\t\(at ([\d.]+) ([\d.]+)\)\n(?:\t\t[^\n]*\n)*?\t\)\n')
def dseg(p,a,b):
    ax,ay=a;bx,by=b;L=(bx-ax)**2+(by-ay)**2
    u=0 if L==0 else max(0,min(1,((p[0]-ax)*(bx-ax)+(p[1]-ay)*(by-ay))/L));return math.dist(p,(ax+u*(bx-ax),ay+u*(by-ay)))
for d in sp.get('del_segs',[]):
    n=code[d['net']];best=None
    for m in segre.finditer(t):
        if int(m.group(5))!=n:continue
        dd=dseg(d['near'],(float(m.group(1)),float(m.group(2))),(float(m.group(3)),float(m.group(4))))
        if best is None or dd<best[0]:best=(dd,m.group(0))
    if best and best[0]<0.3:t=t.replace(best[1],'',1)
    else:print('del_seg miss',d)
for d in sp.get('del_vias',[]):
    m=[m for m in viare.finditer(t) if math.dist((float(m.group(1)),float(m.group(2))),d['at'])<0.05]
    if m:t=t.replace(m[0].group(0),'',1)
    else:print('del_via miss',d)
for d in sp.get('move_vias',[]):
    m=[m for m in viare.finditer(t) if math.dist((float(m.group(1)),float(m.group(2))),d['from'])<0.05]
    if m:t=t.replace(m[0].group(0),m[0].group(0).replace(f'(at {m[0].group(1)} {m[0].group(2)})',f'(at {d["to"][0]} {d["to"][1]})'),1)
    else:print('move_via miss',d)
add=''
for p in sp.get('paths',[]):
    for a,b in zip(p['pts'],p['pts'][1:]):
        add+=f'\t(segment\n\t\t(start {a[0]} {a[1]})\n\t\t(end {b[0]} {b[1]})\n\t\t(width {p.get("w",0.15)})\n\t\t(layer "{p["layer"]}")\n\t\t(net {code[p["net"]]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
for v in sp.get('vias',[]):
    add+=f'\t(via\n\t\t(at {v["at"][0]} {v["at"][1]})\n\t\t(size {v.get("size",0.5)})\n\t\t(drill {v.get("drill",0.3)})\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {code[v["net"]]})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n';open(out,'w').write(t)
