# Push vias away from SMD pads along their stub track until the copper gap >= GAP. Edits route_step*.txt in place.
# usage: pushvias.py board.kicad_pcb GAP [MAXPUSH]
import re,sys,math,glob,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','checks'));from pads import pads
B=sys.argv[1];GAP=float(sys.argv[2]);MAXP=float(sys.argv[3]) if len(sys.argv)>3 else 0.5;MINOK=0.15
R=os.path.join(os.path.dirname(__file__),'..')
P=[q for L in pads(B).values() for q in L if q['typ']=='smd']
def g(x,y,sz,q): return math.hypot(max(abs(x-q['x'])-q['w']/2,0),max(abs(y-q['y'])-q['h']/2,0))-sz/2
def mingap(x,y,sz,layers=None): return min(g(x,y,sz,q) for q in P)
def fmt(v): return ('%.4f'%v).rstrip('0').rstrip('.')
def pt(s): a,b=s.split(',');return float(a),float(b)
files={f:open(f).read().split('\n') for f in sorted(glob.glob(R+'/route_step*.txt'))}
def short(n): return n
moved=[];skipped=[]
for f,lines in files.items():
  for i,l in enumerate(lines):
    if not l.startswith('V|'): continue
    _,net,c,sz,dr=l.split('#')[0].strip().split('|');x,y=pt(c);sz=float(sz)
    if mingap(x,y,sz)>=GAP: continue
    # incident segments of this net, across all files
    inc=[]
    for f2,L2 in files.items():
      for j,l2 in enumerate(L2):
        p=l2.split('#')[0].strip().split('|')
        if p[0]!='T' or p[1]!=net: continue
        pts=[pt(s) for s in p[4].split()]
        for k,q in enumerate(pts):
          if abs(q[0]-x)<1e-4 and abs(q[1]-y)<1e-4:
            for kk in (k-1,k+1):
              if 0<=kk<len(pts): inc.append((f2,j,k,kk,pts))
    # via lying mid-segment of a same-net track (not at an endpoint): leave it for hand fixing
    def onseg(px,py,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1];L2=dx*dx+dy*dy
        if L2==0: return False
        t=((px-a[0])*dx+(py-a[1])*dy)/L2
        return 1e-3<t<1-1e-3 and abs((px-a[0])*dy-(py-a[1])*dx)/math.sqrt(L2)<1e-3
    mid=any(onseg(x,y,pp[m],pp[m+1]) for L2 in files.values() for l2 in L2 for p_ in [l2.split('#')[0].strip().split('|')] if p_[0]=='T' and p_[1]==net for pp in [[pt(s) for s in p_[4].split()]] for m in range(len(pp)-1))
    if mid: skipped.append((net,c,round(mingap(x,y,sz),3),'mid-segment'));continue
    best=None
    for (f2,j,k,kk,pts) in inc:
      dx,dy=x-pts[kk][0],y-pts[kk][1];L=math.hypot(dx,dy)
      if L<1e-6: continue
      ux,uy=dx/L,dy/L
      if abs(ux)>1e-6 and abs(uy)>1e-6: sx,sy=math.copysign(0.025,ux),math.copysign(0.025,uy)
      else: sx,sy=0.025*round(ux),0.025*round(uy)
      for n in range(1,int(MAXP/0.025)+1):
        nx,ny=round(x+sx*n,4),round(y+sy*n,4)
        if mingap(nx,ny,sz)>=GAP:
          d=n*math.hypot(sx,sy)
          if best is None or d<best[0]: best=(d,nx,ny,(sx,sy))
          break
    if not best: skipped.append((net,c,round(mingap(x,y,sz),3)));continue
    d,nx,ny,(sx,sy)=best; old=c
    allpar=all(abs((x-pts[kk][0])*sy-(y-pts[kk][1])*sx)<1e-6 for (f2,j,k,kk,pts) in inc)
    if not allpar and mingap(x,y,sz)>=MINOK: skipped.append((net,c,round(mingap(x,y,sz),3),'would jog; >=MINOK'));continue
    new=fmt(nx)+','+fmt(ny)
    lines[i]=l.replace('|'+old+'|','|'+new+'|',1)
    for (f2,j,k,kk,pts) in inc:
      L2=files[f2]; p=L2[j].split('#'); body=p[0].rstrip(); parts=body.split('|'); P2=parts[4].split()
      seg=(x-pts[kk][0],y-pts[kk][1]); par=abs(seg[0]*sy-seg[1]*sx)<1e-6
      idx=[m for m,s in enumerate(P2) if s==old] or [m for m,s in enumerate(P2) if abs(pt(s)[0]-x)<1e-4 and abs(pt(s)[1]-y)<1e-4]
      if not idx: continue
      m=idx[0]
      if par: P2[m]=new
      elif m==len(P2)-1: P2.append(new)
      elif m==0: P2.insert(0,new)
      else: continue  # via in the middle of a polyline: leave
      parts[4]=' '.join(P2); L2[j]='|'.join(parts)+((' #'+'#'.join(p[1:])) if len(p)>1 else '')
    moved.append((net,old,new,round(d,3)))
for f,lines in files.items(): open(f,'w').write('\n'.join(lines))
for m in moved: print('moved',*m)
for s in skipped: print('SKIPPED',*s)
print(len(moved),'moved',len(skipped),'skipped')
