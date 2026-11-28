# list vias whose copper is closer than GAP to any SMD pad (tented-via mask-web / solder-wicking check)
import re,sys,math,os;sys.path.insert(0,os.path.dirname(__file__));from pads import pads
B=sys.argv[1];GAP=float(sys.argv[2]) if len(sys.argv)>2 else 0.2
s=open(B).read();nets=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s))
V=[(float(a),float(b),float(sz),nets[n]) for a,b,sz,n in re.findall(r'\(via\s*\(at ([\d\.\-]+) ([\d\.\-]+)\)\s*\(size ([\d\.]+)\)\s*\(drill [\d\.]+\)\s*\(layers[^)]*\)\s*\(net (\d+)',s)]
P=pads(B);out=[]
def gap(x,y,sz,q): return math.hypot(max(abs(x-q['x'])-q['w']/2,0),max(abs(y-q['y'])-q['h']/2,0))-sz/2
for x,y,sz,n in V:
  for r,L in P.items():
    for q in L:
      if q['typ']!='smd': continue
      g=gap(x,y,sz,q)
      if g<GAP: out.append((round(g,3),r+'.'+q['p'],q['net'],n,x,y))
for o in sorted(out,key=lambda o:(o[4],o[5])): print(*o)
print(len(set((o[4],o[5]) for o in out)),'vias below',GAP)
