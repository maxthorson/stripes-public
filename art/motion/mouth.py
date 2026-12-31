"""Washing that is done with the head: where the mouth goes, how a lick moves, and when.

    reach(c, point, target, w)   after his weight has settled, bend neck, chest and back until a point of the head is where it should be
    Licks(seed, ...)          bouts of licks with pauses; no two the same length, depth or place
    nuzzle(c, pose, bone, licks, w)   washing a place on his own body; the body answers every lick
    steady(c, paw, w)         a paw at the face stays put while the head travels

Curves and rates are measured from real cats washing (one lick .47 to .97 s, 1 to 13 in a run, median 4, pauses 1 to 3.7 s).
"""
from clips import *
MOUTH_=np.array([0,308.,306.])          # the tip of his muzzle in the rest pose, which is the head's own frame
#            neck p,s,r   chest p,s,r   back p,s,r : how willingly each bends to bring the mouth somewhere, degrees
GIVE=np.array([26,22,12, 9,9,5, 5,5,3.]); NECKY=np.array([34,26,15, 6,6,4, 1.8,1.8,1.2])      # NECKY: the throw comes out of the neck, his seat stays down


def wander(seed,rate=.35,n=4):
    """A slow drift with no rhythm, about -1 to 1."""
    g=np.random.default_rng(seed); f=rate*g.uniform(.45,1.8,n); q=g.uniform(0,TAU,n); a=g.uniform(.5,1,n); a/=np.sqrt((a*a).sum()/1.2); return lambda t:float((a*n_(TAU*f*t+q)).sum())


SNAP=((.08,.28),(.16,.64),(.21,.71),(.29,.80),(.37,.86),(.50,.95),(.72,1.))
def glance(c,t,to,k=1.,neck=None):
    """A look: most of the way in a fifth of a second, then the rest slowly."""
    a=c.now['head'].copy(); b=changed({'v':a},v=to)['v']; c.hold(t,'head'); [c.key(t+k*x,head=a+(b-a)*y) for x,y in SNAP]
    if neck is not None: c.go(t,t+.5*k,neck=neck)
    return t+.72*k


class Licks:
    """runs: licks in each bout; rests: seconds between them. Times are fixed when it is made."""
    def __init__(L,seed,t0,runs,rests=(),every=.62,vary=.13):
        g=np.random.default_rng(seed); L.t=[]; L.d=[]; L.a=[]; L.bout=[]; L.gaps=[]; t=t0; L.t0=t0
        for i,n in enumerate(runs):
            slow=g.normal(0,.05)
            for j in range(n):
                d=every*float(np.clip(np.exp(g.normal(slow,vary)),.75,1.5)); L.t.append(t); L.d.append(d); L.a.append(float(np.clip(g.normal(1,.24),.45,1.5))*(.75 if j==0 else 1)); L.bout.append(i); t+=d
            if i<len(rests): L.gaps.append((t,t+rests[i])); t+=rests[i]
        L.end=t; L.t,L.d,L.a=map(np.array,(L.t,L.d,L.a)); L.place=wander(seed+50,.3); L.cross=wander(seed+51,.42)
    def at(L,t):
        """phase 0-1, size, and which lick; size 0 between bouts."""
        i=np.searchsorted(L.t,t,'right')-1
        if i<0: return 0.,0.,0
        u=(t-L.t[i])/L.d[i]
        return (u,L.a[i],i) if u<1 else (0.,0.,i)
    def curve(L,t):
        """along: -1 at the start of the drag to +1 at its end, then quickly back. off: 0 on the fur, 1 at the most lifted. press: how much the tongue drags."""
        u,a,_=L.at(t); up=float(ease(u/.62)); down=float(ease((u-.62)/.38)); along=(up-down)*a; off=a*float(np.sin(np.pi*np.clip((u-.42)/.52,0,1))**2); press=a*float(np.sin(np.pi*np.clip(u/.62,0,1))**2); return along,off,press
    def mark(L,c):
        for t,d in zip(L.t,L.d): c.event(t+.25*d,'lick')
        c.after(L.mouth); return L
    def mouth(L,T,S):
        """Jaw, tongue and lids of every lick. The tongue is out just before the drag begins, lies along the fur with its tip down, curls up as the chin
        rises and is gone before the next one. No two open equally far, and his eyes sink shut over a run of licks and come open when it ends."""
        g=np.random.default_rng(int(L.t0*1000)+len(L.t)); n=len(L.t); wide=np.clip(g.normal(1,.16,n),.7,1.35); early=g.uniform(.10,.2,n); late=g.uniform(.64,.78,n); shut=np.clip(g.normal(.86,.09,n),.66,1); ends=np.append(np.diff(L.bout)!=0,True); first=np.r_[True,ends[:-1]]
        for t,s in zip(T,S):
            jaw=out=dip=lid=0.
            for i in np.flatnonzero((L.t-.5<t)&(t<L.t+L.d+.5)):
                a,d=L.t[i],L.d[i]; x=(t-a)/d; o=float(ease((x+early[i])/.22)*ease((late[i]-x)/.24)); size=(.62+.38*min(L.a[i],1.35))*wide[i]
                jaw=max(jaw,13*size*float(ease((x+early[i]+.08)/.24)*ease((late[i]+.10-x)/.28))); q=15.5*size*o
                if q>out: out=q; dip=o*(15-26*float(ease((x-.05)/.6)))
                lid=max(lid,shut[i]*float(ease((t-a+(.24 if first[i] else .12))/(.26 if first[i] else .14))*ease((a+d+(.30 if ends[i] else .12)-t)/(.32 if ends[i] else .14))))
            s['jaw'][0]=max(s['jaw'][0],jaw); s['tongue'][:]=[max(s['tongue'][0],out),s['tongue'][1]+dip]; s['lid'][:]=np.clip(np.maximum(s['lid'],lid),0,1)
    def resting(L,t,r=.25): return max([float(ease((t-a)/r)*ease((b-t)/r)) for a,b in L.gaps]+[0.])


