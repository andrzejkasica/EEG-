# Remove all segments of given nets that lie (both ends) inside a box; optionally vias of listed nets. usage: ripbox.py in out x1 y1 x2 y2 net1,net2 [via_nets]
import re,sys
src,out,x1,y1,x2,y2,nets=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:7]),sys.argv[7].split(',')
vn=sys.argv[8].split(',') if len(sys.argv)>8 else []
t=open(src).read();code={n:c for c,n in re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t)}
ids={code[n] for n in nets};vids={code[n] for n in vn};k=0
def ins(x,y):return x1<=x<=x2 and y1<=y<=y2
def seg(m):
    global k
    a,b,c,d,n=m.group(1),m.group(2),m.group(3),m.group(4),m.group(5)
    if n in ids and ins(float(a),float(b)) and ins(float(c),float(d)):k+=1;return ''
    return m.group(0)
t=re.sub(r'\t\(segment\n\t\t\(start ([\d.-]+) ([\d.-]+)\)\n\t\t\(end ([\d.-]+) ([\d.-]+)\)\n\t\t\(width [\d.]+\)\n\t\t\(layer "[^"]+"\)\n\t\t\(net (\d+)\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n',seg,t)
def via(m):
    global k
    if m.group(3) in vids and ins(float(m.group(1)),float(m.group(2))):k+=1;return ''
    return m.group(0)
t=re.sub(r'\t\(via\n\t\t\(at ([\d.]+) ([\d.]+)\)\n\t\t\(size [\d.]+\)\n\t\t\(drill [\d.]+\)\n\t\t\(layers "F.Cu" "B.Cu"\)\n\t\t\(net (\d+)\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n',via,t)
open(out,'w').write(t);print('removed',k)
