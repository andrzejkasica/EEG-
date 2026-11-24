"""Apply P-41-1..5 to the EEG project (run with KiCad closed). Usage: apply_41.py <project dir> <dru>"""
import re, json, sys, uuid, shutil
P, DRU = sys.argv[1], sys.argv[2]
pcb, pro = P+'/EEG_Kicad_Project.kicad_pcb', P+'/EEG_Kicad_Project.kicad_pro'
uid = lambda: str(uuid.uuid4())
t = open(pcb).read()
assert 'In1.Cu" signal' not in t and '(stackup' not in t and '"H1"' not in t
def sub1(a, b):
    global t
    assert t.count(a) == 1, (a, t.count(a)); t = t.replace(a, b)
# P-41-1 layers + stackup
sub1('\t\t(0 "F.Cu" signal)\n', '\t\t(0 "F.Cu" signal)\n\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n')
def L(n, ty, th=None, mat=None, er=None, lt=None):
    s = f'\t\t\t(layer "{n}"\n\t\t\t\t(type "{ty}")\n'
    if th is not None: s += f'\t\t\t\t(thickness {th})\n'
    if mat: s += f'\t\t\t\t(material "{mat}")\n'
    if er: s += f'\t\t\t\t(epsilon_r {er})\n\t\t\t\t(loss_tangent {lt})\n'
    return s + '\t\t\t)\n'
st = '\t\t(stackup\n' + L('F.SilkS','Top Silk Screen') + L('F.Paste','Top Solder Paste') \
 + L('F.Mask','Top Solder Mask',0.01524,None,3.8,0) + L('F.Cu','copper',0.035) \
 + L('dielectric 1','prepreg',0.2104,'7628',4.4,0.02) + L('In1.Cu','copper',0.0152) \
 + L('dielectric 2','core',1.065,'FR4',4.6,0.02) + L('In2.Cu','copper',0.0152) \
 + L('dielectric 3','prepreg',0.2104,'7628',4.4,0.02) + L('B.Cu','copper',0.035) \
 + L('B.Mask','Bottom Solder Mask',0.01524,None,3.8,0) + L('B.Paste','Bottom Solder Paste') + L('B.SilkS','Bottom Silk Screen') \
 + '\t\t\t(copper_finish "None")\n\t\t\t(dielectric_constraints no)\n\t\t)\n'
sub1('\t(setup\n', '\t(setup\n' + st)
# P-41-2 outline
add = f'\t(gr_rect\n\t\t(start 100 100)\n\t\t(end 180 160)\n\t\t(stroke\n\t\t\t(width 0.05)\n\t\t\t(type default)\n\t\t)\n\t\t(fill no)\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "{uid()}")\n\t)\n'
# P-41-3 holes
src = open('/usr/share/kicad/footprints/MountingHole.pretty/MountingHole_3.2mm_M3.kicad_mod').read()
for i, (x, y) in enumerate(((104,104),(176,104),(104,156),(176,156)), 1):
    f = re.sub(r'\n\t\((version|generator|generator_version) [^)]*\)', '', src)
    f = f.replace('(footprint "', '(footprint "MountingHole:', 1).replace('"REF**"', f'"H{i}"', 1)
    f = re.sub(r'\(uuid "[^"]*"\)', lambda m: f'(uuid "{uid()}")', f)
    f = f.replace('\t(layer "F.Cu")', f'\t(locked yes)\n\t(layer "F.Cu")\n\t(uuid "{uid()}")\n\t(at {x} {y})', 1)
    f, n = re.subn(r'\(attr ([^)]*)\)', r'(attr \1 board_only)', f, count=1); assert n == 1
    add += ''.join('\t'+l+'\n' for l in f.strip().split('\n'))
t = t.rstrip(); assert t.endswith(')')
t = t[:-1].rstrip('\n') + '\n' + add + ')\n'
open(pcb, 'w').write(t)
# P-41-4 netclasses
d = json.load(open(pro)); ns = d['net_settings']; base = ns['classes'][0]
assert len(ns['classes']) == 1 and base['name'] == 'Default'
base['clearance'] = 0.15
def c(n, p, **k):
    r = {x: base[x] for x in ('bus_width','line_style','pcb_color','schematic_color','wire_width')}; r.update(name=n, priority=p, **k); return r
ns['classes'] += [c('USB',0,track_width=0.28,clearance=0.15,diff_pair_width=0.28,diff_pair_gap=0.2,diff_pair_via_gap=0.25,via_diameter=0.6,via_drill=0.3),
                  c('Power',1,track_width=0.4,clearance=0.2,via_diameter=0.6,via_drill=0.3), c('PRI',2)]
PRI=['+5V_PRI','GND_PRI','/USBC/D+','/USBC/D-','/USBC/UD+','/USBC/UD-','/USBC/VDD1_ISO1','Net-(J1-CC1)','Net-(J1-CC2)','Net-(U9-UD+)','Net-(U9-UD-)']
PW=['+5V','+5V_PRI','/POWER_SUPPLY/5V_REG','/POWER_SUPPLY/5V_L1','+3V3','+2V5','-2V5','-5V','GND','GND_PRI']
USB=['/USBC/D+','/USBC/D-','/USBC/UD+','/USBC/UD-','Net-(U9-UD+)','Net-(U9-UD-)','Net-(U9-DD+)','Net-(U9-DD-)','USB_OTG_FS_DP','USB_OTG_FS_DM']
nets = set(re.findall(r'\n\t\(net \d+ "([^"]*)"\)', t)); a = {}
for n, l in (('PRI',PRI),('Power',PW),('USB',USB)):
    for x in l: assert x in nets, x; a.setdefault(x, []).append(n)
ns['netclass_assignments'] = a
s = json.dumps(d, indent=2, ensure_ascii=False); open(pro, 'w').write(s + '\n')
# P-41-5 rules
shutil.copy(DRU, P+'/EEG_Kicad_Project.kicad_dru')
