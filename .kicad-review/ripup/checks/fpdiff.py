import re,sys
def fps(p):
    s=open(p).read();d={}
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"\s*\(layer "([^"]+)"\)(.*?)\n\t\)',s,re.S):
        b=m.group(3); r=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
        a=re.search(r'\n\t\t\(at ([\d\.\-]+) ([\d\.\-]+)( [\d\.\-]+)?\)',b)
        d[r]=(float(a.group(1)),float(a.group(2)),float(a.group(3) or 0),m.group(2))
    return d,s
a,sa=fps(sys.argv[1]); b,sb=fps(sys.argv[2])
for r in sorted(set(a)|set(b)):
    if a.get(r)!=b.get(r): print(r,a.get(r),'->',b.get(r))
for k in ['segment','via','zone','filled_polygon']: print(k,sa.count('('+k),sb.count('('+k))
