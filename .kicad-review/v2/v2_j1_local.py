"""V2: J1 uses a project footprint whose peg-hole layers are "*.Cu", the form KiCad writes on every board save (library: "F&B.Cu"). Usage: v2_j1_local.py PROJECT_DIR"""
import re,sys
D=sys.argv[1]+'/'; N='USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'; OLD='Connector_USB:'+N; NEW='EEG_custom:'+N+'_4Layer'
l=open('/usr/share/kicad/footprints/Connector_USB.pretty/'+N+'.kicad_mod').read()
l=l.replace(f'(footprint "{N}"',f'(footprint "{N}_4Layer"'); l,n=re.subn(r'(\(pad "" np_thru_hole.*?\(layers )"F&B\.Cu"',r'\1"*.Cu"',l,flags=re.S); assert n==2
open(D+f'EEG_custom.pretty/{N}_4Layer.kicad_mod','w').write(l)
p=D+'EEG_Kicad_Project.kicad_pcb'; s=open(p).read(); f=[f for f in re.findall(r'\n\t\(footprint .*?\n\t\)',s,re.S) if '"Reference" "J1"' in f]; assert len(f)==1 and f[0].count(OLD)==1
g=re.sub(r'(\(pad "" np_thru_hole.*?\(layers )"(?:F&B|\*)\.Cu"',r'\1"*.Cu"',f[0].replace(OLD,NEW),flags=re.S); open(p,'w').write(s.replace(f[0],g))
p=D+'usb.kicad_sch'; t=open(p).read(); a=f'(property "Footprint" "{OLD}"'; assert t.count(a)==1; k=t.index(a); assert k>t.index('\n\t(symbol\n'); open(p,'w').write(t.replace(a,a.replace(OLD,NEW)))
