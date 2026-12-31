"""From one gait into another: walk to run, and a run slowing down to a walk.

Each paw's own step cycle speeds up or slows down smoothly from one rhythm to the other. Where every
paw will stand is worked out first; then a standing paw keeps its spot and a swinging paw goes from the
last spot to the next one along the swing its gait would give it. So nothing slides while he changes speed.
"""
from pose import *; import gait as G
from gaits import RUN,TROT
from stride import WALK
GAITS=dict(walk=WALK,run=RUN,trot=TROT)
def smooth(u): u=np.clip(u,0,1); return u*u*(3-2*u)


def change(a,pa,b,pb,T,fps=60,turns=None):
    """States and root travel for T seconds from gait a at phase pa to gait b at phase pb."""
    A,B=GAITS[a],GAITS[b]; dt=1/480.; ext=1.3; t=np.arange(-ext,T+ext+dt/2,dt); mix=smooth(t/T); keep={}
    def at(g,q):
        q=round(q%1,4); k=(g is A,q)
        if k not in keep: keep[k]=g(q)
        return keep[k]
    turns=turns or {}; mean=T*(1/A.cycle+1/B.cycle)/2; U={}
    for p in PAWS:
        u0=(pa-A.phase[p])%1; u1=(pb-B.phase[p])%1; n=round(u0+mean-u1)+turns.get(p,0); x=np.clip(t/T,0,1); d0,d1=T/A.cycle,T/B.cycle; h=(2*x**3-3*x*x+1)*u0+(x**3-2*x*x+x)*d0+(3*x*x-2*x**3)*(u1+n)+(x**3-x*x)*d1
        U[p]=h+np.minimum(t,0)/A.cycle+np.maximum(t-T,0)/B.cycle; assert (np.diff(U[p])>0).all(),(p,'steps backwards')
    # he covers what his legs can reach: the ground a paw sweeps while it stands, times steps per second, over the share it stands
    reach=lambda g:g.stride*np.array(g.duty); rate=np.mean([np.gradient(U[p],dt) for p in PAWS],0); v=np.mean([rate*(reach(A)[k]*(1-mix)+reach(B)[k]*mix)/(A.duty[k]*(1-mix)+B.duty[k]*mix) for k in (0,1)],0)
    R=np.cumsum(v)*dt; R-=np.interp(0,t,R); n=int(round(T*fps)); F=np.arange(n+1)*T/n; S=[]
    w=np.interp(F,t,mix); body=np.interp(F,t,U['hl']); r=np.interp(F,t,R)
    for m,q in zip(w,body): x,y=at(A,q),at(B,q); S.append({k:x[k]*(1-m)+y[k]*m for k in x})
    # Slowing, his forelegs prop him while the hind feet gather under: he sits back against his own speed, breast low, back
    # rounding, head up; then the weight rolls forward again. Speeding up, he leans into it and digs with the hind legs.
    va,vb=A.stride/A.cycle,B.stride/B.cycle; x=np.clip(F/T,0,1); g=np.clip((va-vb)/2000.,-1,1)*(np.sin(np.pi*np.clip(x/.8,0,1))**2-.30*np.sin(np.pi*np.clip((x-.62)/.38,0,1))**2)
    # The breast sinks as the forelegs take him, and is up again when one of them folds through under it.
    sink=np.maximum(0,np.cos(2*np.pi*(body-.63)))**1.5*(1-w)
    for s,k,h in zip(S,g,sink):
        if k>0: h*=k; s['pel'][:]+=k*np.array([0,-20,-5,-1.,0,0])+h*np.array([0,-4,-10,-6.,0,0]); s['back'][0]-=4*k+2*h; s['chest'][0]+=3*h; s['soft'][5]-=6*h; s['neck'][0]+=6*k; s['head'][0]+=4*k; s['tail'][[1,3,5]]+=k*np.array([16,26,34])
        else: s['pel'][:]+=k*np.array([0,-14,9,3.,0,0]); s['back'][0]+=5*k; s['neck'][0]+=4*k; s['tail'][[1,3,5]]+=k*np.array([6,4,-8])
    for i,s in enumerate(S): s['pel'][1]+=r[i]
    for p in PAWS:
        k=0 if p[0]=='h' else 1; da,db=A.duty[k],B.duty[k]; duty=da+(db-da)*mix; u=U[p]; spots={}
        f=lambda g,x:at(g,x+g.phase[p])[p][1]
        for c in range(int(np.floor(u[0]))+1,int(np.floor(u[-1]))+1):          # one stance per whole number of his step count
            i=np.searchsorted(u,c); j=np.argmax((u-c>=duty)&(np.arange(len(u))>=i)); j=j or len(u)-1; m=(i+j)//2
            spots[c]=(i,j,R[m]+(1-mix[m])*f(A,da/2)+mix[m]*f(B,db/2)) if True else None
            if t[i]<=0<=t[j]: spots[c]=(i,j,f(A,(pa-A.phase[p])%1))
            if t[i]<=T<=t[j]: spots[c]=(i,j,np.interp(T,t,R)+f(B,(pb-B.phase[p])%1))
        def swung(g,d,x,c): e=f(g,min(d+x*(1-d),.9999)); return (e+g.stride*(d+x*(1-d))-f(g,d)-g.stride*d)/g.stride
        Y=[]
        for i,s in enumerate(S):
            uu=np.interp(F[i],t,u); m=w[i]; d=da+(db-da)*m; c=int(np.floor(uu)); x=uu-c
            if x<d or F[i]<=t[spots[c][1]]: qa,qb=min(x/d,1)*da,min(x/d,1)*db; y=spots[c][2]; air=None
            else: z=(x-d)/(1-d); qa,qb=da+z*(1-da),db+z*(1-db); g=(1-m)*swung(A,da,z,c)+m*swung(B,db,z,c); y=spots[c][2]+(spots[c+1][2]-spots[c][2])*g; air=(c,z)
            va_,vb_=at(A,qa+A.phase[p]),at(B,qb+B.phase[p])
            for name in [q for q in s if q[:2]==p]: s[name]=(1-m)*va_[name]+m*vb_[name]
            s[p][1]=y; Y.append(air)
            # sideways he has one spot per stance too
            side=lambda n:(lambda q:at(A,A.phase[p])[p][0]*(1-q)+at(B,B.phase[p])[p][0]*q)(np.clip(mix[(spots[n][0]+spots[n][1])//2],0,1) if n in spots else m) if not (n in spots and t[spots[n][0]]<=0) else at(A,A.phase[p])[p][0]
            side_=lambda n:at(B,B.phase[p])[p][0] if n in spots and t[spots[n][1]]>=T else side(n)
            own=(1-m)*at(A,A.phase[p])[p][0]+m*at(B,B.phase[p])[p][0]; s[p][0]+=side_(c)+(side_(c+1)-side_(c))*(smooth(air[1]) if air else 0)-own
        # a paw already in the air at either end keeps exactly the place its gait gives it there
        for e,g,q in ((0,A,pa),(-1,B,pb)):
            if Y[e] is None: continue
            off=at(g,q)[p][1]+r[e]-S[e][p][1]; same=[i for i in range(len(S)) if Y[i] and Y[i][0]==Y[e][0]]; z0=Y[e][1]
            for i in same: z=Y[i][1]; S[i][p][1]+=off*(smooth((1-z)/(1-z0)) if e==0 else smooth(z/z0))
    return F,S,lambda x:np.interp(x,t,R)
