import re,sys
p=sys.argv[1]+'/EEG_Kicad_Project.kicad_pcb';t=open(p).read()
m=[m for m in re.finditer(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',t,re.S) if '"Reference" "U8"' in m.group(0)]
assert len(m)==1;b=m[0].group(0);nets={}
def padnet(n):
    mm=re.search(r'\(pad "'+n+r'" .*?\(net (\d+) "([^"]+)"\)',b,re.S);return mm.group(1),mm.group(2)
for a,c in(('1','3'),('4','6')):
    na,nc=padnet(a),padnet(c);print(a,na,c,nc)
    def sub(blk,pad,new):
        pat=re.compile(r'(\(pad "'+pad+r'" .*?)\(net \d+ "[^"]+"\)',re.S)
        return pat.sub(lambda q:q.group(1)+f'(net {new[0]} "{new[1]}")',blk,count=1)
    b2=b
    b=sub(b,a,nc);b=sub(b,c,na)
t=t.replace(m[0].group(0),b,1);open(p,'w').write(t)
