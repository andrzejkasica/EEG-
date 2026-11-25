import re,math,sys,collections
def sexp(s):
    tok=re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+',s);st=[[]]
    for k in tok:
        if k=='(':st.append([])
        elif k==')':
            x=st.pop();st[-1].append(x)
        else: st[-1].append(k[1:-1] if k[0]=='"' else k)
    return st[0][0]
def g(n,k): return next((c for c in n if isinstance(c,list) and c[0]==k),None)
def ga(n,k): return [c for c in n if isinstance(c,list) and c[0]==k]
def load(f):
    t=sexp(open(f).read());out={}
    for fp in ga(t,'footprint'):
        pr={p[1]:p[2] for p in ga(fp,'property')}
        at=[float(v) for v in g(fp,'at')[1:]]+[0]
        pads=[]
        for p in ga(fp,'pad'):
            a=[float(v) for v in g(p,'at')[1:]]+[0];n=g(p,'net')
            pads.append(dict(n=p[1],k=p[2],x=a[0],y=a[1],r=a[2]-(at[2]),w=float(g(p,'size')[1]),h=float(g(p,'size')[2]),net=n[2] if n else None))
        xs=[];ys=[]
        for k in('fp_line','fp_rect','fp_poly','fp_circle','fp_arc'):
            for l in ga(fp,k):
                if g(l,'layer')[1]!='F.CrtYd':continue
                if k=='fp_poly': pts=[(float(q[1]),float(q[2])) for q in ga(g(l,'pts'),'xy')]
                elif k=='fp_circle':
                    c=[float(v) for v in g(l,'center')[1:]];e=[float(v) for v in g(l,'end')[1:]];r=math.dist(c,e);pts=[(c[0]-r,c[1]-r),(c[0]+r,c[1]+r)]
                else: pts=[(float(q[1]),float(q[2])) for q in(g(l,'start'),g(l,'end'),g(l,'mid')) if q]
                xs+=[q[0] for q in pts];ys+=[q[1] for q in pts]
        pth=g(fp,'path');sh=(g(fp,'sheetname') or [0,''])[1]
        out[pr['Reference']]=dict(fp=fp[1],val=pr.get('Value'),at=at,pads=pads,crt=(min(xs),min(ys),max(xs),max(ys)) if xs else None,sheet=sh,attr=g(fp,'attr'))
    return out
if __name__=='__main__':
    F=load(sys.argv[1])
    key=lambda r:(F[r]['sheet'],re.sub(r'\d','',r),int(re.sub(r'\D','',r) or 0))
    for r in sorted(F,key=key):
        f=F[r];c=f['crt'];d='DNP' if f['attr'] and 'dnp' in f['attr'] else ''
        ps=f['pads']
        s=' '.join(f"{p['n']}:{p['net'] or '-'}" for p in ps) if len(ps)<=16 else f'{len(ps)} pads'
        print(r,f['fp'].split(':')[1][:34],f['val'],d,'crt',tuple(round(v,2) for v in c) if c else None,'|',f['sheet'],'|',s)
