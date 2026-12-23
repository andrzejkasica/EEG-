"""Re-place bad silkscreen labels. Usage: /usr/bin/python3 silk_place.py IN.kicad_pcb OUT.kicad_pcb
Hard rules: off mask openings, bodies, silk lines, other text and via holes. Soft: next to its own part,
closer to it than to any other part. Labels that are already good get a bonus for staying."""
import pcbnew,sys,math,random
from multiprocessing import get_context
b=pcbnew.LoadBoard(sys.argv[1]); IU=pcbnew.FromMM; F,B=pcbnew.F_SilkS,pcbnew.B_SilkS
KEEP={'R25','R33','C14'}          # tied to leader lines
SHOW={'C26','R2'}                 # were hidden, single parts
def bx(x): return (x.GetLeft()/1e6,x.GetTop()/1e6,x.GetRight()/1e6,x.GetBottom()/1e6)
def grow(r,g): return (r[0]-g,r[1]-g,r[2]+g,r[3]+g)
def hit(a,c): return a[0]<c[2] and c[0]<a[2] and a[1]<c[3] and c[1]<a[3]
def dist(a,c): return math.hypot(max(c[0]-a[2],a[0]-c[2],0),max(c[1]-a[3],a[1]-c[3],0))
def join(rs): return (min(r[0] for r in rs),min(r[1] for r in rs),max(r[2] for r in rs),max(r[3] for r in rs))
def side(f): return F if f.GetLayer()==pcbnew.F_Cu else B
# ---- board edits that are not optimisation: C63 has left the C55.. column
for d in b.GetDrawings():
    if isinstance(d,pcbnew.PCB_TEXT):
        if d.GetText()=='..C63': d.SetText('..C62')
        if d.GetText()=='C55..': d.SetPosition(pcbnew.VECTOR2I_MM(166.35,118.75))
for f in b.GetFootprints():
    if f.GetReference() in SHOW: f.Reference().SetVisible(True)
# ---- crowded spots placed by hand: ref -> (label box centre, angle, height); LEAD = leader polylines to the part
HAND={'C42':((158.38,113.18),0,.8),'C47':((156.52,116.28),90,.8),'C43':((155.80,118.05),0,.8),'C41':((159.35,115.10),90,.8),
 'C74':((161.60,115.75),0,.8),'C36':((161.18,118.02),90,.8),'C35':((156.08,144.45),90,.8),'C45':((157.17,144.45),90,.8),
 'C46':((158.66,141.80),90,.8),'C37':((159.80,141.70),90,.8),'R13':((153.95,141.20),0,.8),
 'C24':((144.55,150.70),0,.8),'U6':((144.95,152.02),0,.8),'C26':((148.10,158.60),0,1.)}
LEAD=[[(158.38,119.95),(158.38,113.80)],[(159.60,119.80),(160.34,119.80),(160.34,115.75)],[(156.35,140.05),(156.35,143.20)],
 [(157.85,140.12),(158.66,140.12),(158.66,140.50)],[(147.75,154.45),(147.55,154.65),(147.55,157.85)]]
for f in b.GetFootprints():
    h=HAND.get(f.GetReference())
    if h:
        t=f.Reference(); t.SetVisible(True); t.SetTextSize(pcbnew.VECTOR2I_MM(h[2],h[2])); t.SetTextThickness(IU(.15)); t.SetTextAngleDegrees(h[1])
        t.SetPosition(pcbnew.VECTOR2I_MM(*h[0])); q=t.GetEffectiveShape().BBox().GetCenter(); p=t.GetPosition()
        t.SetPosition(pcbnew.VECTOR2I(2*p.x-q.x,2*p.y-q.y))
for L in LEAD:
    for p,q in zip(L,L[1:]):
        g=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_SEGMENT); g.SetStart(pcbnew.VECTOR2I_MM(*p)); g.SetEnd(pcbnew.VECTOR2I_MM(*q)); g.SetWidth(IU(.12)); g.SetLayer(F); b.Add(g)
KEEP|=set(HAND)
obs={F:[],B:[]}; ext={F:{},B:{}}; fixed={F:[],B:[]}; lab=[]
def addline(g):
    obs[g.GetLayer()].append(grow(bx(g.GetBoundingBox()),.1))
