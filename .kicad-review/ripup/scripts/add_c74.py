import re,sys,uuid
P,SCH=sys.argv[1],sys.argv[2]
s=open(P).read(); sch=open(SCH).read()
i=sch.find('(property "Reference" "C74"'); j=sch.rfind('(symbol',0,i)
symu=re.search(r'\(uuid "([^"]+)"\)',sch[j:i]).group(1)
def block_end(t,i):
    d=0
    for k in range(i,len(t)):
        if t[k]=='(':d+=1
        elif t[k]==')':
            d-=1
            if d==0:return k+1
assert '"Reference" "C74"' not in s
i=s.find('(property "Reference" "C35"'); j=s.rfind('\n\t(footprint',0,i)+1; k=block_end(s,j); b=s[j:k]
b=b.replace('"Reference" "C35"','"Reference" "C74"').replace('(property "Value" "1u"','(property "Value" "100n"')
b=re.sub(r'(\(path "/[^/]+/)[^"]+"',lambda m:m.group(1)+symu+'"',b)
for a,c in [('C15849','C14663'),('CL10A105KB8NNNC','CC0603KRX7R9BB104'),('Samsung Electro-Mechanics','YAGEO'),('02336ea48ea44ca18c72517dd3cb7b47','23ccee80ee542e7cf156a772bb589942')]: b=b.replace(a,c)
b=re.sub(r'\(uuid "[^"]+"\)',lambda m:f'(uuid "{uuid.uuid4()}")',b)
s=s[:j]+b+'\n'+s[j:]
open(P,'w').write(s); print('C74 added, path uuid',symu)
