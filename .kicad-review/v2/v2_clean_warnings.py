"""V2: fix the causes of the 7 DRC warnings instead of excluding them. Usage: v2_clean_warnings.py PROJECT_DIR (edits files on disk).
TP6/R38: drawing back to library values. J1: peg-hole layers as in library. U10-U12: same position, stored the way KiCad stores bottom parts.
U7: project footprint with a gap in the silkscreen line over the isolation slot."""
import re,sys,json,uuid,os
D=sys.argv[1]+'/'; B=D+'EEG_Kicad_Project.kicad_pcb'; s=open(B).read()
def sub(r,fn):
    global s
    f=[f for f in re.findall(r'\n\t\(footprint .*?\n\t\)',s,re.S) if f'"Reference" "{r}"' in f]; assert len(f)==1; g=fn(f[0]); assert g!=f[0],r; s=s.replace(f[0],g)
def once(t,a,b): assert t.count(a)==1,(a,t.count(a)); return t.replace(a,b)
def tp6(f):
    g,n=re.subn(r'(\(fp_text user "\$\{REFERENCE\}"\s*\(at )[^)]*\)',r'\g<1>0 -1.45 0)',once(f,'(end 0 -0.7)','(end 0 0.7)')); assert n==1; return g
def r38(f):
    for a,b in(('(start -0.167619 -0.38)','(start -0.167621 -0.38)'),('(end 0.167621 -0.379999)','(end 0.167621 -0.38)'),('(start -0.167621 0.379999)','(start -0.167621 0.38)'),('(end 0.167619 0.38)','(end 0.167621 0.38)'),('(start -1.11 0.469998)','(start -1.11 -0.47)'),('(end 1.11 -0.469998)','(end 1.11 0.47)'),('(start -0.525 0.269998)','(start -0.525 -0.27)'),('(end 0.525 -0.269998)','(end 0.525 0.27)')): f=once(f,a,b)
    return f
def j1(f):
    g,n=re.subn(r'(\(pad "" np_thru_hole.*?\(layers )"\*\.Cu"',r'\1"F&B.Cu"',f,flags=re.S); assert n==2; return g
sub('TP6',tp6); sub('R38',r38); sub('J1',j1)
neg=lambda v:'0' if float(v)==0 else(v[1:] if v[0]=='-' else '-'+v)
def turn(f):
    h=re.search(r'\n\t\t\(at (\S+) (\S+) (\S+)\)',f); i,j=h.span(); a=(float(h[3])+180+180)%360-180
    head,tail=f[:i],f[j:]; k=tail.index('(model'); body,model=tail[:k],tail[k:]
    body=re.sub(r'\((start|end|xy) (\S+) ([^\s)]+)\)',lambda m:f'({m[1]} {neg(m[2])} {neg(m[3])})',body)
    def at(m): return f'{m[1]}(at {neg(m[2])} {neg(m[3])}{m[4] or ""})'
    body=re.sub(r'(\((?:property "[^"]*" "(?:[^"\\]|\\.)*"|fp_text user "[^"]*")\s*)\(at (\S+) ([^\s)]+)( [^)]*)?\)',at,body)
    body=re.sub(r'(\(pad "[^"]*" smd roundrect\s*)\(at (\S+) (\S+) ([^)]+)\)',lambda m:f'{m[1]}(at {neg(m[2])} {neg(m[3])} {(float(m[4])+180)%360:g})',body)
    return head+f'\n\t\t(at {h[1]} {h[2]} {a:g})'+body+model
for r in('U10','U11','U12'): sub(r,turn)
OLD='Converter_DCDC:Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT'; N='Converter_DCDC_TRACO_TMA-05xxS_12xxS_Single_THT_SlotGap'; NEW='EEG_custom:'+N
def gap(t,ind):
    m=[m for m in re.finditer(r'\n'+ind+r'\(fp_line\n.*?\n'+ind+r'\)',t,re.S) if '(start 1.285 -2.21)' in m[0] and '(end 1.285 17.51)' in m[0] and 'F.SilkS' in m[0]]; assert len(m)==1; x=m[0][0]
    a=x.replace('(end 1.285 17.51)','(end 1.285 4.3)'); b=re.sub(r'\(uuid "[^"]*"\)',f'(uuid "{uuid.uuid4()}")',x.replace('(start 1.285 -2.21)','(start 1.285 5.86)'))
    return t.replace(x,a+b)
sub('U7',lambda f:gap(once(f,OLD,NEW),'\t\t')); open(B,'w').write(s)
l=open('/usr/share/kicad/footprints/Converter_DCDC.pretty/'+OLD.split(':')[1]+'.kicad_mod').read()
os.makedirs(D+'EEG_custom.pretty',exist_ok=True); open(D+'EEG_custom.pretty/'+N+'.kicad_mod','w').write(gap(l.replace(OLD.split(':')[1],N),'\t'))
assert not os.path.exists(D+'fp-lib-table')
open(D+'fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "EEG_custom")(type "KiCad")(uri "${KIPRJMOD}/EEG_custom.pretty")(options "")(descr "Project-local footprints (EEG board)"))\n)\n')
p=D+'power.kicad_sch'; t=open(p).read(); k=t.rindex(f'(property "Footprint" "{OLD}"'); assert t.rindex('(property "Reference" "U7"',0,k)>t.index('\n\t(symbol\n')   # placed symbol only, not the cached library copy
open(p,'w').write(t[:k]+t[k:].replace(OLD,NEW,1))
p=D+'EEG_Kicad_Project.kicad_pro'; t=open(p).read(); q,n=re.subn(r'"drc_exclusions": \[.*?\n      \]','"drc_exclusions": []',t,flags=re.S); assert n==1; json.loads(q); open(p,'w').write(q)
