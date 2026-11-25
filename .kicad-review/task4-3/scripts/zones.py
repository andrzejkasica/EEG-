# Adds Task 4.3 copper zones (unfilled) to a board file. usage: zones.py in.kicad_pcb out.kicad_pcb
import sys,uuid
src,out=sys.argv[1:3]
t=open(src).read()
NET={'GND':2,'+5V':15,'-5V':29,'+2V5':33,'-2V5':42,'+3V3':57,'+5V_PRI':58,'GND_PRI':123}
def Z(name,net,layer,x1,y1,x2,y2,prio=0,gap=0.3):
    return (f'\t(zone\n\t\t(net {NET[net]})\n\t\t(net_name "{net}")\n\t\t(layer "{layer}")\n\t\t(uuid "{uuid.uuid4()}")\n'
      f'\t\t(name "{name}")\n\t\t(hatch edge 0.5)\n'+(f'\t\t(priority {prio})\n' if prio else '')+
      f'\t\t(connect_pads\n\t\t\t(clearance 0.25)\n\t\t)\n\t\t(min_thickness 0.2)\n\t\t(filled_areas_thickness no)\n'
      f'\t\t(fill yes\n\t\t\t(thermal_gap {gap})\n\t\t\t(thermal_bridge_width 0.4)\n\t\t)\n'
      f'\t\t(polygon\n\t\t\t(pts\n\t\t\t\t(xy {x1} {y1}) (xy {x2} {y1}) (xy {x2} {y2}) (xy {x1} {y2})\n\t\t\t)\n\t\t)\n\t)\n')
L,R=(100,117.9),(124.1,180)   # barrier band 118-124 stays empty (ISO_BARRIER)
z=''
z+=Z('In1_GND_PRI','GND_PRI','In1.Cu',L[0],100,L[1],160)
z+=Z('In1_GND','GND','In1.Cu',R[0],100,R[1],160)
z+=Z('In2_5V_PRI','+5V_PRI','In2.Cu',L[0],100,L[1],160)
z+=Z('In2_PWR_3V3','+3V3','In2.Cu',R[0],100,152,135,prio=1)
z+=Z('In2_PWR_5V','+5V','In2.Cu',R[0],135,152,160,prio=1)
z+=Z('In2_PWR_2V5','+2V5','In2.Cu',152,117,166,130,prio=2)
z+=Z('In2_PWR_N2V5','-2V5','In2.Cu',152,130,166,143,prio=2)
for lay,tag in (('F.Cu','F'),('B.Cu','B')):
    z+=Z(f'{tag}_GND_PRI','GND_PRI',lay,L[0],100,L[1],160,gap=0.4)
    z+=Z(f'{tag}_GND','GND',lay,R[0],100,R[1],160,gap=0.4)
t=t.rstrip();t=t[:-1].rstrip('\n')+'\n'+z+')\n'
open(out,'w').write(t)
