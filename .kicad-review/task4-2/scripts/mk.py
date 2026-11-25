import re,uuid,sys,os,shutil
from place import P
src,out=sys.argv[1],sys.argv[2]
uid=lambda:str(uuid.uuid4())
t=open(src+'/EEG_Kicad_Project.kicad_pcb').read()
seen=set()
def fp(m):
    b=m.group(0);r=re.search(r'"Reference" "([^"]+)"',b).group(1)
    if r.startswith('H'):
        seen.add(r); return re.sub(r'(\(property "Reference" "H\d"(?:.*?)\(layer "F\.SilkS"\))',r'\1\n\t\t\t(hide yes)',b,count=1,flags=re.S)
    x,y,a=P[r];seen.add(r)
    at=re.search(r'\n\t\t\(at ([^)]*)\)',b);old=at.group(1).split();o=float(old[2]) if len(old)>2 else 0
    b=b[:at.start()]+f'\n\t\t(at {x:g} {y:g}'+(f' {a}' if a else '')+')'+b[at.end():]
    d=a-o
    def pad(q):
        v=q.group(2).split();rr=((float(v[2]) if len(v)>2 else 0)+d)%360
        return f'{q.group(1)}(at {v[0]} {v[1]}'+(f' {rr:g}' if rr else '')+')'
    return re.sub(r'(\n\t\t\(pad "[^"]*" \w+ \w+\n\t\t\t)\(at ([^)]*)\)',pad,b)
t=re.sub(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',fp,t,flags=re.S)
assert set(P)<=seen,set(P)-seen
st='\n\t\t(stroke\n\t\t\t(width 0.05)\n\t\t\t(type default)\n\t\t)\n\t\t(layer "Edge.Cuts")'
def ln(a,b,c,d): return f'\t(gr_line\n\t\t(start {a} {b})\n\t\t(end {c} {d}){st}\n\t\t(uuid "{uid()}")\n\t)\n'
def arc(a,b,c): return f'\t(gr_arc\n\t\t(start {a[0]} {a[1]})\n\t\t(mid {b[0]} {b[1]})\n\t\t(end {c[0]} {c[1]}){st}\n\t\t(uuid "{uid()}")\n\t)\n'
add=ln(120.5,138,120.5,146)+ln(121.5,138,121.5,146)+arc((120.5,138),(121,137.5),(121.5,138))+arc((121.5,146),(121,146.5),(120.5,146))
def area(name,x1,y1,x2,y2,layers,**k):
    k={'tracks':'allowed','vias':'allowed','pads':'allowed','copperpour':'allowed','footprints':'allowed',**k}
    return f'\t(zone\n\t\t(net 0)\n\t\t(net_name "")\n\t\t(layers {layers})\n\t\t(uuid "{uid()}")\n\t\t(name "{name}")\n\t\t(hatch edge 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n\t\t(min_thickness 0.25)\n\t\t(keepout\n'+''.join(f'\t\t\t({a} {b})\n' for a,b in k.items())+f'\t\t)\n\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n\t\t)\n\t\t(polygon\n\t\t\t(pts\n\t\t\t\t(xy {x1} {y1}) (xy {x2} {y1}) (xy {x2} {y2}) (xy {x1} {y2})\n\t\t\t)\n\t\t)\n\t)\n'
cu='"F.Cu" "In1.Cu" "In2.Cu" "B.Cu"'; N='not_allowed'
add+=area('ISO_BARRIER',118,100,124,160,cu,tracks=N,vias=N,copperpour=N)
add+=area('U7_ESCAPE',116.9,141.3,125.1,142.7,cu)
# U7 body: courtyard bottom y=147.18 -> 1.5 mm beyond a 1 mm deeper body
add+=area('U7_BODY',113.57,147.19,133.57,149.6,'"F.Cu"',footprints=N,tracks=N,vias=N,copperpour=N)
import math
for i,(hx,hy) in enumerate(((104,104),(176,104),(104,156),(176,156)),1):
    z=area(f'H{i}_KEEPOUT',0,0,1,1,cu,tracks=N,vias=N,copperpour=N)
    pts=' '.join(f'(xy {hx+4*math.cos(k*math.pi/16):.4f} {hy+4*math.sin(k*math.pi/16):.4f})' for k in range(32))
    add+=re.sub(r'\(xy 0 0\).*',lambda m:pts,z,count=1)
def txt(s,x,y,a=0,size=1,layer='F.SilkS',just=''):
    return f'\t(gr_text "{s}"\n\t\t(at {x} {y} {a})\n\t\t(layer "{layer}")\n\t\t(uuid "{uid()}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n{just}\t\t)\n\t)\n'
for i,n in enumerate(('CH1','CH2','CH3','CH4','CH5','CH6','CH7','CH8','REF','BIAS')): add+=txt(n,179.35,round(118.57+2.54*i+(.35 if n=='BIAS' else 0),2),90,.8)
add+=txt('ISOLATION BARRIER',120.2,129.4,90,.8)+txt('NO COPPER',121.8,129.4,90,.8)
add+=txt('PATIENT SIDE: NO MAINS-POWERED DEBUG',140,110.3,0,.8)+txt('WITH ELECTRODES ATTACHED',142,111.6,0,.8)
add+=txt('U7 keep-out >=1.5 mm (IF0505S body 7.0 mm)',123.5,148.4,0,.5,'Cmts.User')
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+add+')\n'
os.makedirs(out,exist_ok=True)
for f in os.listdir(src):
    if f.startswith('EEG') and f.endswith(('.kicad_pro','.kicad_dru','.kicad_sym')) or f.endswith('.kicad_sch') or f=='sym-lib-table': shutil.copy(src+'/'+f,out)
open(out+'/EEG_Kicad_Project.kicad_pcb','w').write(t)
