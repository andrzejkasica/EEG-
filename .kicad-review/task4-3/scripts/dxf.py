import re
def ents(f):
    L=open(f).read().split('\n');L=[l.strip() for l in L];out=[]
    i=0
    while i<len(L)-1:
        if L[i]=='0' and L[i+1] in('LINE','CIRCLE','ARC'):
            typ=L[i+1];d={};j=i+2
            while j<len(L)-1 and L[j]!='0':
                d[L[j]]=L[j+1];j+=2
            g=lambda k:float(d.get(k,0))
            if typ=='LINE':out.append(('L',g('10'),-g('20'),g('11'),-g('21')))
            elif typ=='CIRCLE':out.append(('C',g('10'),-g('20'),g('40')))
            else:out.append(('A',g('10'),-g('20'),g('40'),g('50'),g('51')))
            i=j
        else:i+=1
    return out
