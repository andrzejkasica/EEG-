"""List silkscreen text that is cut by mask openings/holes, hidden under bodies, or touching other silk."""
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; IU=pcbnew.FromMM
F,B=pcbnew.F_SilkS,pcbnew.B_SilkS
def poly(it,layer,cl=0):
    p=pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(p,layer,cl,IU(.005),pcbnew.ERROR_OUTSIDE); return p
def area(a,c):
    p=pcbnew.SHAPE_POLY_SET(a); p.BooleanIntersection(c); return p.Area()/1e12
T=[];G=[]
for f in b.GetFootprints():
    for t in list(f.GetFields())+[g for g in f.GraphicalItems()]:
        if t.GetLayer() not in(F,B): continue
        if isinstance(t,pcbnew.PCB_TEXT):
            if t.IsVisible(): T.append((f.GetReference(),t.GetShownText(True),t,t.GetLayer()))
        else: G.append((f.GetReference(),t,t.GetLayer()))
for d in b.GetDrawings():
    if d.GetLayer() in(F,B):
        (T.append(('board',d.GetShownText(True),d,d.GetLayer())) if isinstance(d,pcbnew.PCB_TEXT) else G.append(('board',d,d.GetLayer())))
obs={F:[],B:[]}
for f in b.GetFootprints():
    for p in f.Pads():
        for s,m,c in((F,pcbnew.F_Mask,pcbnew.F_Cu),(B,pcbnew.B_Mask,pcbnew.B_Cu)):
            if p.IsOnLayer(m): obs[s].append(('pad %s.%s'%(f.GetReference(),p.GetNumber()),poly(p,c,max(0,p.GetSolderMaskExpansion(c)))))
    side=F if f.GetLayer()==pcbnew.F_Cu else B
    fab=pcbnew.F_Fab if side==F else pcbnew.B_Fab
    bb=None
    for g in f.GraphicalItems():
        if g.GetLayer()==fab and not isinstance(g,pcbnew.PCB_TEXT):
            x=g.GetBoundingBox(); bb=x if bb is None else bb
            bb.Merge(x)
    if bb:
        q=pcbnew.SHAPE_POLY_SET();q.NewOutline()
        for x,y in((bb.GetLeft(),bb.GetTop()),(bb.GetRight(),bb.GetTop()),(bb.GetRight(),bb.GetBottom()),(bb.GetLeft(),bb.GetBottom())): q.Append(x,y)
        obs[side].append(('BODY '+f.GetReference(),q))
for v in b.GetTracks():
    if v.GetClass()=='PCB_VIA':
        q=pcbnew.SHAPE_POLY_SET(); pcbnew.PCB_SHAPE
        s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(v.GetPosition()); s.SetEnd(v.GetPosition()+pcbnew.VECTOR2I(v.GetDrillValue()//2,0)); s.SetFilled(True); s.SetWidth(0)
        q=poly(s,F); p=v.GetPosition()
        for l in(F,B): obs[l].append(('via(%.2f,%.2f)'%(mm(p.x),mm(p.y)),q))
if __name__=='__main__':
    P=[poly(t,l) for _,_,t,l in T]; GP=[poly(g,l) for _,g,l in G]
    print(len(T),'texts',len(G),'graphics')
    for i,(r,s,t,l) in enumerate(T):
        h=[]
        for n,o in obs[l]:
            a=area(P[i],o)
            if a>.0005: h.append('%s %.3f'%(n,a))
        for j in range(len(T)):
            if j!=i and T[j][3]==l:
                a=area(P[i],P[j])
                if a>.0005: h.append('text "%s"'%T[j][1])
        for j,(gr,g,gl) in enumerate(G):
            if gl==l and area(P[i],GP[j])>.0005: h.append('line of '+gr)
        if h: p=t.GetPosition();print('TEXT %s "%s" %s (%.2f,%.2f) h%.2f:'%(r,s,'F' if l==F else 'B',mm(p.x),mm(p.y),mm(t.GetTextHeight())),sorted(set(h)))
    from collections import defaultdict
    d=defaultdict(set)
    for j,(gr,g,l) in enumerate(G):
        for n,o in obs[l]:
            if n=='BODY '+gr: continue
            a=area(GP[j],o)
            if a>.002: d[gr].add('%s %.3f'%(n,a))
    for k,v in d.items(): print('LINE',k,sorted(v))
    have={r for r,s,t,l in T if s==r}
    print('refs not shown on silk:',sorted(f.GetReference() for f in b.GetFootprints() if f.GetReference() not in have))
    print('sizes',sorted({(round(mm(t.GetTextHeight()),2),round(mm(t.GetTextThickness()),2)) for _,_,t,_ in T}))