MOST=np.array([80,62,30, 28,46,22, 45,32,30.])         # no bend past this


def reach(c,point,target,w,give=GIVE,firm=2.5):
    """point(t): place in the head's rest frame. target(t,s,M): where it should be, as a place in the world, or as (bone, place in that
    bone's rest frame) if it is on his own body and moves when he bends. M is the spine as keyed. w(t): 0 to 1."""
    give=np.asarray(give,float); keys=('neck','chest','back')
    def fn(T,S):
        last=None
        for t,s in zip(T,S):
            k=w(t)
            if k<=1e-4: last=None; continue
            M=solve(s,'spine'); h=np.r_[point(t),1.]; g=target(t,s,M); base=np.concatenate([s[n] for n in keys]); a=(M['head']@h)[:3]; hold=np.linalg.inv(M['pelvis'])
            def put(q):
                v=base+q; s['neck'],s['chest'],s['back']=v[:3],v[3:6],v[6:]; m=solve(s,'spine'); goal=(m[g[0]]@np.r_[g[1],1.])[:3] if isinstance(g,tuple) else g; o=np.maximum(abs(v)-MOST,0)*np.sign(v)/2.
                return np.r_[((m['head']@h)[:3]-goal)/firm,q/give,o]
            q=np.zeros(9); far=put(q)[:3]*(1-k)       # part of the way while w is on its way
            def res(q): r=put(q); r[:3]-=far; return r
            if last is not None: q=last.copy()        # carry on from the frame before, or the neck jumps between two ways of getting there
            r=res(q); f=r@r; lam=.3
            for _ in range(12):
                J=np.array([(res(q+e*.5)-r)/.5 for e in np.eye(9)]).T; A=J.T@J
                for _ in range(6):
                    d=np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-4),-J.T@r); d*=min(1,(12 if last is not None else 25)/max(abs(d).max(),1e-9)); r2=res(q+d); f2=r2@r2
                    if f2<f: q=q+d; r=r2; ok=f-f2; f=f2; lam*=.3; break
                    lam*=4
                else: break
                if ok<1e-4 or abs(d).max()<.02: break
            put(q); last=q; s['_miss']=np.array(np.linalg.norm(res(q)[:3])*firm); put(q)
        # the last trace of a jerk goes out of the spine; the mouth gives a millimetre or two
        V=np.array([np.concatenate([s[n] for n in keys]) for s in S])
        from scipy.ndimage import gaussian_filter1d as gf; G=gf(V,.028*c.fps,axis=0,mode='nearest'); m=gf(np.array([1. if w(t)>1e-4 else 0. for t in T]),.05*c.fps,mode='nearest')[:,None]; V=V+(G-V)*np.minimum(1,2*m)
        for s,v in zip(S,V): s['neck'],s['chest'],s['back']=v[:3].copy(),v[3:6].copy(),v[6:].copy()
    return c.after(fn)


def on(M,b,p): return (M[b]@np.r_[p,1.])[:3]
def in_bone(M,b,x): return (np.linalg.inv(M[b])@np.r_[x,1.])[:3]


def side_of(M,h=MOUTH_):
    """Where his muzzle is, the way a lick drags the tongue (chin going up) and the way off the fur, in the world."""
    H=M['head']; return on(M,'head',h),H[:3,2].copy(),-H[:3,1].copy()
