import sys,re
def rd(f):
    s=open(f).read(); n={}; c={}
    for x in re.split(r'\(net\s+\(code',s)[1:]: n[re.search(r'\(name "([^"]*)"',x)[1]]=frozenset(re.findall(r'\(node\s+\(ref "([^"]*)"\)\s*\(pin "([^"]*)"\)',x))
    for x in re.split(r'\(comp\s+\(ref ',s.split('(libparts')[0])[1:]:
        c[re.match(r'"([^"]*)"',x)[1]]=re.sub(r'\s+',' ',x.split('(nets')[0])
    return n,c
a,ca=rd(sys.argv[1]); b,cb=rd(sys.argv[2]); ren='spi2' in sys.argv
if ren: a={k.replace('SPI1_','SPI2_'):v for k,v in a.items()}
bad=0
for k in sorted(set(a)|set(b)):
    if a.get(k)!=b.get(k): bad+=1; print('NET',k,'only before:',sorted(a.get(k,frozenset())-b.get(k,frozenset()))[:8],'only after:',sorted(b.get(k,frozenset())-a.get(k,frozenset()))[:8])
for k in sorted(set(ca)|set(cb)):
    if ca.get(k)!=cb.get(k): bad+=1; print('COMP',k,ca.get(k,'')[:200],'=>',cb.get(k,'')[:200])
print(len(a),'nets',len(ca),'parts, differences:',bad)
