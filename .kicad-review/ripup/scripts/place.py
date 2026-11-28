"""Place footprints: REF:x,y,rot[,B][,M]  (B = bottom side, M = mirror pad/graphic x, for asymmetric parts on bottom)
usage: place.py board.kicad_pcb spec.txt   (spec: one entry per line, # comments)"""
import re,sys
P,spec=sys.argv[1],sys.argv[2]
s=open(P).read()
want={}
for l in open(spec):
    l=l.split('#')[0].strip()
    if not l: continue
    r,v=l.split(':');v=v.split(',')
    want[r]=(float(v[0]),float(v[1]),float(v[2]),'B' in v[3:],'M' in v[3:])
def block_end(t,i):
    d=0
    for k in range(i,len(t)):
        c=t[k]
        if c=='(':d+=1
        elif c==')':
            d-=1
            if d==0:return k+1
FL={'F.Cu':'B.Cu','F.Paste':'B.Paste','F.Mask':'B.Mask','F.SilkS':'B.SilkS','F.Fab':'B.Fab','F.CrtYd':'B.CrtYd','F.Adhes':'B.Adhes'}
done=set();out=[];pos=0
for m in re.finditer(r'\n\t\(footprint "',s):
    j=m.start()+1;k=block_end(s,j);b=s[j:k]
    ref=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
    if ref not in want: continue
    x,y,rot,bot,mir=want[ref]
    onb='(layer "B.Cu")' in b[:200]
    b=re.sub(r'^(\(footprint "[^"]*"\s*\(layer ")[FB]\.Cu',lambda q:q.group(1)+('B' if bot else 'F')+'.Cu',b)
    b=re.sub(r'(\n\t\t)\(at [^)]*\)',lambda q:q.group(1)+f'(at {x:g} {y:g}'+(f' {rot:g}' if rot else '')+')',b,count=1)
    # pad angles = footprint rotation (all pads here have local angle 0)
    b=re.sub(r'(\(pad "[^"]*" \w+ \w+\s*\(at )([-\d\.]+) ([-\d\.]+)( [-\d\.]+)?\)',
             lambda q:q.group(1)+(f'{-float(q.group(2)):g}' if (mir and bot and not onb) else q.group(2))+' '+q.group(3)+(f' {rot:g}' if rot else '')+')',b)
    if bot and not onb:
        for a,c in FL.items(): b=b.replace(f'"{a}"',f'"{c}"')
        if mir:
            b=re.sub(r'\((start|end|mid|center|xy) ([-\d\.]+) ([-\d\.]+)\)',lambda q:f'({q.group(1)} {-float(q.group(2)):g} {q.group(3)})',b)
        b=re.sub(r'(\(layer "B\.(?:SilkS|Fab)"\)(?:\s*\(hide yes\))?\s*\(uuid "[^"]*"\)\s*\(effects\s*\(font\s*\(size [^)]*\)\s*\(thickness [^)]*\)\s*\))',r'\1 (justify mirror)',b)
    # text rotation follows footprint (property/fp_text at angles)
    b=re.sub(r'(\n\t\t\t\(at [-\d\.]+ [-\d\.]+)( [-\d\.]+)?\)',lambda q:q.group(1)+(f' {rot:g}' if rot else '')+')',b)
    out.append(s[pos:j]+b);pos=k;done.add(ref)
out.append(s[pos:]);s=''.join(out)
miss=set(want)-done
assert not miss,miss
open(P,'w').write(s);print('placed',len(done))