def nuzzle(c,pose_,bone,L,w,long=26.,off=16.,press=3.,rock=1.,point=MOUTH_,drift=5.,toss=0.,give=GIVE):
    """His mouth washes a place on his own body: `pose_` is a state in which it already lies there. Every lick drags along the fur, lifts off
    and comes back somewhere a little different (no bone: a limb that lies still on the floor); between bouts the nose stays in the coat. The body gives under each one."""
    M=solve(rest_on_floor(pose_)); x,up,out=side_of(M,point); q,T_=(in_bone(M,bone,x),np.linalg.inv(M[bone])[:3,:3]) if bone else (x,np.eye(3)); up,out=T_@up,T_@out; side=np.cross(up,out)
    def target(t,s,M): a,b,p=L.curve(t); v=q+up*(a*long/2+drift*L.place(t))+out*(b*off-press*p)+side*drift*L.cross(t); return (bone,v) if bone else v
    reach(c,lambda t:point,target,w,give); return answer(c,L,rock,toss=toss)
def answer(c,L,k=1.,lag=.05,toss=0.):
    """What every lick does to the rest of him: head nods, the shoulders rock, and a little of it gets to the hips.
    toss: degrees the chin is thrown up and out at the end of a long lick, turning to one side or the other as it goes."""
    def fn(t,s):
        a,b,_=L.curve(t); a1,b1,_=L.curve(t-lag); a2,_,_=L.curve(t-2*lag)
        if toss: z=L.cross(t); b=min(b,1.1); s['head'][:]+=toss*b*np.array([1.,.35*z,.55*(1 if z>0 else -1)*min(1,abs(z)*2)]); s['neck'][0]+=.25*toss*b
        s['head'][0]+=4.5*k*a; s['head'][2]+=1.5*k*L.cross(t)*abs(a); s['chest'][0]+=1.6*k*a1; s['chest'][2]+=1.5*k*a1; s['back'][0]+=.9*k*a2; s['pel'][0]+=1.6*k*a2; s['pel'][5]+=.55*k*a2; s['soft'][:]+=np.array([.6*a2,1.2*a2,0,.8*a1,1.6*a1,0])*k
    return c.wave(fn)
def drifting(c,seed,w,k=1.,rate=.18):
    """Nothing living holds still: slow, unrelated drift of hips, chest, neck and head while w(t) is up."""
    W=[wander(seed+i,rate*(1+.23*i)) for i in range(7)]
    def fn(t,s): a=k*w(t); s['pel'][0]+=a*2.*W[0](t); s['pel'][5]+=a*.9*W[1](t); s['chest'][2]+=a*1.2*W[2](t); s['chest'][1]+=a*1.*W[3](t); s['neck'][1]+=a*1.5*W[4](t); s['head'][:]+=a*np.array([1.6*W[5](t),1.8*W[6](t),1.*W[3](t)])
    return c.wave(fn)
def steady(c,p,w,holds=(),keep=.85,smooth=.30,most=16.):
    """A paw at his face stays nearly where it is in the room while the head does the travelling. It may slide along the face, not into it.
    holds: spans in which the head leaves it and it hangs where it was."""
    def fn(T,S):
        k=np.array([w(t) for t in T])
        if k.max()<=0: return
        H=np.array([solve(s,'spine')['head'] for s in S]); v=np.array([s[p+'_h'][:3] for s in S]); x=np.einsum('fij,fj->fi',H[:,:3,:3],v)+H[:,:3,3]; from scipy.ndimage import gaussian_filter1d as gf
        y=gf(x,smooth*c.fps,axis=0,mode='nearest'); d=np.einsum('fji,fj->fi',H[:,:3,:3],(y-x)*keep); d[:,1]=np.maximum(d[:,1],-1); n=np.linalg.norm(d,axis=1,keepdims=True); d=d*np.minimum(1,most/np.maximum(n,1e-6)); d=gf(d,.03*c.fps,axis=0,mode='nearest')
        for s,a,b in zip(S,d,k): s[p+'_h'][:3]+=a*b
        for a,b in holds:
            i=int(round(a*c.fps)); g=S[i]['head'].copy(); at_=x[i]+[0,0,-9.]
            for j,t in enumerate(T):
                q=window(t,a-.02,b+.02,.24)
                if q>0: s=S[j]; s[p+'_h'][:3]+=q*(H[j][:3,:3].T@(at_-H[j][:3,3])-s[p+'_h'][:3]); s[p+'_h'][4]+=q*(s['head'][0]-g[0]); s[p+'_h'][3]-=q*(s['head'][1]-g[1])*.8
    return c.after(fn)

