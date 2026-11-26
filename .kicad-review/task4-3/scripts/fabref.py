# Add a ${REFERENCE} text on F.Fab at the centre of each footprint's F.Fab body (fallback: courtyard), sized to fit.
# usage: fabref.py in.kicad_pcb out.kicad_pcb
import sys,re,math,uuid
src,out=sys.argv[1:3];t=open(src).read()
def blocks(s,key):
    i=0
    while True:
        i=s.find(key,i)
        if i<0:return
        d=0;j=i
        while True:
            if s[j]=='(':d+=1
            elif s[j]==')':
                d-=1
                if d==0:break
            j+=1
        yield i,j+1;i=j+1
res=[];last=0;n=0;skip=0
for a,b in blocks(t,'\n\t(footprint "'):
    fp=t[a:b];ref=re.search(r'\(property "Reference" "([^"]+)"',fp).group(1)
    if '"${REFERENCE}"' in fp or re.match(r'(FID|H)\d',ref):skip+=1;continue
    ang=float((re.search(r'\n\t\t\(at [\d.-]+ [\d.-]+(?: ([\d.-]+))?\)',fp).group(1)) or 0)
    def bbox(layer):
        xs=[];ys=[]
        for kind in ('(fp_line','(fp_rect','(fp_poly','(fp_circle','(fp_arc'):
            for a2,b2 in blocks(fp,kind):
                body=fp[a2:b2]
                if '(layer "'+layer+'")' not in body:continue
                for x,y in re.findall(r'\((?:start|end|mid|xy|center) ([\d.-]+) ([\d.-]+)\)',body):xs.append(float(x));ys.append(float(y))
        return (min(xs),min(ys),max(xs),max(ys)) if xs else None
    bb=bbox('F.Fab') or bbox('F.CrtYd')
    if not bb:skip+=1;continue
    w,h=bb[2]-bb[0],bb[3]-bb[1];cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2
    L,S=(w,h) if w>=h else (h,w)
    size=round(max(0.25,min(1.0,S*0.6,L*0.9/(len(ref)*0.85))),2);th=round(max(0.04,size*0.15),3)
    ta=ang if w>=h else ang+90
    ta=((ta+90)%180)-90 if ((ta+90)%180)-90!=-90 else 90   # keep readable
    txt=(f'\t\t(fp_text user "${{REFERENCE}}"\n\t\t\t(at {cx:.4f} {cy:.4f} {ta:g})\n\t\t\t(layer "F.Fab")\n\t\t\t(uuid "{uuid.uuid4()}")\n'
         f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size {size} {size})\n\t\t\t\t\t(thickness {th})\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')
    k=fp.find('\n\t\t(pad ');k=k+1 if k>=0 else len(fp)-1
    res.append(t[last:a]+fp[:k]+txt+fp[k:]);last=b;n+=1
res.append(t[last:]);open(out,'w').write(''.join(res));print('added',n,'skipped',skip)
