"""Drawing helpers: re-draw a sheet around its existing symbols. Coordinates are in grid units of 2.54 mm."""
import copy,uuid,sys
from sexp import *
U=2.54; NS=uuid.UUID('9b1f0c1e-2222-4e7e-9d55-0123456789ab')
mm=lambda v:round(v*U,4)
def f(v): v=round(v,4); return str(int(v)) if v==int(v) else ('%.4f'%v).rstrip('0')
def hidden(p): return 'hide' in str([c for c in p[3:] if isinstance(c,list)]) 
class Sheet:
    pwr=0
    def __init__(s,path,paper,title):
        s.path=path; s.t=parse(open(path).read()); s.name=path.split('/')[-1]; s.n=0; s.out=[]; s.wires=[]; s.used=set(); s.pinpts={}
        s.libs={uq(l[1]):l for l in all_(get(s.t,'lib_symbols'),'symbol')}
        s.sym={}; s.pool={}
        for x in all_(s.t,'symbol'):
            r=uq(prop(x,'Reference')[2])
            if r.startswith('#'): s.pool.setdefault(uq(prop(x,'Value')[2]),[]).append(x)
            else: assert r not in s.sym; s.sym[r]=x
        s.proto={k:v[0] for k,v in s.pool.items()}
        get(s.t,'paper')[1]=q(paper)
        tb=get(s.t,'title_block'); rev=get(tb,'rev'); tb[1:]=[['title',q(title)],['date','"2026-12-23"'],rev]
    def uid(s,*k): s.n+=1; return q(str(uuid.uuid5(NS,f'{s.name}/{s.n}/{k}')))
    def fx(s,size=1.27,just=None,bold=False,hide=False):
        e=['effects',['font',['size',f(size),f(size)]]+([['bold','yes']] if bold else [])]
        if just: e.append(['justify']+just.split())
        if hide: e.append(['hide','yes'])
        return e
    def _place(s,x,at,mir,fields):
        a=get(x,'at'); o=[float(v) for v in a[1:3]]; a[1:]=[f(mm(at[0])),f(mm(at[1])),str(at[2])]
        x[:]=[c for c in x if not(isinstance(c,list) and c[0] in('mirror','fields_autoplaced'))]
        if mir: x.insert(x.index(a)+1,['mirror',mir])
        for p in all_(x,'property'):
            pa=get(p,'at'); k=uq(p[1])
            if k in fields:
                dx,dy,j=fields[k]; pa[1:]=[f(mm(at[0]+dx)),f(mm(at[1]+dy)),'90' if at[2] in(90,270) else '0']
                e=get(p,'effects'); e[:]=s.fx(just=j)
            else: pa[1:]=[f(mm(at[0])),f(mm(at[1])),'0']; assert hidden(p),(k,x[1])
        s.out.append(x)
    def S(s,ref,x,y,rot=0,mir=None,ref_at=None,val_at=None,style=None):
        """style: v = text right of a vertical part, h = ref above / value below a horizontal one,
        a = both above, b = both below, i = ref inside the body, value above the left wire"""
        n=s.sym[ref]; s.used.add(ref)
        st={'v':((1.0,-.42,'left'),(1.0,.42,'left')),'h':((0,-.95,None),(0,.95,None)),'a':((-1.0,-.95,None),(1.0,-.95,None)),
            'b':((-1.0,.95,None),(1.0,.95,None)),'i':((0,0,None),(-2.6,-.32,None))}.get(style,(None,None))
        fl={'Reference':ref_at or st[0]}; v=val_at or st[1]
        if hidden(prop(n,'Value')) and style is None: pass
        elif v: fl['Value']=v
        s._place(n,(x,y,rot),mir,fl)
        for num,_,px,py,_,h in libpins(s.libs[uq((get(n,'lib_name') or get(n,'lib_id'))[1])]):
            q_=pinpos((mm(x),mm(y),rot),mir,px,py); s.pinpts[ref,num]=(round(q_[0]/U,4),round(q_[1]/U,4))
    def pin(s,ref,num): return s.pinpts[ref,str(num)]
    def P(s,name,x,y,side=None):
        """power symbol; side 'r' = drawn pointing right"""
        n=copy.deepcopy(s.proto[name] if name in s.proto else s.proto['GND']); Sheet.pwr+=1; r=f'#PWR{Sheet.pwr:03d}' if name!='PWR_FLAG' else f'#FLG{Sheet.pwr:03d}'
        get(n,'uuid')[1]=s.uid('p',name)
        for p in all_(n,'pin'): get(p,'uuid')[1]=s.uid('pp',name)
        prop(n,'Reference')[2]=q(r)
        for pr in all_(get(n,'instances'),'project'):
            for pa in all_(pr,'path'): get(pa,'reference')[1]=q(r)
        down=name.startswith(('GND','-')); rot=180 if name.startswith('-') else 0
        v=(0,1.75 if name.startswith('GND') else 1.85,None) if down else (0,-1.75 if name!='PWR_FLAG' else -1.35,None)
        if side=='r': rot=90; v=(1.4,0,'right')
        s._place(n,(x,y,rot),None,{'Value':v})
        if side=='r': get(prop(n,'Value'),'at')[3]='90'
        s.wires.append(None); s.pinpts[r,'1']=(x,y)
    def W(s,*pts):
        pts=[s.pin(*p) if isinstance(p[0],str) else p for p in pts]
        for a,c in zip(pts,pts[1:]):
            assert a[0]==c[0] or a[1]==c[1],('diagonal',a,c)
            if a!=c: s.wires.append((a,c))
    def _lab(s,kind,name,x,y,rot,shape=None):
        n=[kind,q(name)]
        if shape: n.append(['shape',shape])
        n+=[['at',f(mm(x)),f(mm(y)),str(rot)],s.fx(just=('right' if rot in(180,270) else 'left')+(' bottom' if kind=='label' else '')),['uuid',s.uid(kind,name)]]
        if kind=='global_label': n.append(['property','"Intersheetrefs"','"${INTERSHEET_REFS}"',['at',f(mm(x)),f(mm(y)),'0'],s.fx(hide=True)])
        s.out.append(n); s.wires.append(None)
    def L(s,name,x,y,rot=0): s._lab('label',name,x,y,rot)
    def H(s,name,x,y,rot=0,shape='bidirectional'): s._lab('hierarchical_label',name,x,y,rot,shape)
    def G(s,name,x,y,rot=0,shape='bidirectional'): s._lab('global_label',name,x,y,rot,shape)
    def NC(s,*pins):
        for r,p in pins: x,y=s.pin(r,p); s.out.append(['no_connect',['at',f(mm(x)),f(mm(y))],['uuid',s.uid('nc',r,p)]])
    def T(s,text,x,y,size=1.27,bold=False,just='left top'):
        s.out.append(['text',q(text),['exclude_from_sim','no'],['at',f(mm(x)),f(mm(y)),'0'],s.fx(size,just,bold),['uuid',s.uid('t')]])
    def R(s,x1,y1,x2,y2,title=None):
        s.out.append(['rectangle',['start',f(mm(x1)),f(mm(y1))],['end',f(mm(x2)),f(mm(y2))],['stroke',['width','0.254'],['type','dash']],['fill',['type','none']],['uuid',s.uid('r')]])
        if title: s.T(title,x1+.8,y1+.7,2.0,True)
    def line(s,pts,w=.254,typ='dash'):
        s.out.append(['polyline',['pts']+[['xy',f(mm(x)),f(mm(y))] for x,y in pts],['stroke',['width',f(w)],['type',typ]],['fill',['type','none']],['uuid',s.uid('l')]])
    def save(s,extra=()):
        miss=set(s.sym)-s.used; assert not miss,('not placed',miss)
        W=[w for w in s.wires if w]; on=lambda p,w:min(w[0][0],w[1][0])<=p[0]<=max(w[0][0],w[1][0]) and min(w[0][1],w[1][1])<=p[1]<=max(w[0][1],w[1][1])
        ends={p for w in W for p in w}|set(s.pinpts.values()); cut=[]
        for w in W:                                   # split wires where another end, pin or label lands on them
            ps=sorted({p for p in ends if on(p,w)}); cut+=list(zip(ps,ps[1:]))
        cut=sorted(set(cut)); deg={}
        for a,c in cut: deg[a]=deg.get(a,0)+1; deg[c]=deg.get(c,0)+1
        for p in s.pinpts.values(): 
            if p in deg: s.__dict__.setdefault('pd',{}).setdefault(p,0); s.pd[p]+=1
        J=[p for p in deg if deg[p]+min(1,getattr(s,'pd',{}).get(p,0))>=3]
        body=[['junction',['at',f(mm(x)),f(mm(y))],['diameter','0'],['color','0','0','0','0'],['uuid',s.uid('j')]] for x,y in sorted(J)]
        body+=[['wire',['pts']+[['xy',f(mm(x)),f(mm(y))] for x,y in w],['stroke',['width','0'],['type','default']],['uuid',s.uid('w')]] for w in cut]
        order=['rectangle','polyline','text','junction','no_connect','wire','label','global_label','hierarchical_label','symbol','sheet']
        drop=set(order); keep=[c for c in s.t if not(isinstance(c,list) and c[0] in drop)]
        i=next(i for i,c in enumerate(keep) if isinstance(c,list) and c[0]=='lib_symbols')+1
        lib=get(s.t,'lib_symbols'); usedlib={uq((get(x,'lib_name') or get(x,'lib_id'))[1]) for x in s.out if x[0]=='symbol'}
        lib[:]=[c for c in lib if not isinstance(c,list) or uq(c[1]) in usedlib]
        items=sorted(s.out+body+list(extra),key=lambda c:order.index(c[0]))
        open(s.path,'w').write(dump(keep[:i]+items+keep[i:])+'\n')
