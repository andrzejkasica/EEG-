import re,json,sys,os,shutil,uuid,math
out,dru,boardonly=sys.argv[1],sys.argv[2],sys.argv[3]=='1'
extra=open(sys.argv[4]).read() if len(sys.argv)>4 else ''
os.makedirs(out,exist_ok=True)
for f in os.listdir('.'):
    if f.endswith(('.kicad_sch','.kicad_sym')) and not f.startswith('t_') or f=='sym-lib-table': shutil.copy(f,out)
t=open('EEG_Kicad_Project.kicad_pcb').read()
t=t.replace('(0 "F.Cu" signal)\n','(0 "F.Cu" signal)\n\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n',1)
uid=lambda:str(uuid.uuid4())
def place(t,ref,x,y,rot):
    for m in re.finditer(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',t,re.S):
        b=m.group(0)
        if f'"Reference" "{ref}"' in b:
            b2=re.sub(r'\n\t\t\(at [^)]*\)',f'\n\t\t(at {x} {y} {rot})',b,count=1)
            def pad(p):
                a=p.group(2).split(); r=(float(a[2]) if len(a)>2 else 0)
                return f'{p.group(1)}(at {a[0]} {a[1]} {(r+rot)%360:g})'
            b2=re.sub(r'(\n\t\t\(pad "[^"]*" \w+ \w+\n\t\t\t)\(at ([^)]*)\)',pad,b2)
            if ref=='J1':
                nn=[p for p in re.findall(r'\(pad "([^"]*)" (\w+)(.*?)\n\t\t\)',b2,re.S) if '(net' not in p[2]]
                print('J1 pads without net:',[(a,k) for a,k,_ in nn])
            return t.replace(b,b2,1)
    raise SystemExit(ref)
t=place(t,'U9',121,116,0); t=place(t,'J1',104,130,270); t=place(t,'U7',115.92,142,90)
def rect(x1,y1,x2,y2): return f'\n\t(gr_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.05) (type default)) (fill no) (layer "Edge.Cuts") (uuid "{uid()}"))'
add=rect(100,100,180,160)+rect(120.5,137.5,121.5,146.5)

fp=open('/usr/share/kicad/footprints/MountingHole.pretty/MountingHole_3.2mm_M3.kicad_mod').read()
for i,(x,y) in enumerate(((104,104),(176,104),(104,156),(176,156)),1):
    f=fp.replace('(footprint "','(footprint "MountingHole:',1).replace('"REF**"',f'"H{i}"',1)
    f=re.sub(r'\n\t\(version [^)]*\)|\n\t\(generator[^)]*\)','',f)
    f=f.replace('(layer "F.Cu")',f'(layer "F.Cu")\n\t(uuid "{uid()}")\n\t(at {x} {y})',1)
    if boardonly: f=re.sub(r'\(attr ([^)]*)\)',r'(attr \1 board_only)',f,count=1)
    add+='\n'+f
t=t.rstrip(); assert t.endswith(')'); t=t[:-1]+add+extra+'\n)\n'
open(out+'/EEG_Kicad_Project.kicad_pcb','w').write(t)
d=json.load(open('EEG_Kicad_Project.kicad_pro'))
PRI=['+5V_PRI','GND_PRI','/USBC/D+','/USBC/D-','/USBC/UD+','/USBC/UD-','/USBC/VDD1_ISO1','Net-(J1-CC1)','Net-(J1-CC2)','Net-(U9-UD+)','Net-(U9-UD-)']
PW=['+5V','+5V_PRI','/POWER_SUPPLY/5V_REG','/POWER_SUPPLY/5V_L1','+3V3','+2V5','-2V5','-5V','GND','GND_PRI']
USB=['/USBC/D+','/USBC/D-','/USBC/UD+','/USBC/UD-','Net-(U9-UD+)','Net-(U9-UD-)','Net-(U9-DD+)','Net-(U9-DD-)','USB_OTG_FS_DP','USB_OTG_FS_DM']
ns=d['net_settings'];base=ns['classes'][0];base['clearance']=.15
def c(n,p,**k):
    r={x:base[x] for x in('bus_width','line_style','pcb_color','schematic_color','wire_width')};r.update(name=n,priority=p,**k);return r
ns['classes']+=[c('PRI',2),c('Power',1,track_width=.4,clearance=.2),c('USB',0,track_width=.26,clearance=.15,diff_pair_width=.26,diff_pair_gap=.2)]
a={}
for n,l in(('PRI',PRI),('Power',PW),('USB',USB)):
    for x in l:a.setdefault(x,[]).append(n)
ns['netclass_assignments']=a
json.dump(d,open(out+'/EEG_Kicad_Project.kicad_pro','w'),indent=2)
shutil.copy(dru,out+'/EEG_Kicad_Project.kicad_dru')
