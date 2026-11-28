import sys,re
P=sys.argv[1]; s=open(P).read(); n={'segment':0,'via':0,'arc':0}
def be(t,i):
    d=0
    for k in range(i,len(t)):
        if t[k]=='(':d+=1
        elif t[k]==')':
            d-=1
            if d==0:return k+1
out=[];pos=0
for m in re.finditer(r'\n\t\((segment|via|arc)[\s\n]',s):
    if m.start()<pos: continue
    e=be(s,m.start()+2); out.append(s[pos:m.start()]); pos=e; n[m.group(1)]+=1
out.append(s[pos:]); open(P,'w').write(''.join(out)); print('stripped',n)
