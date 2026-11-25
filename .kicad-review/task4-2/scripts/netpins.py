import re,sys,json
t=open(sys.argv[1]).read();out={}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\n    \(net |\n  \)\n)',t,re.S):
    for r,p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',m.group(2)): out.setdefault(r,{})[p]=m.group(1)
json.dump(out,open(sys.argv[2],'w'),indent=0,sort_keys=True)
