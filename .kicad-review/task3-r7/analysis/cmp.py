import re,sys
def tok(s):
    return re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()"]+',s)
def parse(t):
    st=[[]]
    for x in t:
        if x=='(':st.append([])
        elif x==')':
            l=st.pop();st[-1].append(l)
        else: st[-1].append(x[1:-1].replace('\\"','"') if x.startswith('"') else x)
    return st[0][0]
def find(n,k): return [c for c in n[1:] if isinstance(c,list) and c and c[0]==k]
def load(p):
    r=parse(tok(open(p).read()))
    comps={}
    for c in find(find(r,'components')[0],'comp'):
        ref=find(c,'ref')[0][1]; d={}
        for c2 in c[1:]:
            if not isinstance(c2,list): continue
            k=c2[0]
            if k in('ref','tstamps','sheetpath'):continue
            if k=='property': d['prop:'+find(c2,'name')[0][1]]=find(c2,'value')[0][1] if find(c2,'value') else ''
            elif k=='fields':
                for f in find(c2,'field'): d['field:'+find(f,'name')[0][1]]=f[2] if len(f)>2 and not isinstance(f[2],list) else ''
            else: d[k]=repr(c2[1:])
        comps[ref]=d
    nets={}
    for n in find(find(r,'nets')[0],'net'):
        nm=find(n,'name')[0][1]
        nets[nm]=sorted((find(x,'ref')[0][1],find(x,'pin')[0][1]) for x in find(n,'node'))
    return comps,nets
bc,bn=load(sys.argv[1]); cc,cn=load(sys.argv[2])
print('comps',len(bc),len(cc),'nets',len(bn),len(cn))
print('net names only base',set(bn)-set(cn),'only cur',set(cn)-set(bn))
print('net node diffs',[n for n in bn if n in cn and bn[n]!=cn[n]])
print('comp only base',set(bc)-set(cc),'only cur',set(cc)-set(bc))
for r in sorted(bc):
    if r not in cc:continue
    a,b=bc[r],cc[r]
    for k in sorted(set(a)|set(b)):
        if a.get(k)!=b.get(k): print(r,k,repr(a.get(k)),'->',repr(b.get(k)))
for ref in ['Y1','C48','C49']:
    print(ref,[(n,p) for n,v in cn.items() for (rr,p) in v if rr==ref])
for n in cn:
    if 'OSC' in n: print(n,cn[n])
print('Y1 fp',cc['Y1'].get('footprint'),'LCSC' , {k:v for k,v in cc['Y1'].items() if 'LCSC' in k})
