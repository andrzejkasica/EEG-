"""V2-spi2: STM32 pin remap SPI1 -> SPI2 pins (net names stay SPI1_*). Edits stm32.kicad_sch and the U1 pad nets in the board file."""
import re,uuid
X=180.34
NEW={'SPI1_MISO':(139.7,88.9,180,'10'),'SPI1_SCK':(X,129.54,0,'29'),'ADS_CS':(X,132.08,0,'33'),'ADS_RESET':(X,134.62,0,'34'),'ADS_PWDN':(X,137.16,0,'35'),'SPI1_MOSI':(X,139.7,0,'36'),'ADS_START':(X,109.22,0,'28')}
OLD={'SPI1_MISO':(181.61,76.2),'SPI1_SCK':(181.61,73.66),'ADS_CS':(135.89,92.71),'ADS_RESET':(X,106.68),'ADS_PWDN':(X,109.22),'SPI1_MOSI':(181.61,78.74),'ADS_START':(X,104.14)}
FREE={(X,73.66):'21',(X,76.2):'22',(X,78.74):'23',(139.7,93.98):'24',(X,104.14):'26',(X,106.68):'27'}
def blocks(s,tag):
    for m in list(re.finditer(r'\n\t\('+tag+r'\b',s)):
        i=m.start()+2;d=0;j=i;q=False
        while 1:
            c=s[j]
            if c=='"' and s[j-1]!='\\': q=not q
            if not q: d+=(c=='(')-(c==')')
            j+=1
            if d==0: break
        yield s[i:j]
f='stm32.kicad_sch'; s=open(f).read(); n=0
for b in list(blocks(s,'global_label')):
    name=re.match(r'\(global_label "([^"]*)"',b)[1]; a=re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+) (\d+)\)',b); o=(float(a[1]),float(a[2]))
    if OLD.get(name)==o:
        x,y,r,_=NEW[name]; c=b.replace(a[0],f'\n\t\t(at {x} {y} {r})',1)
        c=re.sub(r'(\n\t\t\t\(at )([-\d.]+) ([-\d.]+)',lambda m:f'{m[1]}{round(float(m[2])+x-o[0],4)} {round(float(m[3])+y-o[1],4)}',c)
        c=re.sub(r'\(justify (left|right)',f'(justify {"right" if r==180 else "left"}',c); s=s.replace(b,c,1); n+=1
assert n==7,n
pts={(X,73.66),(X,76.2),(X,78.74),(139.7,93.98)}; w=0; ends=set()
W=[(b,[(float(p),float(q)) for p,q in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)',b)]) for b in blocks(s,'wire')]
todo=set(pts)
while todo:
    p=todo.pop()
    for b,e in W:
        if p in e and '\t'+b in s:
            s=s.replace('\n\t'+b,'',1); w+=1; todo|=set(e)-{p}
assert 4<=w<=6,w
tmpl=None
for b in list(blocks(s,'no_connect')):
    p=tuple(float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+)\)',b).groups()); tmpl=b
    if any(p==v[:2] for v in NEW.values()): s=s.replace('\n\t'+b,'',1)
add=''.join('\n\t'+re.sub(r'\(uuid "[^"]*"\)',f'(uuid "{uuid.uuid4()}")',re.sub(r'\(at [^)]*\)',f'(at {x} {y})',tmpl)) for x,y in FREE)
i=s.index('\n\t(no_connect'); s=s[:i]+add+s[i:]; open(f,'w').write(s)
# board
f='EEG_Kicad_Project.kicad_pcb'; s=open(f).read(); fp=next(b for b in blocks(s,'footprint') if '"Reference" "U1"' in b); g=fp
pad={re.match(r'\(pad "([^"]*)"',b)[1]:b for b in re.findall(r'\(pad "[^"]*".*?\n\t\t\)',fp,re.S)}
net=lambda b:re.search(r'\(net (\d+) "([^"]*)"\)',b); fn={'21':'PA5','22':'PA6','23':'PA7','24':'PC4','26':'PB0','27':'PB1'}
code={k:net(pad[v[3]]) if False else next(net(b) for b in pad.values() if net(b) and net(b)[2]==k) for k,v in NEW.items()}
nc=[net(pad[k]) for k in('10','29','33','34','35','36')]; assert all(m[2].startswith('unconnected') for m in nc)
pt=lambda b:re.search(r'\(pintype "([^"]*)"\)',b)[0]; ncT,cT=pt(pad['10']),pt(pad['21'])
for k,v in NEW.items():
    b=pad[v[3]]; g=g.replace(b,b.replace(net(b)[0],code[k][0]).replace(ncT,cT),1)
for (k,name),m in zip(fn.items(),nc):
    b=pad[k]; g=g.replace(b,b.replace(net(b)[0],f'(net {m[1]} "unconnected-(U1-{name}-Pad{k})")').replace(cT,ncT),1); s=s.replace(f'\n\t(net {m[1]} "{m[2]}")',f'\n\t(net {m[1]} "unconnected-(U1-{name}-Pad{k})")',1)
s=s.replace(fp,g,1); open(f,'w').write(s); print('labels',n,'wires removed',w,ncT,cT)
