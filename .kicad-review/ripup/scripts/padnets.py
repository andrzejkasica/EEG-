"""Set pad nets from a kicad-cli netlist (pin-level): updates pads whose net differs, adding net declarations as needed."""
import re,sys
P,NET=sys.argv[1],sys.argv[2]; s=open(P).read(); n=open(NET).read()
want={}
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)\)\s*\)\s*(?=\(net |\)\s*\)\s*$)',n,re.S):
    for r,p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',m.group(2)): want[(r,p)]=m.group(1)
decl=dict((b,a) for a,b in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s)); mx=max(map(int,decl.values()))
newdecl=''
def code(name):
    global mx,newdecl
    if name not in decl: mx+=1; decl[name]=str(mx); newdecl+=f'\n\t(net {mx} "{name}")'
    return decl[name]
ch=[]
def fp(m):
    b=m.group(0); ref=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
    def pad(q):
        p=q.group(1); body=q.group(2)
        w=want.get((ref,p))
        if w is None: return q.group(0)
        cur=re.search(r'\(net \d+ "([^"]*)"\)',body)
        if cur and cur.group(1)==w: return q.group(0)
        if w.startswith('unconnected-') and cur and cur.group(1).startswith('unconnected-') : pass
        ch.append((ref,p,cur.group(1) if cur else None,w))
        nb=re.sub(r'\(net \d+ "[^"]*"\)',f'(net {code(w)} "{w}")',body,count=1) if cur else body
        return f'(pad "{p}"'+nb
    return re.sub(r'\(pad "([^"]*)"(.*?\n\t\t\))',pad,b,flags=re.S)
s=re.sub(r'\n\t\(footprint "[^"]+"(.*?)\n\t\)',fp,s,flags=re.S)
k=s.rfind(re.findall(r'\n\t\(net \d+ "[^"]*"\)',s)[-1])+len(re.findall(r'\n\t\(net \d+ "[^"]*"\)',s)[-1])
s=s[:k]+newdecl+s[k:]
open(P,'w').write(s)
for c in ch: print(c)
print(len(ch),'pads changed; new nets:',newdecl.count('(net'))
