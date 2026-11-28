"""Swap J4 1x10 -> 2x10 (odd = old signals in order, even = GND) and rip up all tracks/vias/zone fills.
Usage: python3 swap_j4_ripup.py board.kicad_pcb X Y   (X,Y = new J4 origin = pin 1)"""
import re,sys,uuid
P,X,Y=sys.argv[1],sys.argv[2],sys.argv[3]
LIB='/usr/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty/PinHeader_2x10_P2.54mm_Vertical.kicad_mod'
s=open(P).read()
def block_end(t,i):
    d=0
    for k in range(i,len(t)):
        if t[k]=='(': d+=1
        elif t[k]==')':
            d-=1
            if d==0: return k+1
    raise ValueError
U=lambda:str(uuid.uuid4())
# --- J4
i=s.find('(property "Reference" "J4"'); j=s.rfind('\n\t(footprint',0,i)+1; k=block_end(s,j)
old=s[j:k]
oldnet={p.group(1):(p.group(2),p.group(3)) for p in re.finditer(r'\(pad "(\d+)".*?\(net (\d+) "([^"]*)"\)',old,re.S)}
gnd=re.search(r'\n\t\(net (\d+) "GND"\)',s).group(1)
head=old[:re.search(r'\n\t\t\(attr',old).start()]
head=head.replace('Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical','Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical')
head=re.sub(r'\(at [\d\.\-]+ [\d\.\-]+( [\d\.\-]+)?\)',f'(at {X} {Y})',head,count=1)
head=re.sub(r'\(descr "[^"]*"\)','(descr "Through hole straight pin header, 2x10, 2.54mm pitch, double rows")',head)
head=re.sub(r'\(tags "[^"]*"\)','(tags "Through hole pin header THT 2x10 2.54mm double row")',head)
head=head.replace('\t\t\t(at 0 25.255 0)','\t\t\t(at 1.27 -2.38 0)',1)
lib=open(LIB).read()
body=lib[lib.find('\t(attr'):lib.rfind(')')].rstrip()
body='\n'.join('\t'+l if l.strip() else l for l in body.split('\n'))
def padfix(m):
    n=m.group(1)
    k=int(n); net=(gnd,'GND') if k%2==0 else oldnet[str((k+1)//2)]
    return m.group(0)[:-len(m.group(3))]+f'\n\t\t\t(net {net[0]} "{net[1]}")\n\t\t\t(pinfunction "Pin_{n}")\n\t\t\t(pintype "passive")\n\t\t\t(uuid "{U()}")'+m.group(3)
body=re.sub(r'\(pad "(\d+)"(.*?\(remove_unused_layers no\))(\n\t\t\))',padfix,body,flags=re.S)
body=re.sub(r'(\(layer "[^"]+"\))(\n\t\t\))',lambda m:m.group(1)+f'\n\t\t\t(uuid "{U()}")'+m.group(2),body)
new=head+'\n'+body+'\n\t)'
s=s[:j]+new+s[k:]
# --- rip-up
out=[];pos=0;n={'segment':0,'via':0,'arc':0}
for m in re.finditer(r'\n\t\((segment|via|arc)[\s\n]',s):
    if m.start()<pos: continue
    e=block_end(s,m.start()+2)
    out.append(s[pos:m.start()]); pos=e; n[m.group(1)]+=1
out.append(s[pos:]); s=''.join(out)
f=0
while True:
    i=s.find('(filled_polygon')
    if i<0: break
    ls=s.rfind('\n',0,i); s=s[:ls]+s[block_end(s,i):]; f+=1
open(P,'w').write(s)
print('removed',n,'fills',f,'J4 nets',{p:oldnet[p][1] for p in sorted(oldnet,key=int)})