for f in b.GetFootprints():
    s=side(f); r=f.GetReference(); fab=pcbnew.F_Fab if s==F else pcbnew.B_Fab
    body=[bx(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer()==fab and not isinstance(g,pcbnew.PCB_TEXT)]
    pads=[]
    for p in f.Pads():
        q=bx(p.GetBoundingBox()); pads.append(q)
        for l,m in((F,pcbnew.F_Mask),(B,pcbnew.B_Mask)):
            if p.IsOnLayer(m): obs[l].append(grow(q,.15))
    if body: obs[s].append(join(body))
    if (body or pads) and not r.startswith(('H','FID')): ext[s][r]=join(body+pads)
    for g in f.GraphicalItems():
        if g.GetLayer() in(F,B) and not isinstance(g,pcbnew.PCB_TEXT): addline(g)
    for t in f.GetFields():
        if t.GetLayer() in(F,B) and t.IsVisible():
            (fixed[t.GetLayer()].append(bx(t.GetEffectiveShape().BBox())) if r in KEEP else lab.append((r,t,t.GetLayer())))
for d in b.GetDrawings():
    if d.GetLayer() in(F,B):
        if isinstance(d,pcbnew.PCB_TEXT): fixed[d.GetLayer()].append(bx(d.GetEffectiveShape().BBox()))
        else: addline(d)
holes=[(v.GetPosition(),v.GetDrillValue()/2e6) for v in b.GetTracks() if v.GetClass()=='PCB_VIA']
E=(100.3,100.3,179.7,159.7); SLOT=(120.2,137.2,121.8,146.8)
def setpose(t,x,y,a,h):
    t.SetTextSize(pcbnew.VECTOR2I_MM(h,h)); t.SetTextThickness(IU(.15)); t.SetTextAngleDegrees(a); t.SetPosition(pcbnew.VECTOR2I_MM(x,y))
def cost(r,t,l,x,y,a,h,box):
    if box[0]<E[0] or box[1]<E[1] or box[2]>E[2] or box[3]>E[3] or hit(box,SLOT): return None
    for o in obs[l]:
        if hit(box,o): return None
    for o in fixed[l]:
        if hit(box,grow(o,.2)): return None
    own=ext[l][r]; d=dist(box,own); c=4*d
    for k,o in ext[l].items():
        if k!=r:
            e=dist(box,o)
            if e<d+.35: c+=7*(d+.35-e)
    cx,cy=(box[0]+box[2])/2,(box[1]+box[3])/2; ox,oy=(own[0]+own[2])/2,(own[1]+own[3])/2
    dx=max(own[0]-box[2],box[0]-own[2]); dy=max(own[1]-box[3],box[1]-own[3])
    c+=.6*(abs(cy-oy) if dx>dy else abs(cx-ox))+(.35 if a else 0)+(.7 if h<.9 else 0)
    if dx>0 and dy>0: c+=1.5
    for p,rr in holes:
        px,py=p.x/1e6,p.y/1e6
        if hit(box,(px-rr-.06,py-rr-.06,px+rr+.06,py+rr+.06)):
            setpose(t,x,y,a,h)
            if t.GetEffectiveShape().Collide(pcbnew.SHAPE_CIRCLE(p,int((rr+.05)*1e6)),0): return None
            c+=.5
    return c
cand=[]
for r,t,l in lab:
    p=t.GetPosition(); x0,y0,a0,h0=p.x/1e6,p.y/1e6,t.GetTextAngleDegrees()%180,t.GetTextHeight()/1e6
    C=[]; own=ext[l][r]
    setpose(t,x0,y0,a0,h0); k=bx(t.GetEffectiveShape().BBox()); c=cost(r,t,l,x0,y0,a0,h0,k)
    if c is not None: C.append((c-1.5,(x0,y0,a0,h0),k))
    for a in(0,90):
        for h in(1.,.8):
            setpose(t,0,0,a,h); z=bx(t.GetEffectiveShape().BBox()); w,H=z[2]-z[0],z[3]-z[1]; mx,my=(z[0]+z[2])/2,(z[1]+z[3])/2
            for g in(.15,.25,.4,.6,.8,1.,1.3,1.6,2.,2.5,3.,4.):
                P=[]
                n=int((own[2]-own[0]+w)/.4)+1
                for i in range(-n,n+1):
                    u=(own[0]+own[2])/2+i*.2
                    P+=[(u,own[1]-g-H/2),(u,own[3]+g+H/2)]
                n=int((own[3]-own[1]+H)/.4)+1
                for i in range(-n,n+1):
                    u=(own[1]+own[3])/2+i*.2
                    P+=[(own[0]-g-w/2,u),(own[2]+g+w/2,u)]
                for cx,cy in P:
                    x,y=round(cx-mx,3),round(cy-my,3); k=(x+z[0],y+z[1],x+z[2],y+z[3]); c=cost(r,t,l,x,y,a,h,k)
                    if c is not None: C.append((c,(x,y,a,h),k))
    C.sort(key=lambda q:q[0]); cand.append(C[:260]); assert C,r
N=len(lab); nb=[[j for j in range(N) if j!=i and lab[j][2]==lab[i][2] and dist(ext[lab[i][2]][lab[i][0]],ext[lab[j][2]][lab[j][0]])<10] for i in range(N)]
def total(i,q,S): return q[0]+sum(60 for j in nb[i] if hit(grow(q[2],.2),S[j][2]))
def run(seed):
    R=random.Random(seed); S=[c[0] for c in cand]; Tm=6.
    for it in range(90000):
        i=R.randrange(N); q=cand[i][min(int(R.expovariate(1/25)),len(cand[i])-1)]
        d=total(i,q,S)-total(i,S[i],S)
        if d<=0 or R.random()<math.exp(-d/Tm): S[i]=q
        Tm=max(.03,Tm*.99994)
    for _ in range(6):
        for i in range(N): S[i]=min(cand[i],key=lambda q:total(i,q,S))
    return sum(q[0] for q in S)+sum(30 for i in range(N) for j in nb[i] if hit(grow(S[i][2],.2),S[j][2])),S
with get_context('fork').Pool(4) as pool: best=min(pool.map(run,range(4)),key=lambda v:v[0])
print('score',round(best[0],1))
for i,(r,t,l) in enumerate(lab):
    q=best[1][i]; setpose(t,*q[1]); d=dist(q[2],ext[l][r]); o=min((dist(q[2],e),k) for k,e in ext[l].items() if k!=r)
    bad=[lab[j][0] for j in nb[i] if hit(grow(q[2],.2),best[1][j][2])]
    if q[0]>3.5 or bad: print('CHECK',r,'cost %.1f own %.2f other %s %.2f'%(q[0],d,o[1],o[0]),q[1],bad)
b.Save(sys.argv[2])
