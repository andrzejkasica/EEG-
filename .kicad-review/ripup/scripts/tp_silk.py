# Test points: show the signal name (Value) on the silkscreen where the TPn reference was; move the reference to Fab.
# Idempotent. usage: tp_silk.py board.kicad_pcb
import re,sys
p=sys.argv[1];s=open(p).read()
def fp_blocks(s):
    i=0
    while True:
        a=s.find('\n\t(footprint ',i)
        if a<0: return
        d=0;j=a+1
        while True:
            c=s[j]
            if c=='(': d+=1
            elif c==')':
                d-=1
                if d==0: break
            j+=1
        yield a+1,j+1;i=j+1
def prop(b,name):
    m=re.search(r'\(property "'+name+r'" "([^"]*)"\n(\t+)\(at ([^)]*)\)\n\t+\(layer "([^"]+)"\)\n((?:\t+\(hide yes\)\n)?)',b)
    return m
# hand-picked label spots where the old reference spot is now blocked (local footprint coords)
OVR={'TP5':'0.6 1.45 0','TP6':'0 1.7 0'}
out=[];last=0;n=0
for a,e in list(fp_blocks(s)):
    b=s[a:e]
    r=prop(b,'Reference')
    if not r or not re.match(r'TP\d+$',r.group(1)): continue
    v=prop(b,'Value')
    if v.group(4).endswith('SilkS'): continue
    hidden=r.group(5)  # keep the value visible even if the reference label had been hidden
    side='B' if r.group(4).startswith('B') else 'F'
    ind=r.group(2)
    newv=f'(property "Value" "{v.group(1)}"\n{ind}(at {OVR.get(r.group(1),r.group(3))})\n{ind}(layer "{side}.SilkS")\n'
    newr=f'(property "Reference" "{r.group(1)}"\n{ind}(at {v.group(3)})\n{ind}(layer "{side}.Fab")\n'
    # replace value first (it comes later or earlier; do by spans)
    spans=sorted([(r.start(),r.end(),newr),(v.start(),v.end(),newv)])
    nb=b
    for st,en,txt in reversed(spans): nb=nb[:st]+txt+nb[en:]
    out.append(s[last:a]+nb);last=e;n+=1
out.append(s[last:]);s2=''.join(out)
assert s2.count('(')==s2.count(')')
open(p,'w').write(s2);print('test points relabelled:',n)
