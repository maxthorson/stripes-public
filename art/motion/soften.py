"""Weight and looseness for a clip, worked on its states before the legs are solved.

    soften.apply(clip, S)     call in Clip.states after the overlays, before mirroring and resting on the floor

1 `glide`   every trunk channel becomes the smoothest path near its keys (least jerk), so holds stop being dead stops
            and a movement begins with a little counter movement and ends with a little too much
2 `heavy`   the pelvis, then each joint of the spine, then the tail follow their keys as masses on springs, each a
            little later than the one behind it; quick turns of the hips drag the rest (follow-through)
3 the head keeps its own aim in the world, a moment behind the shoulders
Paws are not touched: the legs are solved afterwards onto the same footprints. First and last frame stay exact.
Units: mm, degrees, seconds, Hz.
"""
import numpy as np
from scipy.linalg import solve_triangular
import pose
from pose import solve,vec,expm,SPINE_NAMES
from pose import PAWS
SETTLE=.50                                   # seconds added at the end of a movement so it can come to rest
GLIDE=dict(pel=.050,back=.060,chest=.060,neck=.050,head=.045,tail=.075)          # tau: motion faster than 1/(2 pi tau) Hz is given up
#            x    f    z    pitch side roll
PEL=dict(f=(1.7,1.9,2.1,2.0,1.7,1.6),z=(.55,.60,.50,.50,.50,.45),lead=(.75,.85,.80,.75,.70,.65))
JOINT=dict(delay=(.015,.030,.045,.060,.075,.085,.095),f=(3.4,3.2,3.0,3.0,3.2,3.6,4.0),z=(.50,.48,.46,.46,.48,.50,.55),lead=.7,drag=(.30,.35,.40,.40,.35,.45,.50))
HEAD=dict(delay=.060,f=3.0,z=.62,lead=.8)
TAIL=dict(delay=(.03,.03,.13,.13,.27,.27),f=(2.4,2.4,1.7,1.7,1.25,1.25),z=(.50,.55,.42,.50,.36,.45),lead=.45)
MOST=9.                                      # degrees a spine joint may leave its keyed bend


def ease(u): u=np.clip(u,0,1); return u*u*u*(10-15*u+6*u*u)
def glide(u,fps,tau,loop=False,moving=False):
    """argmin of |x-u|^2 + tau^6 |x'''|^2, through the first and last three samples of u (periodic for a loop)."""
    u=np.asarray(u,float); n=len(u); lam=(tau*fps)**6
    if np.ptp(u,axis=0).max()<1e-9 or n<12: return u.copy()
    if loop: w=2*np.pi*np.fft.rfftfreq(n); g=1/(1+lam*(2*np.sin(w/2))**6); return np.fft.irfft(np.fft.rfft(u,axis=0)*g[:,None],n,axis=0)
    D=np.diff(np.eye(n),3,axis=0); A=np.eye(n)+lam*D.T@D; k=np.r_[0,1,2,n-3,n-2,n-1]; i=np.setdiff1d(np.arange(n),k); x=u.copy(); x[i]=np.linalg.solve(A[np.ix_(i,i)],u[i]-A[np.ix_(i,k)]@u[k]); return x


def heavy(u,fps,f,z,lead,delay=0.,push=None,loop=False,sub=8,v0=None):
    """x'' = w^2 (u-x) - 2 z w (x' - lead u') + push, u taken `delay` earlier. One column per channel."""
    u=np.asarray(u,float); n,d=u.shape; f,z,lead,delay=[np.broadcast_to(np.asarray(a,float),(d,)) for a in (f,z,lead,delay)]; w=2*np.pi*f; h=1/fps/sub; t=np.arange(n)/fps
    if loop: k=3; U=np.concatenate([u]*k+[u[:1]]); P=None if push is None else np.concatenate([push]*k+[push[:1]])
    else: k=1; U=u; P=push
    m=len(U); tt=np.arange((m-1)*sub+1)*h; T=np.arange(m)/fps
    fine=np.stack([np.interp(tt-delay[j],T,U[:,j]) for j in range(d)],1); vel=np.gradient(fine,h,axis=0) if len(fine)>2 else fine*0
    if P is not None: P=np.stack([np.interp(tt,T,P[:,j]) for j in range(d)],1)
    x=fine[0].copy(); v=(vel[0].copy() if v0 is None else np.array(v0,float)); out=[x.copy()]
    for i in range(1,len(tt)):
        a=w*w*(fine[i]-x)+2*z*w*lead*vel[i]+(0 if P is None else P[i]); v=(v+h*a)/(1+2*z*w*h); x=x+h*v
        if i%sub==0: out.append(x.copy())
    o=np.array(out); return o[(k-1)*n:k*n] if loop else o


