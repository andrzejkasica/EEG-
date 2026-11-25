# usage: nudgevia.py in out x,y,dx,dy [x,y,dx,dy ...]  -- move a via and the segment ends on it
import sys,re
src,out=sys.argv[1:3];t=open(src).read()
for a in sys.argv[3:]:
    x,y,dx,dy=map(float,a.split(','))
    nx,ny=round(x+dx,3),round(y+dy,3)
    pat=re.compile(r'(\(via\n\t\t\(at )([\d.]+) ([\d.]+)(\))')
    done=0
    def v(m):
        global done
        if abs(float(m.group(2))-x)<1e-3 and abs(float(m.group(3))-y)<1e-3:done+=1;return f'{m.group(1)}{nx} {ny}{m.group(4)}'
        return m.group(0)
    t=pat.sub(v,t)
    def seg(m):
        sx,sy=float(m.group(2)),float(m.group(3))
        if abs(sx-x)<1e-3 and abs(sy-y)<1e-3:return f'{m.group(1)}{nx} {ny}{m.group(4)}'
        return m.group(0)
    t=re.sub(r'(\((?:start|end) )([\d.-]+) ([\d.-]+)(\))',seg,t) if False else t
    def pt(m):
        px,py=float(m.group(2)),float(m.group(3))
        return f'{m.group(1)}{nx} {ny})' if abs(px-x)<1e-3 and abs(py-y)<1e-3 else m.group(0)
    # only inside segment blocks
    t=re.sub(r'\(segment\n(?:\t\t.*\n)*?\t\)\n',lambda b:re.sub(r'(\((?:start|end) )([\d.-]+) ([\d.-]+)\)',pt,b.group(0)),t)
    print('via',x,y,'->',nx,ny,'moved',done)
open(out,'w').write(t)
