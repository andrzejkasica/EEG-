import re
def zone_span(s,name):
    i=s.find(f'(name "{name}")'); 
    if i<0: return None
    j=s.rfind('\n\t(zone',0,i)+2; d=0
    for k in range(j,len(s)):
        if s[k]=='(':d+=1
        elif s[k]==')':
            d-=1
            if d==0: return j,k+1
def setpoly(s,name,pts):
    j,k=zone_span(s,name); z=s[j:k]
    a=z.find('(polygon'); b=z.find('(pts',a); d=0
    for e in range(b,len(z)):
        if z[e]=='(':d+=1
        elif z[e]==')':
            d-=1
            if d==0: break
    newpts='(pts\n\t\t\t\t'+' '.join(f'(xy {x} {y})' for x,y in pts)+'\n\t\t\t)'
    z=z[:b]+newpts+z[e+1:]
    # drop stale fills of this zone
    while (f:=z.find('(filled_polygon'))>=0:
        d=0
        for e in range(f,len(z)):
            if z[e]=='(':d+=1
            elif z[e]==')':
                d-=1
                if d==0: break
        ls=z.rfind('\n',0,f); z=z[:ls]+z[e+1:]
    return s[:j]+z+s[k:]
def balanced(s):
    d=0
    for c in s:
        if c=='(':d+=1
        elif c==')':d-=1
        if d<0: return False
    return d==0
