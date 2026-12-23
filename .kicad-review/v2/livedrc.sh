#!/bin/bash
# DRC of the board as it is in the KiCad window, without saving it. livedrc.sh SCRATCHDIR
H=$(cd $(dirname $0);pwd); P=$H/../../hardware/EEG_Kicad_Project; d=$1/u_live; rm -rf $d; mkdir -p $d; cp -r $P/*.kicad_{dru,pro,sch,sym} $P/*-lib-table $P/EEG_custom.pretty $d/
~/Documents/Repos/KiCAD-MCP-Server/.venv/bin/python -c "
from kipy import KiCad
open('$d/EEG_Kicad_Project.kicad_pcb','w').write(KiCad().get_board().get_as_string())"
cd $d; kicad-cli pcb drc --schematic-parity --severity-all --format json -o d.json EEG_Kicad_Project.kicad_pcb >/dev/null
python3 - <<'X'
import json,collections
d=json.load(open('d.json')); print(dict(collections.Counter(v['type'] for v in d['violations'])),'unconnected',len(d['unconnected_items']),'parity',len(d['schematic_parity']))
for v in d['violations']+d['unconnected_items']+d['schematic_parity']:
    if not v['type'].startswith('silk') and v['type']!='lib_footprint_mismatch': print(v['type'],v['description'][-45:],[(i['description'][:60],i['pos']['x'],i['pos']['y']) for i in v['items']])
X
