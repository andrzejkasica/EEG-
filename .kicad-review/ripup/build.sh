#!/bin/bash
# build.sh IN OUT NETLIST : strip routing, placement specs, pad nets from netlist, zones, all route specs, unfill
set -e; R=$(dirname $0); IN=$1; OUT=$2; NET=$3
cp $IN $OUT
python3 $R/scripts/strip.py $OUT
python3 $R/scripts/place.py $OUT $R/place_step1_tweaks.txt
python3 $R/scripts/place.py $OUT $R/place_step3.txt
for f in $R/place_step[4-9].txt; do [ -f $f ] && python3 $R/scripts/place.py $OUT $f; done
python3 $R/scripts/padnets.py $OUT $NET | tail -1
python3 $R/scripts/restore_zones.py $OUT $R/../snapshots/pre-ripup-2026-11-28/EEG_Kicad_Project.kicad_pcb
for f in $R/route_step*.txt; do echo -n "$(basename $f): "; python3 $R/scripts/route.py $OUT $f; done
python3 $R/scripts/tp_silk.py $OUT
python3 $R/scripts/unfill.py $OUT
python3 -c "import sys;sys.path.insert(0,'$R/scripts');from zonelib import balanced;s=open('$OUT').read();assert balanced(s);import re;print('balanced; footprints',len(re.findall(r'\n\t\(footprint',s)),'zones',len(re.findall(r'\n\t\(zone',s)))"
# optional: LABELS=1 re-places F.SilkS reference labels (needs kicad-cli; run from the repo root)
if [ "$LABELS" = "1" ]; then
  T=$(mktemp -d); cp $OUT $T/b.kicad_pcb; (cd $T && kicad-cli pcb export dxf --layers F.SilkS --erd --output-units mm -o dx b.kicad_pcb >/dev/null)
  LEND=0.5 python3 $R/../task4-3/scripts/labels.py $OUT $T/dx/b-F_Silkscreen.dxf $OUT.lbl && mv $OUT.lbl $OUT
  python3 -c "import sys;sys.path.insert(0,'$R/scripts');from zonelib import balanced;assert balanced(open('$OUT').read())"; echo labels placed
fi