def tongue_at(s,M):
    """Points over the front half of his tongue, where the game puts it, in the world."""
    import face
    S=np.linspace(.55,1,10); P=np.array([[x*4.5*np.sqrt(1-.99*max(0,(u-.8)/.2)**2),-38.7+1.3*u**3+y,21+29.5*u] for u in S for x in(-1,0,1) for y in(-.9,.9)]); w=face.smooth((np.repeat(S,6)-.48)/.42)[:,None]
    m=face.moves(0,float(s['jaw'][0]),float(s['tongue'][1]),float(s['tongue'][0])); f=lambda n:P@m[n][0].T+m[n][1]; return face.to_cat(f('tongue')*(1-w)+f('lick')*w)@M['head'][:3,:3].T+M['head'][:3,3]


def meet(c,runs,p='fl',near=2.5,most=15.):
    """In every drag the paw slides across under his lips until the tongue lies on it. near: mm between tongue and skin, which his short fur there fills."""
    from scipy.spatial import cKDTree; from scipy.interpolate import PchipInterpolator; import touch
    def fn(T,S):
        X,Y=[],[]; q=[LIGHT[k][LIGHT['part']<2][touch.PAWV[p]] for k in('points','weights')]
        for L in runs:
            for a,d in zip(L.t,L.d):
                D=np.zeros(3)
                for _ in range(4):
                    G=[]
                    for x in (.06,.2,.34):
                        s={k:v.copy() for k,v in S[min(len(S)-1,int(round((a+x*d)*c.fps)))].items()}; s[p+'_h'][:3]+=D; M=solve(s); y=skin(M,*q); z=tongue_at(s,M); e,j=cKDTree(y).query(z); n=e.argmin(); G.append(np.linalg.inv(M['head'])[:3,:3]@(z[n]-y[j[n]])*(1-min(1,near/max(e[n],.1))))
                    D=D+np.mean(G,0)*[1,.6,1]; D*=min(1,most/max(np.linalg.norm(D),.1))
                X+=[a-.02*d,a+.5*d]; Y+=[D,D]
        i=np.argsort(X); X=np.array(X)[i]; Y=np.array(Y)[i]; k=np.r_[True,np.diff(X)>1e-3]; f=PchipInterpolator(X[k],Y[k],axis=0)
        for t,s in zip(T,S): s[p+'_h'][:3]+=f(np.clip(t,X[0],X[-1]))*max(window(t,L.t0-.03,L.end-.06,.16) for L in runs)
    return c.after(fn)


def frame_of(p): return 'pelvis' if p[0]=='h' else 'withers'
def carried_by(s,p,near=None,host=None):
    """The paw target that keeps a paw exactly where state s has it, but in the frame of the trunk (or of the head)."""
    from scipy.optimize import least_squares
    M=solve(rest_on_floor(s)); h=host or frame_of(p); B=M[h]; w=s[p+'_w']
    F,T=pose.paw_frame(p,s[p]); e=s[p][:3].copy()
    for k,n,q in (('_b',frame_of(p),w[0]),('_h','head',w[1])):
        if q>.5: f,t=pose.paw_frame(p,s[p+k]); e=on(M,n,s[p+k][:3]); F=M[n][:3,:3]@f; T=M[n][:3,:3]@t
    F,T=B[:3,:3].T@F,B[:3,:3].T@T; x0=np.array(near[3:] if near is not None else [0,s[p][4],0,s[p][6]],float)
    def miss(x): f,t=pose.paw_frame(p,np.r_[0,0,0,x]); return np.r_[(f-F).ravel(),(t-T).ravel(),(x-x0)*1e-5]
    best=min((least_squares(miss,x0+d) for d in ([0,0,0,0],[0,0,60,0],[0,0,-60,0],[60,0,0,0],[-60,0,0,0])),key=lambda r:r.cost); return np.r_[in_bone(M,h,e),best.x]


