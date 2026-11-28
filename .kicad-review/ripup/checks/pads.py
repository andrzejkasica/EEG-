import re,math,sys,json
def pads(p):
    s=open(p).read();out={}
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"\s*\(layer "([^"]+)"\)(.*?)\n\t\)',s,re.S):
        b=m.group(3); ref=re.search(r'\(property "Reference" "([^"]+)"',b).group(1)
        a=re.search(r'\n\t\t\(at ([\d\.\-]+) ([\d\.\-]+)( [\d\.\-]+)?\)',b); x,y,r=float(a.group(1)),float(a.group(2)),float(a.group(3) or 0)
        L=[]
        for q in re.finditer(r'\(pad "([^"]*)" (\w+) (\w+)\s*\(at ([-\d\.]+) ([-\d\.]+)( [-\d\.]+)?\)\s*\(size ([-\d\.]+) ([-\d\.]+)\)(.*?)\n\t\t\)',b,re.S):
            px,py=float(q.group(4)),float(q.group(5)); pa=float(q.group(6) or 0); t=math.radians(-r)
            gx=x+px*math.cos(t)-py*math.sin(t); gy=y+px*math.sin(t)+py*math.cos(t)
            n=re.search(r'\(net \d+ "([^"]*)"\)',q.group(9)); w,h=float(q.group(7)),float(q.group(8))
            ang=(pa)%180
            if abs(ang-90)<1: w,h=h,w
            L.append(dict(p=q.group(1),x=round(gx,4),y=round(gy,4),w=w,h=h,net=n.group(1) if n else '',typ=q.group(2),layer=m.group(2)))
        out[ref]=L
    return out
if __name__=='__main__':
    d=pads(sys.argv[1])
    for r in sys.argv[2].split(','):
        for q in d[r]: print(r,q['p'],q['x'],q['y'],q['w'],q['h'],q['layer'],q['net'].split('/')[-1])
