import sys, pcbnew
print('version', pcbnew.GetBuildVersion())
for n in ('INHERITED','NONE','THERMAL','FULL','THT_THERMAL'):
    v = getattr(pcbnew, 'ZONE_CONNECTION_'+n); print(n, int(v), pcbnew.PrintZoneConnection(v))
b = pcbnew.LoadBoard(sys.argv[1])
print('loaded', b.GetFootprints().size() if hasattr(b.GetFootprints(),'size') else len(b.GetFootprints()))
names = {int(getattr(pcbnew,'ZONE_CONNECTION_'+n)): n for n in ('INHERITED','NONE','THERMAL','FULL','THT_THERMAL')}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in ('U3','U2','U6','Y1','U7','J1','J2','J3','J4','J5','JP1','U1','C4','U10'):
        print(r, 'fp local zc', names.get(int(fp.GetLocalZoneConnection())))
        for p in fp.Pads():
            if p.GetNetname() in ('GND','GND_PRI') or r=='JP1':
                print('   pad', p.GetNumber(), p.GetNetname(), 'local', names.get(int(p.GetLocalZoneConnection())), 'override', names.get(int(p.GetZoneConnectionOverrides(None))))
for z in b.Zones():
    if z.GetZoneName() in ('F_GND','F_GND_PRI','B_GND'):
        print('zone', z.GetZoneName(), names.get(int(z.GetPadConnection())))
