"""STM32 pin remap (2026-11-28, user-approved). Edits stm32.kicad_sch in place."""
import re,sys,uuid
sys.path.insert(0,__file__.rsplit('/',1)[0]); from zonelib import balanced
P=sys.argv[1]; s=open(P).read()
U=lambda:str(uuid.uuid4())
def span(start):
    d=0
    for k in range(start,len(s)):
        if s[k]=='(':d+=1
        elif s[k]==')':
            d-=1
            if d==0: return start,k+1
def find(kind,text,x,y):
    pat=f'({kind} "{text}"' if text is not None else f'({kind}'
    i=0;hits=[]
    while (i:=s.find(pat,i))>=0:
        a,b=span(i); blk=s[a:b]; m=re.search(r'\(at ([\d\.\-]+) ([\d\.\-]+)',blk)
        if abs(float(m.group(1))-x)<0.01 and abs(float(m.group(2))-y)<0.01: hits.append((a,b))
        i=b
    assert len(hits)==1,(kind,text,x,y,hits); return hits[0]
def delete(kind,text,x,y):
    global s; a,b=find(kind,text,x,y); ls=s.rfind('\n',0,a); s=s[:ls]+s[b:]
def rename(kind,text,x,y,new):
    global s; a,b=find(kind,text,x,y); s=s[:a]+s[a:b].replace(f'"{text}"',f'"{new}"',1)+s[b:]
def delwire(x1,y1,x2,y2):
    global s
    m=[mm for mm in re.finditer(r'\(wire\s*\(pts\s*\(xy ([\d\.]+) ([\d\.]+)\)\s*\(xy ([\d\.]+) ([\d\.]+)\)',s) if {(float(mm.group(1)),float(mm.group(2))),(float(mm.group(3)),float(mm.group(4)))}=={(x1,y1),(x2,y2)}]
    assert len(m)==1,(x1,y1,x2,y2); a,b=span(m[0].start()); ls=s.rfind('\n',0,a); s=s[:ls]+s[b:]
add=[]
def nc(x,y): add.append(f'\t(no_connect\n\t\t(at {x:g} {y:g})\n\t\t(uuid "{U()}")\n\t)\n')
def label(text,x,y,right=True):
    ang,just=(0,'left bottom') if right else (180,'right bottom')
    add.append(f'\t(label "{text}"\n\t\t(at {x:g} {y:g} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
def glabel(text,x,y):
    add.append(f'\t(global_label "{text}"\n\t\t(shape bidirectional)\n\t\t(at {x:g} {y:g} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left)\n\t\t)\n\t\t(uuid "{U()}")\n\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}"\n\t\t\t(at {x:g} {y:g} 0)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n\t)\n')
R,L=180.34,139.7
# --- ADS control pins
delete('global_label','ADS_PWDN',R,132.08); nc(R,132.08)          # PB12 (33) freed
delete('no_connect',None,R,109.22); glabel('ADS_PWDN',R,109.22)     # PB2 (28) = PWDN
rename('global_label','ADS_DRDY',135.89,92.71,'ADS_CS')             # PC4 (24) = CS
delete('global_label','ADS_CS',181.61,71.12); delwire(181.61,71.12,R,71.12); nc(R,71.12)   # PA4 (20) freed
delete('label','USART2_RX',R,68.58); glabel('ADS_DRDY',R,68.58)    # PA3 (17) = DRDY
# --- UART: USART3 -> USART1 (J2.1 = RX, J2.2 = TX)
delete('label','USART3_TX',R,129.54); nc(R,129.54)                  # PB10 (29) freed
delete('label','USART3_RX',135.89,97.79); delwire(135.89,97.79,137.16,97.79); delwire(137.16,97.79,137.16,96.52); delwire(137.16,96.52,L,96.52); nc(L,96.52)  # PC5 (25) freed
delete('no_connect',None,R,83.82); label('USART1_TX',R,83.82)       # PA9 (42)
delete('no_connect',None,R,86.36); label('USART1_RX',R,86.36)       # PA10 (43)
rename('label','USART3_TX',261.62,86.36,'USART1_RX')                # J2.1
rename('label','USART3_RX',261.62,88.9,'USART1_TX')                 # J2.2
# --- J5: I2C1 -> I2C3 (PA8 SCL, PC9 SDA); USART2 -> USART6 (PC6 TX, PC7 RX; J5.5 = RX, J5.6 = TX)
delete('label','I2C1_SCL',R,119.38); nc(R,119.38)                   # PB6 (58) freed
delete('label','I2C1_SDA',R,121.92); nc(R,121.92)                   # PB7 (59) freed
delete('no_connect',None,R,81.28); label('I2C3_SCL',R,81.28)        # PA8 (41)
delete('no_connect',None,L,106.68); label('I2C3_SDA',L,106.68,False)# PC9 (40)
for x,y in [(222.25,43.18),(236.22,52.07)]: rename('label','I2C1_SCL',x,y,'I2C3_SCL')
for x,y in [(222.25,45.72),(243.84,52.07)]: rename('label','I2C1_SDA',x,y,'I2C3_SDA')
delete('label','USART2_TX',R,66.04); nc(R,66.04)                    # PA2 (16) freed
delete('no_connect',None,L,99.06); label('USART6_TX',L,99.06,False) # PC6 (37)
delete('no_connect',None,L,101.6); label('USART6_RX',L,101.6,False) # PC7 (38)
rename('label','USART2_TX',222.25,48.26,'USART6_RX')                # J5.5
rename('label','USART2_RX',222.25,50.8,'USART6_TX')                 # J5.6
k=s.rfind('\n\t(sheet_instances'); 
if k<0: k=s.rfind('\n)')
s=s[:k+1]+''.join(add)+s[k+1:]
assert balanced(s)
open(P,'w').write(s); print('remap done; added',len(add))
