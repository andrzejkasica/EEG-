"""Restore In2_GND_FILL and the +2V5 zone (as B.Cu B_U3_2V5) from the pre-rip-up snapshot; set U3-area outlines."""
import sys,uuid,re
sys.path.insert(0,__file__.rsplit('/',1)[0]); from zonelib import zone_span,setpoly,balanced
P,SNAP=sys.argv[1],sys.argv[2]; s=open(P).read(); snap=open(SNAP).read()
add=''
if not zone_span(s,'In2_GND_FILL'):
    j,k=zone_span(snap,'In2_GND_FILL'); z=snap[j:k]
    add+='\t'+z+'\n'
if not zone_span(s,'B_U3_2V5'):
    j,k=zone_span(snap,'In2_PWR_2V5'); z=snap[j:k]
    z=z.replace('(name "In2_PWR_2V5")','(name "B_U3_2V5")')
    z=re.sub(r'\(layers? "In2\.Cu"\)','(layer "B.Cu")',z)
    z=re.sub(r'\(uuid "[^"]*"\)',f'(uuid "{uuid.uuid4()}")',z,count=1)
    add+='\t'+z+'\n'
# strip fills in restored blocks
k=s.rfind('\n\t(embedded_fonts'); s=s[:k+1]+add+s[k+1:]
s=setpoly(s,'B_U3_2V5',[(155.85,125.3),(161.5,125.3),(161.5,134.65),(155.85,134.65)])
s=setpoly(s,'In2_GND_FILL',[(124.1,100),(180,100),(180,160),(124.1,160)])
s=setpoly(s,'In2_PWR_N2V5',[(152,114.5),(164.9,114.5),(164.9,143),(160.5,143),(160.5,154.8),(152,154.8)])
if not zone_span(s,'In2_SPI_GND'):
    j,k=zone_span(s,'In2_GND_FILL'); zz=s[j:k].replace('(name "In2_GND_FILL")','(name "In2_SPI_GND")')
    zz=re.sub(r'\(uuid "[^"]*"\)',f'(uuid "{uuid.uuid4()}")',zz,count=1)
    zz=re.sub(r'\(hatch','(priority 3)\n\t\t(hatch',zz,count=1) if '(priority' not in zz else re.sub(r'\(priority \d+\)','(priority 3)',zz)
    k2=s.rfind('\n\t(embedded_fonts'); s=s[:k2+1]+'\t'+zz+'\n'+s[k2+1:]
s=setpoly(s,'In2_SPI_GND',[(142.85,118.75),(151.95,118.75),(151.95,132.25),(142.85,132.25)])
assert balanced(s),'unbalanced'
open(P,'w').write(s); print('zones restored/updated')
