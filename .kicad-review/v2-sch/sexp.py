"""Minimal KiCad s-expression reader/writer that keeps atoms verbatim."""
import re
TOK=re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+')
def parse(s):
    st=[[]]
    for m in TOK.finditer(s):
        t=m[0]
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0][0]
def get(n,k): return next((c for c in n if isinstance(c,list) and c and c[0]==k),None)
def all_(n,k): return [c for c in n if isinstance(c,list) and c and c[0]==k]
def q(s): return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
def uq(s): return s[1:-1].replace('\\n','\n').replace('\\"','"').replace('\\\\','\\') if s[:1]=='"' else s
def prop(n,k):
    for p in all_(n,'property'):
        if uq(p[1])==k: return p
def dump(n,d=0):
    """KiCad-like layout: leaf lists on one line, nested lists indented with tabs."""
    if not any(isinstance(c,list) for c in n): return '\t'*d+'('+' '.join(n)+')'
    if n[0]=='pts':
        return '\t'*d+'(pts\n'+'\t'*(d+1)+' '.join('('+' '.join(c)+')' for c in n[1:])+'\n'+'\t'*d+')'
    i=1
    while i<len(n) and not isinstance(n[i],list): i+=1
    o=['\t'*d+'('+' '.join(n[:i])]
    for c in n[i:]: o.append(dump(c,d+1) if isinstance(c,list) else '\t'*(d+1)+c)
    return '\n'.join(o+['\t'*d+')'])
def libpins(lib):
    r=[]
    for u in all_(lib,'symbol'):
        for p in all_(u,'pin'):
            a=get(p,'at'); r.append((uq(get(p,'number')[1]),uq(get(p,'name')[1]),float(a[1]),float(a[2]),int(float(a[3])) if len(a)>3 else 0,'hide' in str(p)))
    return r
def pinpos(at,mir,px,py):
    x,y,r=at
    if mir=='x': py=-py
    if mir=='y': px=-px
    # mirror acts on the rotated symbol in KiCad; only rot 0 is combined with mirror here
    vx,vy={0:(px,py),90:(-py,px),180:(-px,-py),270:(py,-px)}[int(r)%360]
    return round(x+vx,4),round(y-vy,4)
