import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, math
MIL=.0254
def seg(a,b,h):
    n=max(1,int(round((b-a)/h)));return list(np.linspace(a,b,n+1))
def grade(a,b,d0,r=1.12,dm=.05):
    p=[a];d=d0
    while p[-1]<b: p.append(p[-1]+d); d=min(d*r,dm)
    return p
def join(*l):
    o=[]
    for s in l: o+=[v for v in s if not o or v>o[-1]+1e-9]
    return np.array(o)
def zdiff(w,s,t=.035,etch=.7*MIL,h=.0025,coat=True,H=.2104,ER=4.4,ERM=3.8,C1=1.2*MIL,C2=.6*MIL,gap=None,wall=0.):
    a=s/2;b=a+w; 
    xs=[seg(0,a,h) if a<1 else (lambda g:[a-v for v in g[::-1] if a-v>1e-6] and [0]+[a-v for v in g[::-1] if a-v>1e-6])(grade(0,a,h))]
    xs+=[seg(a,b,h)]; tail=b
    if etch: 
        xs.append(seg(b,b+C1,h)); tail=b+C1
    if gap is not None: xs+=[seg(tail,b+gap,h)]; tail=b+gap
    xs.append(grade(tail,b+2.2,h)); x=join(*xs)
    y=join(seg(0,H,h),seg(H,H+C1,h/2 if h>.003 else h),seg(H+C1,H+t,h),seg(H+t,H+t+C2,h),grade(H+t+C2,H+2.,h))
    nx,ny=len(x),len(y);cx=(x[1:]+x[:-1])/2;cy=(y[1:]+y[:-1])/2;X,Y=np.meshgrid(cx,cy,indexing='ij')
    e0=np.ones_like(X);er=e0.copy();er[Y<H]=ER
    if coat:
        er[(Y>H)&(Y<H+C1)]=ERM; er[(abs(X-(a+b)/2)<w/2+C1)&(Y>H)&(Y<H+t+C2)]=ERM
    xg,yg=np.meshgrid(x,y,indexing='ij');f=np.clip((yg-H)/t,0,1)
    cond=(abs(xg-(a+b)/2)<=w/2-f*etch/2+1e-7)&(yg>=H-1e-7)&(yg<=H+t+1e-7)
    fixed=np.zeros((nx,ny),bool);V=np.zeros((nx,ny));fixed[0]=fixed[-1]=True;fixed[:,0]=fixed[:,-1]=True;fixed|=cond;V[cond]=1
    if gap is not None:
        g=(xg>=b+gap-1e-7)&(yg>=H-1e-7)&(yg<=H+t+1e-7);fixed|=g;V[g]=0
    dx=np.diff(x);dy=np.diff(y);I=np.arange(nx*ny).reshape(nx,ny)
    def C(er):
        wx=np.zeros((nx-1,ny));wx[:,:-1]+=er*dy[None]/2;wx[:,1:]+=er*dy[None]/2;wx/=dx[:,None]
        wy=np.zeros((nx,ny-1));wy[:-1]+=er*dx[:,None]/2;wy[1:]+=er*dx[:,None]/2;wy/=dy[None]
        i=np.r_[I[:-1].ravel(),I[:,:-1].ravel()];j=np.r_[I[1:].ravel(),I[:,1:].ravel()];k=np.r_[wx.ravel(),wy.ravel()]
        A=sp.coo_matrix((np.r_[k,k,-k,-k],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(nx*ny,)*2).tocsr()
        fr=~fixed.ravel();v=V.ravel().copy();v[fr]=sl.spsolve(A[fr][:,fr].tocsc(),-(A[fr][:,~fr]@v[~fr]));return 8.8541878e-12*(v@(A@v))
    return 2/(2.99792458e8*math.sqrt(C(er)*C(e0)))
# validation: single line, t~thin, uncoated vs Hammerstad-Jensen (thickness 35um)
def hj(w,h,t,er):
    u=w/h;T=t/h
    cothsq=1/np.tanh(np.sqrt(6.517*u))**2
    du1=T/np.pi*np.log(1+4*math.e/(T*cothsq)); ur=u+du1*(1+1/np.cosh(np.sqrt(er-1)))/2; u1=u+du1
    z=lambda u:59.96*np.log((6+(2*np.pi-6)*np.exp(-(30.666/u)**.7528))/u+np.sqrt(1+4/u**2))
    ae=1+np.log((ur**4+(ur/52)**2)/(ur**4+.432))/49+np.log(1+(ur/18.1)**3)/18.7;be=.564*((er-.9)/(er+3))**.053
    ee=(er+1)/2+(er-1)/2*(1+10/ur)**(-ae*be); return z(ur)/np.sqrt(ee)
for w in(.2,.4):
    print('VALID single w',w,'FD',[round(zdiff(w,3.,etch=0,coat=False,h=h)/2,2) for h in(.01,.005)],'HJ',round(hj(w,.2104,.035,4.4),2))
print('conv .26/.2',[round(zdiff(.26,.2,h=h),2) for h in(.01,.005,.0025)])
h=.005
for s in(.15,.2):
    print('gap',s,[(w,round(zdiff(w,s,h=h),1)) for w in(.2,.22,.24,.26,.28,.3)])
print('gap .2 t=1.6mil',[(w,round(zdiff(w,.2,t=1.6*MIL,h=h),1)) for w in(.24,.26,.28)])
print('gap .15 t=1.6mil',[(w,round(zdiff(w,.15,t=1.6*MIL,h=h),1)) for w in(.2,.22,.24,.26)])
