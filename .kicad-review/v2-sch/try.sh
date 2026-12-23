S=/tmp/claude-1000/s/502208575553/scratchpad; R=~/Documents/Repos/EEG-; H=$R/.kicad-review/v2-sch; rm -rf $S/t; mkdir -p $S/t/p
for f in $(cd $R; git ls-files hardware/EEG_Kicad_Project); do git -C $R show HEAD:$f > /dev/null && mkdir -p $S/t/p/$(dirname ${f#hardware/EEG_Kicad_Project/}) && git -C $R show HEAD:$f > $S/t/p/${f#hardware/EEG_Kicad_Project/}; done
cd $H; SPI=${SPI:-1} python3 draw.py $S/t/p || exit 1; cd $S/t; M=p/EEG_Kicad_Project.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o n.net $M 2>&1 | grep -iE 'error|fail'
kicad-cli sch erc --severity-all --format json -o e.json $M | grep Found; kicad-cli sch export pdf -o s.pdf $M >/dev/null
python3 $H/cmp.py $S/base.net n.net $1 | head -40
python3 - <<'X'
import json,collections;d=json.load(open('e.json'));c=collections.Counter()
for s in d['sheets']:
  for v in s['violations']:
    c[v['type']]+=1
    if c[v['type']]<5: print(s['path'],v['type'],v['severity'],v['description'][:90],[(i['description'],i['pos']) for i in v['items']][:2])
print(c)
X
pdftoppm -r 130 -png s.pdf s; ls
