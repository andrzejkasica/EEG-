#!/bin/bash
# save the open board, then DRC + parity on a scratch copy
set -e; S=${S:-$(mktemp -d)}; P=$(cd $(dirname $0)/../../hardware/EEG_Kicad_Project; pwd); H=$(cd $(dirname $0); pwd)
PY=~/Documents/Repos/KiCAD-MCP-Server/.venv/bin/python
$PY -c "from kipy import KiCad; KiCad().get_board().save()"; sleep 1
rm -rf $S/p; mkdir -p $S/p; cp -r $P/*.kicad_* $P/*-lib-table $P/EEG_custom.pretty $S/p/; cd $S/p
kicad-cli pcb drc --schematic-parity --severity-all --format json -o d.json EEG_Kicad_Project.kicad_pcb | tail -4
$PY - <<'X'
import json,collections
d=json.load(open('d.json'))
print('violations',collections.Counter((v['severity'],v['type']) for v in d['violations'])); print('unconnected',len(d['unconnected_items']),'parity',len(d['schematic_parity']))
for v in [v for v in d['violations'] if v['severity']=='error']+d['unconnected_items']+d['schematic_parity']:
    print(v['type'],v['description'][:110],[(i['description'][:70],i['pos']) for i in v['items']])
X
$PY $H/critholes.py 0.1 | tail -n +2
