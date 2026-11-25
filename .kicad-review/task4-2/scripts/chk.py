import sys,json,math,re,collections
from geo import load
F=load(sys.argv[1]+'/EEG_Kicad_Project.kicad_pcb')
PRI={'+5V_PRI','GND_PRI','/USBC/D+','/USBC/D-','/USBC/UD+','/USBC/UD-','/USBC/VDD1_ISO1','Net-(J1-CC1)','Net-(J1-CC2)','Net-(U9-UD+)','Net-(U9-UD-)'}
A=[]
for r,f in F.items():
    X,Y,a=f['at'][:3];c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in f['pads']:
        x=X+p['x']*c+p['y']*s;y=Y-p['x']*s+p['y']*c;t=math.radians(p['r']+a)
        hw=abs(p['w']*math.cos(t))/2+abs(p['h']*math.sin(t))/2
        A.append((r,p['n'],p['net'],x,y,hw))
bad=[(r,n,k,round(x,2)) for r,n,k,x,y,h in A if r[0]!='H' and not(r=='J1') and ((k in PRI)!=(x<121))]
print('pad side bad:',bad)
print('outside 118/124:',sorted({(r,n,round(x-h,2),round(x+h,2)) for r,n,k,x,y,h in A if x+h>118 and x-h<124}))
d=lambda a,b:round(math.dist(F[a]['at'][:2],F[b]['at'][:2]),1)
print('U2-U3',d('U2','U3'),'U2-J4',d('U2','J4'),'U7-U3',d('U7','U3'),'U7-J4',d('U7','J4'))
sup={'+5V','+3V3','+2V5','-2V5','-5V','+5V_PRI','/POWER_SUPPLY/5V_REG','/USBC/VDD1_ISO1','/ANALOG_IN/VREFP','/STM32/NRST','Net-(U1-VCAP_1)','Net-(U4-OUT)','Net-(U6-NR)','Net-(U4-NR)','Net-(D3-K)','Net-(U2-OUT)'}|{f'/ANALOG_IN/VCAP{i}' for i in range(1,5)}
for r in sorted(F):
    if r[0]=='U' and r not in('U10','U11','U12'):
        for q in A:
            if q[0]==r and q[2] in sup:
                D=min((math.dist(q[3:5],c[3:5]),c[0]) for c in A if c[0][0]=='C' and c[2]==q[2])
                if D[0]>3: print(' >3mm',r,q[1],q[2],D[1],round(D[0],2))
