import re,sys,uuid
P=sys.argv[1]; s=open(P).read()
def block_end(t,i):
    d=0
    for k in range(i,len(t)):
        if t[k]=='(':d+=1
        elif t[k]==')':
            d-=1
            if d==0:return k+1
tmpl=None
for lab in ['CH1','CH2','CH3','CH4','CH5','CH6','CH7','CH8','REF','BIAS']:
    i=s.find(f'\n\t(gr_text "{lab}"')
    if i<0: continue
    e=block_end(s,i+1); blk=s[i:e]
    if tmpl is None: tmpl=blk
    s=s[:i]+s[e:]
new=''
for txt,y in [('J4 1,3..15 CH1..CH8',116.0),('17 REF  19 BIAS  EVEN GND',117.6)]:
    b=tmpl.replace('(gr_text "CH1"',f'(gr_text "{txt}"')
    b=re.sub(r'\(at [^)]*\)',f'(at 179.2 {y} 0)',b,count=1)
    b=re.sub(r'\(uuid "[^"]*"\)',f'(uuid "{uuid.uuid4()}")',b)
    if '(justify' in b: b=re.sub(r'\(justify[^)]*\)','(justify right)',b)
    else: b=re.sub(r'(\(thickness [^)]*\)\s*\))',r'\1 (justify right)',b,count=1)
    new+=b
k=s.rfind('\n\t(gr_text'); k=block_end(s,k+1)
s=s[:k]+new+s[k:]
open(P,'w').write(s); print('legend ok')