#           fold (+ to the palm)  sideways  turn (+ palm inwards)  toes (+ to the palm)
HAND_LIMITS=np.array([[-8,115],[-30,30],[-25,95],[-60,75]],float)
_FORE={k:np.array(rig.REST['fore_'+k]) for k in 'lr'}
def hand_angles(F,H,T,side):
    """How a wrist and its toes are bent, degrees with a sign, from the matrices of forearm, hand and fingers. Standing it is about 0, 0, 0, -57; tucked in the loaf the fold is 155."""
    unit=lambda v:v/np.linalg.norm(v); j=_FORE[side]; sg=1 if side=='l' else -1; a,h=unit(j[3]-j[2]),unit(j[4]-j[3]); R=F[:3,:3].T@H[:3,:3]; d=R@h; n=unit(np.cross(a,[0,-1.,0])); palm=np.cross(n,a); s=1 if palm[1]<0 else -1; palm,n=palm*s,n*s
    q=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]); turn_=np.degrees(2*np.arctan2(q@a,1+np.trace(R)))*sg; Q=H[:3,:3].T@T[:3,:3]; t=j[5]-j[4]; f=lambda v:np.degrees(np.arctan2(v[1],-v[2])); curl=(f(h)-f(t)-np.degrees(np.arctan2(Q[2,1],Q[1,1]))+90)%360-90
    return np.array([np.degrees(np.arctan2(d@palm,d@a)),np.degrees(np.arcsin(np.clip(d@n,-1,1)))*sg,turn_,curl])
def open_wrist(c,p='fl',limits=HAND_LIMITS):
    """A paw at his face bends only as a cat's does: to the palm, hardly backwards. Past that the hand turns about its toe tips, which stay where they are, and the toes keep their curl."""
    lo,hi=limits.T
    def fn(T,S):
        D_=np.zeros((len(S),4)); d=np.zeros(3)
        for i,s in enumerate(S):
            w=s[p+'_w'].sum()
            if w<.05: d=d*.9; D_[i,:3]=d; continue
            keys=[p]+[p+k for k in ('_b','_h')]; was={k:s[k].copy() for k in keys}
            def put(x):
                for k in keys: q=w if k==p else 1.; s[k]=was[k].copy(); s[k][3:6]+=x*q; s[k][6]+=x[1]*q
                M=solve(s); a=hand_angles(M[f'forearm_{p[1]}'],M[f'hand_{p[1]}'],M[f'fingers_{p[1]}'],p[1]); g=8*(1-min(1,w)); return np.maximum(a-hi-g,0)+np.minimum(a-lo+g,0)
            f=put(d)
            for _ in range(8):
                e=f[:3]
                if abs(e).max()<.5: break
                J=np.array([(put(d+x)[:3]-e)/2. for x in np.eye(3)*2.]).T; d=np.clip(d+np.clip(-J.T@np.linalg.solve(J@J.T+.05*np.eye(3),e),-12,12),-70,70); f=put(d)
            if abs(f[:3]).max()<=0: d=d*.97
            D_[i]=[*d,-f[3]]
            for k in keys: s[k]=was[k]
        from scipy.ndimage import gaussian_filter1d as gf; D_=gf(D_,.05*c.fps,axis=0,mode='nearest')
        for s,x in zip(S,D_):
            for k in (p+'_b',p+'_h'): s[k]=s[k].copy(); s[k][3:6]+=x[:3]; s[k][6]+=x[1]+x[3]
        c.wrist_help=np.abs(D_).max(0)
    return c.after(fn)
def give(c,p='fl',deep=3.6,every=1):
    """The paw gives way under a mouth that comes down on it, so that lips press into fur and not through the foot."""
    def fn(T,S):
        import touch as t; from scipy.ndimage import gaussian_filter1d as gf,maximum_filter1d as mf; n=len(S); o=np.zeros(n); I=[i for i in range(0,n,every) if S[i][p+'_w'][1]>.6]
        def depth(i,x):
            s=copy(S[i]); s[p+'_h'][2]-=x; M=solve(s); k=rig.skin(t.P,t.W,np.array([M[b] for b in rig.NAMES])); h=M['head']
            for q in (2,3): k[t.PART==q]=t.P[t.PART==q]@h[:3,:3].T+h[:3,3]
            return t.depth(k,t.MUZZLE,t.TUBE[p],4)
        for _ in range(2):
            d=np.zeros(n)
            for i in I: d[i]=max(0,depth(i,o[i])-deep)
            if d.max()<1.: break
            o+=gf(mf(d,int(.12*c.fps)|1),.05*c.fps,mode='nearest')*1.15
        for s,x in zip(S,o): s[p+'_h']=s[p+'_h'].copy(); s[p+'_h'][2]-=x
    return c.after(fn)
def trail(c,mid=.09,tip=.21):
    """The tail follows from its root: the middle a moment later, the end last."""
    def fn(T,S):
        V=np.array([s['tail'] for s in S])
        for j,lag in ((2,mid),(3,mid),(4,tip),(5,tip)):
            v=np.interp(T-lag*np.clip((T[-1]-T-.1)/.5,0,1),T,V[:,j])
            for s,x in zip(S,v): s['tail'][j]=x
    return c.after(fn)
