# BUGGY (writes an extra ")" that truncates the board): kept for history only, use zonelib.setpoly
"""In2: solid AVSS (-2V5) under U3 + its cap rows; In2 +2V5 zone becomes a small B.Cu +2V5 pour under U3."""
import re,sys
P=sys.argv[1]; s=open(P).read()
def setpoly(s,name,pts,layer=None,newname=None):
    m=re.search(r'\n\t\(zone((?:(?!\n\t\)).)*?\(name "%s"\).*?)\n\t\)'%re.escape(name),s,re.S)
    z=m.group(0)
    z2=re.sub(r'\(pts.*?\)\s*\)','(pts\n\t\t\t\t'+' '.join(f'(xy {x} {y})' for x,y in pts)+'\n\t\t\t)\n\t\t)',z,count=1,flags=re.S)
    if layer: z2=re.sub(r'\(layers? "In2\.Cu"\)',f'(layer "{layer}")',z2)
    if newname: z2=z2.replace(f'(name "{name}")',f'(name "{newname}")')
    return s.replace(z,z2)
s=setpoly(s,'In2_PWR_N2V5',[(152,116.5),(164.9,116.5),(164.9,143),(152,143)])
s=setpoly(s,'In2_PWR_2V5',[(155.85,125.3),(161.5,125.3),(161.5,134.1),(155.85,134.1)],layer='B.Cu',newname='B_U3_2V5')
open(P,'w').write(s)
print("ok")