def column(S,k): return np.array([s[k] for s in S],float)
def home(x,u,T,t1,over=.32,loop=False):
    """Bring what is left of the swing to the exact last pose; a loop passes through its posture at the seam."""
    if loop: end=t1+T[1]; return u+(x-u)*(ease(T/over)*ease((end-T)/over))[:,None]
    k=1-ease((T-(t1-over))/over); return u+(x-u)*np.minimum(1,ease(T/.05))[:,None]*k[:,None]


def flight_of(c):
    e=dict((n,t) for t,n in reversed(c.events)); return (e['launch'],e.get('land')) if 'launch' in e and 'land' in e else None


def apply(c,S):
    T=np.asarray(c.T); fps=c.fps; loop=c.kind=='loop'; n=len(S); t1=T[-1]; fly=flight_of(c); amount=getattr(c,'loose',1.)
    if amount<=0 or c.fn: return S
    keep=np.ones(n)      # folded tight before a jump there is no room between forearm and chest: leave that moment as keyed
    if fly: keep=1-ease((T-(fly[0]-.50))/.22)*(1-ease((T-fly[0]-.02)/.14))
    # 1 least jerk. In the air and at the push the pelvis is ballistic, so there its path is left alone.
    free=np.ones(n)
    if loop: free=ease(T/.3)*ease((t1+T[1]-T)/.3)
    if fly: free=1-ease((T-(fly[0]-.22))/.10)*(1-ease((T-fly[1]-.02)/.10))
    for k,tau in GLIDE.items():
        u=column(S,k); x=glide(u,fps,tau*(.55 if fly else 1),loop); a=(free*keep if k=='pel' else free if loop else keep)[:,None]
        for s,v in zip(S,u+(x-u)*a): s[k]=v
    # 2 the pelvis as a mass on its legs
    u=column(S,'pel')
    if not fly: x=heavy(u,fps,PEL['f'],PEL['z'],PEL['lead'],0.,loop=loop)
    else:
        i=int(np.ceil(fly[1]*fps)); v=(u[i]-u[i-1])*fps; x=u.copy(); x[i:]=heavy(u[i:],fps,PEL['f'],PEL['z'],PEL['lead'],0.,v0=v)
    x=home(x,u,T,t1,loop=loop); x=u+(x-u)*amount
    for s,v in zip(S,x): s['pel']=v
    # the spine, joint after joint; the hips' own angular acceleration drags on each of them
    M=[solve(s) for s in S]; R=np.array([[m[b][:3,:3] for b in (*SPINE_NAMES,'head')] for m in M]); q=np.array([[vec(r[j-1].T@r[j]) for j in range(1,8)] for r in R])*180/np.pi
    ang=np.array([vec(R[max(i-1,0),0].T@R[min(i+1,n-1),0])*180/np.pi*fps/(2 if 0<i<n-1 else 1) for i in range(n)])
    if loop: ang=np.array([vec(R[i-1,0].T@R[(i+1)%n,0])*180/np.pi*fps/2 for i in range(n)])
    from scipy.ndimage import gaussian_filter1d as gf
    acc=np.gradient(gf(ang,.025*fps,axis=0,mode='wrap' if loop else 'nearest'),1/fps,axis=0); Q=np.zeros_like(q)
    for j in range(7):
        y=heavy(q[:,j],fps,JOINT['f'][j],JOINT['z'][j],JOINT['lead'],JOINT['delay'][j],push=-JOINT['drag'][j]*acc,loop=loop); y=home(y,q[:,j],T,t1,loop=loop); d=(y-q[:,j])*amount*keep[:,None]; Q[:,j]=q[:,j]+MOST*np.tanh(d/MOST)
    r0=R[0,8]; h=np.unwrap(np.array([vec(r0.T@r[8]) for r in R]),axis=0)*180/np.pi; y=heavy(h,fps,HEAD['f'],HEAD['z'],HEAD['lead'],HEAD['delay'],loop=loop); y=home(y,h,T,t1,loop=loop); h=h+(y-h)*amount*keep[:,None]
    for i,s in enumerate(S):
        A=[R[i,0]]; [A.append(A[-1]@expm(np.radians(Q[i,j]))) for j in range(7)]; hw=float(s['headw'][0]); A.append(r0@expm(np.radians(h[i]))) if hw>.5 else A.append(A[5]@R[i,5].T@R[i,8])
        old=s['fix'].reshape(18,3).copy(); new=old.copy()
        for j in range(1,9): base=R[i,j]@expm(-old[j]); new[j]=vec(base.T@A[j])
        s['fix']=new.ravel()
    # 3 the tail's own muscles start at the root and arrive at the tip last; the player adds its weight
    u=column(S,'tail'); x=heavy(u,fps,TAIL['f'],TAIL['z'],TAIL['lead'],TAIL['delay'],loop=loop); x=home(x,u,T,t1,.45,loop=loop); x=u+(x-u)*amount
    for s,v in zip(S,x): s['tail']=v
    return S
