"""Stroke-accurate silk check: text strokes vs via holes, mask openings, other silk; label-to-part distance."""
import pcbnew,sys,math
sys.argv=sys.argv
from silk import *
def eff(t): return t.GetEffectiveShape()
def hit(s,o,cl): return s.Collide(o,IU(cl))
def gap(s,o):
    lo=None
    for c in(0,.03,.06,.1,.15,.2):
        if hit(s,o,c+.0001): return c
    return 9
fb={}
for side in(F,B):
    for n,o in obs[side]:
        if n.startswith('BODY '): fb[n[5:]]=(side,o)
pads={(f.GetReference(),p.GetNumber()):p for f in b.GetFootprints() for p in f.Pads()}
print('== text strokes vs holes / pads / other silk')
for r,s,t,l in T:
    e=eff(t);h=[]
    for v in b.GetTracks():
        if v.GetClass()=='PCB_VIA':
            if hit(e,pcbnew.SHAPE_CIRCLE(v.GetPosition(),v.GetDrillValue()//2),0): p=v.GetPosition();h.append('HOLE via(%.2f,%.2f)'%(mm(p.x),mm(p.y)))
    for n,o in obs[l]:
        if n.startswith('pad') and hit(e,o,.1): h.append(n+' gap<.1')
        if n.startswith('BODY') and hit(e,o,0): h.append('UNDER '+n)
    for r2,s2,t2,l2 in T:
        if t2 is not t and l2==l and hit(e,eff(t2),.1): h.append('text '+s2)
    for gr,g,gl in G:
        if gl==l and hit(e,eff(g),.08): h.append('line '+gr)
    if h: p=t.GetPosition();print('%s "%s" (%.2f,%.2f)'%(r,s,mm(p.x),mm(p.y)),sorted(set(h)))
print('== labels closer to another part than their own')
def dist(bb,o):
    x=o.BBox();dx=max(x.GetLeft()-bb.GetRight(),bb.GetLeft()-x.GetRight(),0);dy=max(x.GetTop()-bb.GetBottom(),bb.GetTop()-x.GetBottom(),0);return mm(int(math.hypot(dx,dy)))
for r,s,t,l in T:
    if r!=s or r not in fb: continue
    bb=t.GetBoundingBox();o=dist(bb,fb[r][1]);n=sorted((dist(bb,q),k) for k,(sd,q) in fb.items() if sd==l and k!=r)[0]
    if o>n[0]+.05 or o>1.2: print(r,'own %.2f'%o,'nearest other %s %.2f'%(n[1],n[0]))
print('== silk lines cut by pads')
for gr,g,l in G:
    for n,o in obs[l]:
        if n.startswith('pad') and hit(eff(g),o,0): print(gr,n)
sys.exit()
for f in b.GetFootprints():
    if f.GetReference() in('C26','R2','C55','C62','C63','C64','C72','R25','R33','C46','C74','C36','C31','C32','C44','C43','C34','SW1','U1','U3'):
        p=f.GetPosition();rt=f.Reference();q=rt.GetPosition();print(f.GetReference(),f.GetLayerName(),mm(p.x),mm(p.y),f.GetOrientationDegrees(),'ref',rt.GetLayerName(),rt.IsVisible(),mm(q.x),mm(q.y),'dnp',f.IsDNP())
