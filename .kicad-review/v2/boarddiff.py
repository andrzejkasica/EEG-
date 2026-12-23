"""Geometric diff of two boards by net name: tracks, vias, zones, footprints, graphics. boarddiff.py OLD NEW"""
import re,sys,collections
def tok(s):
    st=[[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)',s):
        if m[2]=='(': st.append([])
        elif m[2]==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(m[1] if m[1] is not None else m[3])
    return st[0][0]
def g(x,k):
    for y in x:
        if isinstance(y,list) and y and y[0]==k: return y
r=lambda l:tuple(round(float(v),3) for v in l)
def load(f):
    b=tok(open(f).read()); N={n[1]:n[2] for n in b if n[0]=='net' and len(n)>2}; C=collections.Counter()
    for x in b:
        if not isinstance(x,list): continue
        n=g(x,'net'); n=N.get(n[-1],n[-1]) if n else ''
        if x[0]=='segment': C['track',n,g(x,'layer')[1],*sorted([r(g(x,'start')[1:]),r(g(x,'end')[1:])]),g(x,'width')[1]]+=1
        elif x[0]=='via': C['via',n,r(g(x,'at')[1:]),g(x,'size')[1],g(x,'drill')[1]]+=1
        elif x[0]=='zone':
            p=g(x,'polygon'); q=[r(a[1:]) for a in p[1][1:] if a[0]=='xy'] if p else []
            C['zone',(g(x,'name') or [0,''])[1],n,str((g(x,'layer') or g(x,'layers'))[1:]),str(g(x,'priority')),str(g(x,'connect_pads')),str([y for y in (g(x,'fill') or []) if y!='yes']),str(q)]+=1
        elif x[0]=='footprint':
            ref=[p[2] for p in x if isinstance(p,list) and p[0]=='property' and p[1]=='Reference'][0]
            C['fp',ref,x[1],g(x,'layer')[1],r(g(x,'at')[1:])]+=1
            for p in x:
                if isinstance(p,list) and p[0]=='property' and p[1] in('Reference','Value'): C['fptext',ref,p[1],p[2],r(g(p,'at')[1:]),str(g(p,'hide'))]+=1
                if isinstance(p,list) and p[0]=='pad': C['pad',ref,p[1],str(g(p,'net')[-1] if g(p,'net') else ''),str(g(p,'size')),str(g(p,'zone_connect'))]+=1
        elif x[0].startswith('gr_'): C[x[0],str([y for y in x[1:] if not(isinstance(y,list) and y[0]=='uuid')])]+=1
    return C
a,b=load(sys.argv[1]),load(sys.argv[2])
for t,d in(('-',a-b),('+',b-a)):
    print(t,sum(d.values())); [print(' ',t,*k) for k in sorted(d,key=str)]
