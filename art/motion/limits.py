"""His joints, and how far each one goes.

Every joint is measured as a vet would: bend about the axis across the body, lean to the side about the axis in between, and twist
about the bone's own length (Grood and Suntay's order). 0 is how he stands. The angles are for the left side; the right is its mirror.
"""
import numpy as np
from skeleton import included
D=np.radians
def along(u):
    """Axes of a bone at rest: z down its length, x across the body."""
    z=u/np.linalg.norm(u); x=np.array([1.,0,0]); x=x-(x@z)*z; x/=np.linalg.norm(x); return np.stack([x,np.cross(z,x),z],1)
def angles(R,Q,sg):
    """Relative turn R of a joint -> bend, lean, twist in degrees."""
    S=np.swapaxes(Q,-1,-2)@R@Q; f=np.arctan2(-S[...,1,2],S[...,2,2]); w=np.arcsin(np.clip(S[...,0,2],-1,1)); t=np.arctan2(-S[...,0,1],S[...,0,0])
    return np.degrees(np.stack([f,w*sg,t*sg],-1))
def turned(a,Q,sg):
    """The turn with these angles: rotx(bend) @ roty(lean) @ rotz(twist), in the bone's own axes Q."""
    a=D(np.asarray(a,float)); f,w,t=a[...,0],a[...,1]*sg,a[...,2]*sg; cf,sf,cw,sw,ct,st=np.cos(f),np.sin(f),np.cos(w),np.sin(w),np.cos(t),np.sin(t); R=np.empty((*f.shape,3,3))
    R[...,0,0]=cw*ct; R[...,0,1]=-cw*st; R[...,0,2]=sw; R[...,1,0]=cf*st+sf*sw*ct; R[...,1,1]=cf*ct-sf*sw*st; R[...,1,2]=-sf*cw; R[...,2,0]=sf*st-cf*sw*ct; R[...,2,1]=sf*ct+cf*sw*st; R[...,2,2]=cf*cw
    return Q@R@np.swapaxes(Q,-1,-2)
# Degrees from standing: (least, most) for bend, lean, twist. A positive bend swings the lower end forward.
# Bend of elbow, knee, hock, wrist, shoulder and hip: a cat's passive range (Jaeger 2007: elbow 22-163, stifle 24-164, tarsus 21-175,
# carpus 22-198, shoulder 32-163, hip 33-164), taken from his standing angles. No published figures were found for lean and twist:
# those are estimates from the shape of the joints. The elbow and knee are hinges, a cat turns his forearm (twist of the hand),
# and shoulder and hip are balls held by muscle. His shoulder blade hangs in muscle alone, so it swings on when the shoulder is at its stop.
LIMIT=dict(blade=((-38,50),(-14,16),(-14,16)),upperarm=((-96,38),(-24,48),(-76,60)),forearm=((-19,122),(-8,4),(-2,12)),hand=((-154,24),(-24,32),(-45,95)),fingers=((-142,40),(-3,3),(-3,3)),
    thigh=((-62,88),(-22,58),(-48,46)),shin=((-97,40),(-9,6),(-9,3)),foot=((-48,110),(-20,20),(-26,30)),toes=((-130,52),(-3,3),(-3,3)))
FORE,HIND=('blade','upperarm','forearm','hand','fingers'),('thigh','shin','foot','toes')
LO,HI={k:np.array([[LIMIT[b][i][0] for i in range(3)] for b in B],float) for k,B in (('f',FORE),('h',HIND))},{k:np.array([[LIMIT[b][i][1] for i in range(3)] for b in B],float) for k,B in (('f',FORE),('h',HIND))}
FREE=dict(f=np.array([(0,0),(0,1),(1,0),(1,1),(1,2),(2,0),(3,0),(3,1),(3,2),(4,0)]).T,h=np.array([(0,0),(0,1),(0,2),(1,0),(2,0),(2,1),(2,2),(3,0)]).T)
W8=dict(f=np.array([.12,.22,.25,.7,1.])[:,None],h=np.array([.22,.25,.7,1.])[:,None])      # how much it matters where shoulder, elbow, wrist, knuckles and tip are
def over(a,kind): return np.maximum(LO[kind]-a,a-HI[kind]).max()
def chain(B,a0,J,Q,sg,A):
    """Joints of a leg for angles A (...,bones,3). -> turns of the bones, their lower ends"""
    n=len(Q); T=turned(A,Q,sg); L=np.diff(np.asarray(J),axis=0); R=B; p=a0; Rs,E=[],[]
    for k in range(n): R=R@T[...,k,:,:]; p=p+R@L[k]; Rs.append(R); E.append(p)
    return Rs,np.stack(E,-2)
def fit(B,a0,J,Q,sg,A,want,kind,floor,rounds=16):
    """The angles inside the limits that bring the paw nearest to where it was asked to be, the elbow or knee as near as may be.
    floor: least height of the elbow or knee, and of the wrist or hock."""
    lo,hi=LO[kind],HI[kind]; FI,FK=FREE[kind]; n=len(FI); A=np.clip(A,lo,hi); l,h=lo[FI,FK],hi[FI,FK]; mu=.02; W=W8[kind]; m=len(Q)-4
    def res(A):
        E=chain(B,a0,J,Q,sg,A)[1]; return np.concatenate([((E-want)*W).reshape(*A.shape[:-2],-1),.8*np.maximum(floor-E[...,m:m+2,2],0)],-1)
    r=res(A); c=r@r; I=np.eye(n)
    for _ in range(rounds):
        S=np.repeat(A[None],n,0); S[np.arange(n),FI,FK]+=.3; G=(res(S)-r).T/.3; g=G.T@r; x=A[FI,FK]
        on=~(((x<=l+1e-6)&(g>0))|((x>=h-1e-6)&(g<0)))      # those lying at a stop and pushed on into it stay there
        H=G.T@G+I*(mu*np.trace(G.T@G)/n+1e-6); H=H*np.outer(on,on)+np.diag(~on*1.); d=np.linalg.solve(H,-g*on); N=A.copy(); N[FI,FK]=np.clip(x+np.clip(d,-25,25),l,h); q=res(N); e=q@q
        if e<c-1e-9: done=c-e<1e-3; A,r,c,mu=N,q,e,max(mu*.3,1e-4)
        else: mu*=6; done=mu>50
        if done: break
    return A
