import sys,re; from sexp import *
P='../../hardware/EEG_Kicad_Project/'
net={}
for x in re.split(r'\(net\s+\(code',open('/tmp/claude-1000/s/502208575553/scratchpad/base.net').read())[1:]:
    n=re.search(r'\(name "([^"]*)"',x)[1]
    for r,p in re.findall(r'\(node\s+\(ref "([^"]*)"\)\s*\(pin "([^"]*)"\)',x): net[r,p]=n
for f in ['analog_in','stm32','usb','power']:
    t=parse(open(P+f+'.kicad_sch').read()); libs={uq(l[1]):l for l in all_(get(t,'lib_symbols'),'symbol')}
    print('#####',f,'libs',list(libs)); seen=set()
    for s in sorted(all_(t,'symbol'),key=lambda s:uq(prop(s,'Reference')[2])):
        r=uq(prop(s,'Reference')[2]); l=uq((get(s,'lib_name') or get(s,'lib_id'))[1]); a=get(s,'at'); m=get(s,'mirror')
        if r.startswith('#'): continue
        pins=libpins(libs[l]); vis=[uq(p[1]) for p in all_(s,'property') if 'hide' not in str(p)]
        extra='' if vis==['Reference','Value'] else str(vis)
        print(r,uq(prop(s,'Value')[2]),l,'@',*a[1:],m[1] if m else '','DNP' if get(s,'dnp')[1]=='yes' else '',extra,'|',' '.join(f'{n}={net.get((r,n),"-").split("/")[-1]}' for n,*_ in pins))
        if l not in seen: seen.add(l); print('    LIB',l,[(n,nm,x,y,o)+(('H',) if h else ()) for n,nm,x,y,o,h in pins])
