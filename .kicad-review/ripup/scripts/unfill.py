import sys
P=sys.argv[1]; s=open(P).read(); n=0
while (i:=s.find('(filled_polygon'))>=0:
    d=0
    for e in range(i,len(s)):
        if s[e]=='(':d+=1
        elif s[e]==')':
            d-=1
            if d==0: break
    ls=s.rfind('\n',0,i); s=s[:ls]+s[e+1:]; n+=1
open(P,'w').write(s); print('fills removed',n)
