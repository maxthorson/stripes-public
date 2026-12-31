"""Stripes and his toy, after three videos of one play bout.

The toy is a soft shaggy tube with a waist. Its own state, one row of numbers: x f z of the waist, yaw pitch roll of its length, bend at the
waist to the side and up. Its place is keyed in the world; mouth and paws are then brought to it, so what he holds goes where he goes.
    Toy(c)            the track of a clip: .key(t,...), .go(t0,t1,...), .at(t), .point(t,u,side,up)
    bite(c,...)       the mouth stays on a place on the toy
In clips.json a clip names its track in `toy`; rows are x y z cm, quaternion x y z w, bend about local z and about local x in degrees.
"""
from mouth import *
from mouth import _FORE
from scipy.optimize import least_squares
LONG,THICK,CORE=210.,29.,17.      # mm: length, radius over the shag, radius that really resists
TOY0=np.zeros(8)
def toy_matrix(v): M=np.eye(4); M[:3,:3]=turn(v[4],v[3],v[5]); M[:3,3]=v[:3]; return M
def on_toy(v,u,side=0.,up=0.):
    """A point of the toy in the world: u -1 to 1 along it, side to its left and up in mm. The two halves turn about the waist."""
    y=u*LONG/2; k=float(np.tanh(y/30.)); b=turn(k*v[7]/2,k*v[6]/2,0); h=b@np.array([side,abs(y)*np.sign(y),up]); return (toy_matrix(v)@np.r_[h,1])[:3]
class Toy:
    def __init__(o,c,v): o.keys=[(0.,np.array(v,float))]; c.toy=o; o.c=c
    def key(o,t,*v,**k):
        """x f z yaw pitch roll bend lift; None keeps a value."""
        a=o.keys[-1][1].copy(); [a.__setitem__(i,x) for i,x in enumerate(v) if x is not None]; [a.__setitem__(dict(x=0,f=1,z=2,yaw=3,pitch=4,roll=5,bend=6,lift=7)[n],x) for n,x in k.items()]; o.keys.append((t,a)); return o
    def hold(o,t): return o.key(t) if t>o.keys[-1][0]+1e-6 else o
    def go(o,t0,t1,*v,**k): o.hold(t0); return o.key(t1,*v,**k)
    def at(o,t):
        if not hasattr(o,'f') or o.n!=len(o.keys): a=np.array([k[0] for k in o.keys]); b=np.array([k[1] for k in o.keys]); o.n=len(a); o.f=PchipInterpolator(np.r_[a[0]-1,a,a[-1]+1],np.r_[b[:1],b,b[-1:]])
        v=o.f(float(np.clip(t,o.keys[0][0]-.5,o.keys[-1][0]+.5)))
        if hasattr(o,'lift'): k=o.lift(t); v[4]-=5*k; v[2]+=11*k          # the end in his mouth comes off the floor
        for t0,h in getattr(o,'tugs',()):
            u=(t-t0)/.19
            if 0<u<1: a=h*float(np.sin(np.pi*u**.65)**2); v[1]-=13*a; v[2]+=5*a; v[3]+=4*a; v[6]+=9*a
        return v
    def point(o,t,u,side=0.,up=0.): return on_toy(o.at(t),u,side,up)
def rows(c):
    """The track as the game reads it, in the frame of the clip's root."""
    from scipy.spatial.transform import Rotation; out=[]
    for t,(x,f,y,z) in zip(c.T,c.R):
        m=np.eye(4); m[:3,:3]=turn(0,y,0); m[:3,3]=[x,f,z]; v=c.toy.at(t); A=np.linalg.inv(m)@toy_matrix(v); out.append(np.r_[A[:3,3]*.1,Rotation.from_matrix(A[:3,:3]).as_quat(),v[6],v[7]])
    q=np.array(out)
    for i in range(1,len(q)):
        if q[i,3:7]@q[i-1,3:7]<0: q[i,3:7]*=-1
    return q
def write_toy(c,folder): rows(c).astype('<f4').tofile(folder/f'{c.name}.toy.bin'); c.more['toy']=f'{c.name}.toy.bin'


# ---- tools ----
def lay(c,ch,*ks):
    """Keys of one channel as (time, value) or (time, value, hold until)."""
    for k in ks:
        t,v=k[:2]; c.keys[ch]=[q for q in c.keys[ch] if q[0]<t-1e-6]; c.keys[ch].append((t,changed(c.now,**{ch:v})[ch])); c.now[ch]=c.keys[ch][-1][1].copy()
        if len(k)>2: c.keys[ch].append((k[2],c.now[ch].copy()))
        c.length=max(c.length,c.keys[ch][-1][0])
    return c
def settled(c):
    """His weight meets the floor before mouth and paws go to the toy."""
    def fn(T,S):
        G=[rest_on_floor(s) for s in S]; d=np.array([a['pel'][[2,3]]-b['pel'][[2,3]] for a,b in zip(G,S)]); d=gaussian_filter1d(d,.03*c.fps,axis=0,mode='nearest')
        for s,x in zip(S,d): s['pel'][[2,3]]+=x; s['ground'][:]=0
    return c.after(fn)
def spans(*ks):
    """A weight that is up between the pairs (from, to, ramp in, ramp out)."""
    return lambda t:max([float(ease((t-(a-i))/i)*ease(((b+o)-t)/o)) for a,b,i,o in ks]+[0.])
def bite(c,where,w,give=NECKY*1.6,deep=0.):
    """The mouth stays on the toy: where(t) gives (u, side, up) on it."""
    return reach(c,lambda t:MOUTH_+[0,-deep,0],lambda t,s,M:c.toy.point(t,*where(t)),w,give)
def seen_from(s,p,v,near):
    """A place in the world for paw p, in the frame of the trunk as it is in state s."""
    s={k:x.copy() for k,x in s.items()}; s[p][:]=v; s[p+'_w'][:]=0; return carried_by(s,p,near=near)
def limb(c,p,*parts,low=6.):
    """What a paw does, part by part: (from, to, place, *(time, place on the way)). A place is a paw target in the world, a function of time
    that gives one, or ('b', target in the frame of the trunk). The way from one part to the next is made in the frame of the trunk, so a
    paw goes round him when he rolls and not through him; the points on the way are in that frame too."""
    b=p+'_b'; w=p+'_w'; h=frame_of(p)
    def fn(T,S):
        at=lambda t:int(np.clip(round(t*c.fps),0,len(T)-1)); own=[]
        for q in parts:
            t0,t1,place=q[:3]
            for i in range(at(t0),at(t1)+1):
                s=S[i]
                if isinstance(place,tuple): s[b][:]=place[1](T[i]) if callable(place[1]) else place[1]; s[w][:]=[1,0]
                else: s[p][:]=place(T[i]) if callable(place) else place; s[w][:]=0
            own.append((at(t0),at(t1)))
        for (q,(_,i)),(j,_) in zip(zip(parts,own),own[1:]):
            A=carried_by(S[i],p) if S[i][w][0]<.5 else S[i][b].copy(); on_way=[]
            for t,v in q[3:]: on_way.append((at(t),seen_from(S[at(t)],p,v[1],on_way[-1][1] if on_way else A) if isinstance(v,tuple) else np.array(v,float)))
            B=carried_by(S[j],p,near=on_way[-1][1] if on_way else A) if S[j][w][0]<.5 else S[j][b].copy()
            k=[(i,A),*on_way,(j,B)]; f=PchipInterpolator([a for a,_ in k],[v for _,v in k])
            for n in range(i+1,j):
                s=S[n]; v=f(n); M=solve(s,'spine'); e=on(M,h,v[:3])
                if e[2]<low: e[2]=low; v[:3]=in_bone(M,h,e)
                s[b][:]=v; s[w][:]=[1,0]
    return c.after(fn)
def upon(c,where,yaw,lift,roll,toe):
    """A paw target that lies on the toy. where(t): (u, side, up)."""
    return lambda t:np.r_[c.toy.point(t,*where(t)),yaw,lift,roll,toe]
PLAY_LIMITS=np.array([[-25,115],[-32,32],[-40,95],[-75,75]],float)      # a paw that braces bends further back than one he washes
def loose_wrist(c,p,w,limits=PLAY_LIMITS):
    """Where w(t) says so, a paw is bent only as a cat's bends: it turns about its toe tips, which stay where they are, and its wrist stays off the floor."""
    lo,hi=limits.T; q=p[1]; tip=_FORE[q][3]
    def fn(T,S):
        D=np.zeros((len(S),3)); C=np.zeros(len(S)); d=np.zeros(3); W=np.array([w(t) for t in T])
        def put(s,k,was,x,curl=0.): s[k]=was.copy(); s[k][3:6]+=x; s[k][6]+=x[1]+curl
        for i,s in enumerate(S):
            if W[i]<=0: d=d*.8; D[i]=d; continue
            k=p+'_b' if s[p+'_w'][0]>.5 else p; was=s[k].copy()
            def off(x):
                put(s,k,was,x); M=solve(s); a=hand_angles(M['forearm_'+q],M['hand_'+q],M['fingers_'+q],q); e=np.maximum(a-hi,0)+np.minimum(a-lo,0); return np.r_[e[:3]/4,max(0,15-on(M,'hand_'+q,tip)[2])/2,(x-d)/40,x/90],e[3]
            z=min((least_squares(lambda x:off(x)[0],x0,diff_step=.02,x_scale=20.,max_nfev=14) for x0 in ([d+.5] if i and W[i-1]>0 else [d+.5,[60,0,0],[-60,0,0],[0,40,40],[0,-40,-40]])),key=lambda z:z.cost)
            d=z.x; D[i]=d; C[i]=-off(d)[1]; put(s,k,was,np.zeros(3))
        n=.045*c.fps; D=gaussian_filter1d(D,n,axis=0,mode='nearest'); C=gaussian_filter1d(C,n,mode='nearest')
        for s,x,u,g in zip(S,D,C,W):
            for k in (p,p+'_b'): put(s,k,s[k].copy(),x*g,u*g)
    return c.after(fn)
HEADSKIN=(LIGHT['part']==1)
def off_the_floor(c,w,least=5.):
    """The skull rests on the floor, it does not go through it."""
    p=LIGHT['points'][HEADSKIN][::7]; mid=p.mean(0)
    def target(t,s,M): q=p@M['head'][:3,:3].T+M['head'][:3,3]; return on(M,'head',mid)+[0,0,float(pose.soft_up(least-q[:,2].min(),2.))]
    return reach(c,lambda t:mid,target,w,NECKY)
LIMBS=[LIGHT[k][LIGHT['part']<2][::2] for k in ('points','weights')]
def clear_floor(c,least=-4.,most=16.):
    """What presses him into the floor by his elbows lifts him instead, a few millimetres at most."""
    def fn(T,S):
        u=np.array([min(most,max(0.,least-pose.skin(solve(s),*LIMBS)[:,2].min())) for s in S]); n=int(.05*c.fps)*2+1
        from scipy.ndimage import maximum_filter1d; u=gaussian_filter1d(maximum_filter1d(u,n),.035*c.fps,mode='nearest')
        for s,x in zip(S,u): s['pel'][2]+=x
    return c.after(fn)
def shake(c,t0,*swings):
    """He shakes his head once and a half: it whips over to one side, over to the other and is still; the ears fly after it.
    swings: (seconds after t0, degrees). Laid on last, or the weight in his body smooths it away."""
    a=np.array([(-.04,0),(0,0),*swings,(swings[-1][0]+.04,0)],float); f=PchipInterpolator(a[:,0],a[:,1])
    def fn(T,S):
        for t,s in zip(T,S):
            u=t-t0
            if 0<u<a[-1,0]+.12:
                v=float(f(np.clip(u,0,a[-1,0]))); late=float(f(np.clip(u-.035,0,a[-1,0]))); s['head']+=[0,.22*v,v]; s['neck'][2]+=.5*float(f(np.clip(u-.012,0,a[-1,0])))
                k=window(u,.03,a[-1,0],.05); s['ear_l'][1]+=k*20+.3*late; s['ear_r'][1]+=k*20-.3*late
    return c.after(fn)


# How far each part of him is rolled onto his left side, degrees, read off the two films: (seconds, hips, ribs, shoulders, head).
# From 6.2 to 8.4 s the fit has the hips at 57; from above his belly shows all that time, so they are nearer 87.
ROLLS=[(0,2,9,8,-9),(0.2,8,18,18,-8),(0.45,7,12,12,-3),(0.7,4,-1,-1,11),(1,3,4,4,-52),(1.2,3,9,10,-68),(1.4,6,17,18,-60),(1.65,6,11,11,-44),(2,6,3,1,-27),(2.3,6,14,16,0),(2.6,10,19,20,16),(2.85,6,10,8,23),(3.05,3,-1,-1,29),(3.23,4,-1,-2,16),(3.33,3,-1,-2,-5),(3.42,4,-1,-2,-13),(3.6,4,-1,-2,-22),(3.78,4,-2,-3,-40),(3.95,6,-2,-3,-6),(4.1,5,-1,-2,6),(4.23,4,0,0,4),(4.33,8,12,12,12),(4.42,13,32,37,19),(4.52,14,36,41,36),(4.62,13,35,41,66),(4.73,15,43,54,81),(4.87,24,50,62,102),(4.95,35,61,70,123),(5.03,56,90,96,148),(5.12,79,126,129,165),(5.22,89,137,140,172),(5.35,97,136,143,172),(5.55,108,147,152,154),(5.8,101,138,135,141),(6.05,98,128,127,141),(6.17,92,108,101,141),(6.3,87,88,68,133),(6.4,87,76,65,108),(6.5,87,67,58,68),(6.6,87,62,53,44),(6.75,87,60,50,40),(7.05,87,56,40,42),(7.3,87,58,44,74),(7.48,86,58,47,81),(7.62,72,49,40,42),(7.8,62,41,32,17),(8,52,34,24,19),(8.2,43,28,17,16),(8.35,26,14,8,10),(8.5,10,16,14,6),(8.7,10,20,17,10),(9,-8,-2,-1,6)]
def rolled(c,table,until,out=.3):
    """The trunk rolls as measured, each part in its own time: head first, hips last. The gaze and the bends stay as keyed."""
    a=np.array(table,float); f=PchipInterpolator(a[:,0],a[:,1:])
    def fn(t,s):
        k=1-float(ease((t-until)/out)); h,r,w,n=f(np.clip(t,a[0,0],a[-1,0]))
        for q,j,v in (('pel',5,h),('back',2,r-h),('chest',2,w-r),('head',2,n)): s[q][j]+=k*(v-s[q][j])
    c.wave(fn)


# ---- the main bout, on the clock of the film ----
BACK=38.      # mm his seat lies further back than in a plain lying pose: the forelegs come straight out of his chest and the neck does the reaching
OVER=50.      # mm his middle lies towards the toy, so that its near end is straight before his nose
BLADE_=-14.; HOLD=0.          # shoulder blades drawn back; how far along the toy his left paw holds it
AT_TOY=changed(LIE,pel=[12+OVER,-150-BACK,110,8,0,0],back=[-16,-4,0],chest=[0,-4,0],neck=[-20,14,0],head=[-30,22,4],tail=[-20,-62,-62,-32,-100,-30],hl=[118+OVER,-46-BACK],hr=[-96+OVER,-44-BACK],fl=[96,300,8,8,14,0,0],fr=[-24+.4*OVER,346,8,0,14,0,0],fr_j=[0,BLADE_,4],fl_j=[35,BLADE_,4],melt=[.22,.07],ear_l=[0,0,0])
LEFT=mirror(SIDE)
@clip
def toy_play():
    """Bites it lying down, looks round, bites again, winds up and flops over his cheek onto his back, hooks it, shoves it, twists the front half up to bite, gets up, shakes his head, licks his lips, looks away."""
    END=12.9; X=126; F=-60; put=lambda p:STAND[p]+[X,F,0,0,0,0,0]; low=lambda p,k:lambda t:put(p)-[0,0,0,0,k*(1-float(ease((t-11.95)/.7))),0,0]; c=Clip('toy_play',AT_TOY,'stand',tags=['toy'],frm='toy'); c.loose=.6; c.aim=9.; o=Toy(c,[122,355,THICK-4,42,0,0,0,0]); c.start['lid'][:]=0
    # the toy
    o.go(3.45,3.75,114,336,None,48); o.go(3.8,4.13,136,318,None,78); o.go(4.62,4.84,128,334); o.go(5.5,5.74,124,352,None,86); o.key(6.05,118,360,None,87); o.key(6.22,76,374,THICK+6,96,bend=-14); o.key(6.36,84,312,THICK-4,102,bend=-4); o.key(6.6,96,288,None,103); o.go(6.98,7.2,88,264,None,84,bend=6); o.key(7.36,94,216,None,48,bend=10); o.go(7.62,7.8,122,216,None,38,bend=16); o.go(8.02,8.22,84,226,None,50,bend=4); o.key(8.45,64,232,None,58,bend=2); o.hold(END)
    o.lift=spans((-.3,.42,.2,.18),(2.0,3.22,.2,.1),(3.56,4.55,.12,.1))
    # trunk
    lay(c,'pel',(3.9,[12+OVER,-150-BACK,None,None,0,0]),(4.3,[16+OVER,-160-BACK,None,None,2,0]),(4.55,[26+.88*OVER,-156-.8*BACK,None,None,5,3]),(4.78,[42+.66*OVER,-156-.45*BACK,None,None,8,10]),(4.93,[60+.4*OVER,-150-.2*BACK,None,None,16,30]),(5.05,[90+.12*OVER,-132,None,None,26,72]),(5.17,[116,-122,None,None,33,106]),(5.36,[136,-120,None,None,34,100]),(6.05,[144,-120,None,None,34,100]),(6.38,[152,-134,None,None,34,97]),(6.62,[142,-152,None,None,36,90]),(8.05,[128,-148,90,0,35,84]),(8.3,[126,-160,112,6,30,58]),(8.52,[128,-172,124,21,22,24]),(8.78,[128,-196,168,19,10,3]),(9.1,[126,-206,190,13,6,0]),(9.55,[126,-208,196,13,5,0],11.9),(12.7,STAND['pel']+[X,F,0,0,0,0],END))
    lay(c,'ground',(.9,[1,1,6,10]),(1.2,[1,1,6,26]),(1.7,[1,1,6,10]),(2.2,[1,1,6,8]),(2.9,[1,1,6,30]),(3.35,[1,1,6,30]),(3.85,[1,1,6,17],4.16),(4.38,[1,1,12,16]),(4.48,[1,1,30,17]),(4.6,[1,1,34,28]),(4.72,[1,1,36,24]),(4.85,[1,1,36,9]),(4.98,[1,1,24,8]),(5.16,[1,1,5,1]),(6.36,[1,1,5,4]),(6.47,[1,1,5,16]),(6.68,[1,1,5,14]),(6.95,[1,1,5,18]),(7.26,[1,1,5,26]),(7.4,[1,1,5,26]),(7.54,[1,1,5,30],7.64),(7.86,[1,1,5,9],8.05),(8.12,[1,1,4,14]),(8.32,[1,1,2,58]),(8.52,[1,1,8,82]),(8.72,[.6,.6,40,89]),(8.92,[0,0,58,86]))
    lay(c,'melt',(4.3,[.22,.07]),(4.75,[.16,.06]),(5.2,[.30,.10]),(6.6,[.315,.118]),(8.05,[.315,.118]),(8.5,[.2,.08]),(9.0,[.03,.05],11.8),(12.6,[0,0],END))        # flat and long under his own weight, as in the film
    lay(c,'back',(4.5,[-18,-4,0]),(4.65,[-14,-6,8]),(4.85,[-14,-4,27]),(5.05,[-20,0,24]),(5.2,[-26,0,18]),(5.4,[-24,0,16],6.3),(6.62,[-32,0,-16],7.05),(7.35,[-28,0,-4],7.5),(7.75,[-18,0,-28]),(8.1,[-20,0,-28]),(8.4,[-32,0,-16]),(8.8,[-22,0,0]),(9.15,[-8,0,0],11.9),(12.6,[0,0,0],END))
    lay(c,'chest',(4.45,[2,6,0]),(4.65,[4,2,16]),(4.8,[2,-2,34]),(5.0,[-4,-4,34]),(5.2,[-8,-2,22]),(5.4,[-8,0,18],6.3),(6.6,[-12,0,-24],7.05),(7.35,[-14,0,-6],7.5),(7.72,[-6,-6,-30]),(8.1,[4,-6,-30]),(8.4,[-4,0,-14]),(8.75,[-12,0,0]),(9.1,[-6,0,0],9.9),(10.4,[-2,0,0],11.9),(12.6,[0,0,0],END))
    lay(c,'neck',(.45,[-20,10,0]),(.8,[-22,-16,-4],1.15),(1.55,[-20,10,0]),(3.18,[-22,12,0]),(3.3,[14,-2,0]),(3.5,[-22,12,0]),(4.4,[-26,4,0]),(4.6,[-24,0,4]),(4.8,[-28,-6,10]),(5.0,[-14,-6,8]),(5.2,[0,-6,8]),(6.2,[-2,-6,4]),(6.6,[-14,-6,-6],7.5),(7.8,[-14,-4,0]),(8.3,[-24,0,0]),(8.5,[-34,4,0]),(8.75,[-42,2,0]),(9.1,[-50,4,0]),(9.42,[-36,22,0]),(9.8,[-32,24,0]),(10.3,[-6,24,0],10.98),(11.16,[-12,0,0],11.8),(END,STAND['neck']))
    lay(c,'head',(.38,[-30,22,4]),(.62,[-44,-14,0]),(.82,[-42,-34,-4]),(1.0,[-34,-22,-24]),(1.2,[-24,8,-30]),(1.38,[-26,16,-18]),(1.62,[-34,22,-4]),(2.12,[-36,20,-2]),(2.3,[-26,26,16]),(2.5,[-28,28,20]),(3.18,[-28,26,16]),(3.3,[12,-8,20]),(3.47,[-32,20,2]),(3.6,[-34,16,-8]),(3.75,[-32,24,-22]),(3.95,[-30,26,6]),(4.2,[-20,28,8]),(4.42,[-20,28,14]),(4.55,[-34,16,34]),(4.7,[-46,-4,66]),(4.88,[-36,-18,92]),(5.05,[-16,-26,122]),(5.2,[2,-32,146]),(5.34,[-2,-32,140],6.05),(6.24,[-14,-34,118]),(6.38,[-24,-30,84]),(6.5,[-34,-22,28]),(6.62,[-38,-12,6]),(7.02,[-36,-10,16]),(7.3,[-38,-18,48],7.48),(7.72,[-52,-22,0],8.05),(8.25,[-44,-6,4]),(8.5,[-34,12,6]),(8.75,[-30,20,0]),(9.1,[-36,16,0]),(9.4,[-30,74,2]),(9.75,[-28,78,0]),(10.3,[-6,78,-3],10.98),(11.14,[-10,-4,2]),(11.3,[-12,-8,2],11.8),(12.1,[-6,14,0]),(END,STAND['head']))
    lay(c,'fr_j',(3.9,[0,BLADE_,4]),(4.1,[0,BLADE_,16]),(4.24,[0,BLADE_,24]),(4.4,[0,BLADE_,34]),(4.47,[0,-11,32]),(4.6,[0,-7,18]),(4.7,[0,-3,15]),(4.8,[0,0,5]),(5.26,[60,-15,-6],6.14),(6.29,[-26,-6,0],6.36),(6.5,[-4,0,4]),(6.6,[0,0,4]),(7.0,[50,0,4]),(7.5,[50,0,4]),(7.75,[50,0,-8],8.2),(8.7,[50,0,4]),(9.1,[0,0,0],END)); lay(c,'fl_j',(3.9,[35,BLADE_,4]),(4.1,[30,BLADE_,20]),(4.24,[30,BLADE_,28]),(4.39,[34,BLADE_,42]),(4.46,[35,-6,34]),(4.54,[36,0,26]),(4.62,[36,0,17]),(4.7,[36,0,14]),(4.8,[0,0,5]),(4.88,[-36,0,4]),(4.98,[-36,0,4]),(5.05,[0,0,4]),(6.38,[0,0,4]),(6.44,[10,0,4]),(6.58,[10,0,4]),(6.80,[73,-22,22],7.30),(7.46,[30,0,4]),(7.75,[30,0,4]),(8.05,[0,0,4]),(8.16,[0,0,4]),(8.28,[-28,0,4]),(8.8,[-28,0,4]),(9.1,[0,0,0],END)); lay(c,'hl_j',(7.9,c.now['hl_j']),(7.98,[30,0,0]),(8.17,[28,0,0]),(8.23,[6,0,0]),(8.45,[10,0,0]),(8.7,[0,0,0],END)); lay(c,'hr_j',(8.2,c.now['hr_j']),(8.6,[0,0,0],END))    # elbows: out of the floor and off his ribs
    lay(c,'tail',(.1,[-20,-62,-62,-32,-100,-30]),(.42,[-36,-58,-90,-18,-60,24]),(.62,[-38,-60,-88,-28,-84,-16],1.0),(1.28,[-30,-60,-78,-24,-128,6]),(1.5,[-28,-60,-74,-30,-104,-22],1.75),(2.02,[-34,-57,-92,-16,-70,34]),(2.24,[-32,-60,-84,-30,-112,-18],2.5),(2.7,[-30,-60,-80,-26,-134,8]),(2.95,[-26,-60,-70,-30,-104,-22]),(3.2,[-28,-58,-80,-20,-128,16]),(3.42,[-22,-60,-62,-30,-104,-16]),(3.72,[14,-56,38,-22,86,12]),(4.0,[16,-58,48,-28,104,-4],4.12),(4.3,[-14,-46,-30,0,0,30]),(4.5,[-34,-50,-80,-20,-90,0]),(4.85,[-30,-50,-70,-20,-70,-20]),(5.06,[-26,-46,-60,-30,-60,-10]),(5.25,[10,-66,-10,-44,-20,-30],7.56),(7.80,[6,-62,-6,4,4,92]),(8.0,[4,-58,-8,18,8,104],8.14),(8.27,[-14,-4,-10,66,14,96]),(8.38,[-2,14,6,74,16,100]),(8.62,[8,-30,20,-8,22,14]),(8.9,[6,-44,14,-46,20,-22]),(10.85,[6,-46,12,-46,16,-24]),(11.15,[2,-48,-10,-50,-30,-26]),(11.55,[6,-46,14,-44,22,-10]),(END,STAND['tail']))
    # ears: back in the bite, folded by the floor, flat in the shake, then up one after the other
    BACK_=[-18,34,0]; UP=[0,0,0]
    lay(c,'ear_l',(.35,BACK_),(.6,UP),(1.7,UP),(2.1,BACK_),(3.2,BACK_),(3.3,[-6,10,0]),(3.5,BACK_),(4.6,BACK_),(4.92,UP),(5.0,[11,1,-22]),(5.034,[-60,-58,35]),(5.2,[-58,-42,34],6.2),(6.367,[-60,-52,31]),(6.40,[26,36,-6]),(6.5,UP),(6.6,[-14,44,0]),(8.1,[-14,44,0]),(8.4,UP),(9.1,UP),(9.42,[-10,48,0]),(9.8,[-10,48,0]),(10.05,UP),(10.84,UP),(10.92,[-6,46,0]),(11.02,UP))
    lay(c,'ear_r',(.35,BACK_),(.6,UP),(1.7,UP),(2.1,BACK_),(3.2,BACK_),(3.3,[-6,10,0]),(3.5,BACK_),(4.6,BACK_),(5.12,UP),(5.2,[-20,4,22]),(5.27,[-33,3,25],5.36),(5.55,UP),(6.36,UP),(6.6,[-14,40,0]),(8.1,[-14,40,0]),(8.45,UP),(9.1,UP),(9.42,[-10,44,0]),(9.95,[-10,44,0]),(10.25,UP),(10.86,UP),(10.94,[-6,42,0]),(11.05,UP))
    HUG=[-5,270,184,-25,15,-1,22]      # the left paw on the toy under his chin, fitted: wrist bent as a cat's, clear of face and breast
    FOLD=[-1,247,238,-98,130,-95,191]          # limp and flat along his breast, the wrist by his chin
    # what holds what
    over=lambda t,u,h,l=46:('w',upon(c,lambda _:(u,0,THICK+h),10,l,0,-4)(t))          # a way point above the toy
    # his feet: the hind ones push, go over loose behind him and are gathered again; the upper foreleg stays limp, the lower one hooks
    def feet():
        limb(c,'hl',(0,4.86,AT_TOY['hl'],(5.08,[50,-170,50,8,50,6,12])),(5.36,7.8,('b',[66,-240,60,4,24,6,10]),(7.98,('w',[24,-126,14,10,40,0,14])),(8.08,('w',[30,-134,14,14,40,0,16])),(8.18,('w',[72,-138,16,18,40,0,18])),(8.25,('w',[166,-131,12,18,40,0,18])),(8.31,('w',[238,-130,11,16,40,0,14])),(8.42,('w',[240,-128,11,14,34,0,8]))),(8.50,8.74,put('hl')+[80,20,0,0,-40,0,0]),(8.93,END+1,low('hl',40)))
        limb(c,'hr',(0,4.90,AT_TOY['hr'],(5.1,[-34,-170,64,-6,50,-4,16])),(5.40,8.20,('b',[-10,-300,120,-4,20,-4,16]),(8.44,[-56,-190,40,-8,30,-4,12])),(8.76,END+1,low('hr',40)))
        limb(c,'fl',(0,3.50,upon(c,lambda t:(HOLD,-20,27),0,24,0,-8),(3.62,('w',[112,235,84,6,34,0,10]))),(3.78,4.2,np.array([122,296,8,4,10,0,0.])),(4.34,4.38,np.array([90,250,8,4,20,0,0.]),(4.55,('w',[50,250,14,4,30,0,8])),(4.64,('w',[30,264,25,4,26,0,8])),(4.72,('w',[30,268,21,4,26,0,9])),(4.82,('w',[34,272,24,4,30,0,12])),(4.90,('w',[10,250,14,4,34,0,12])),(5.02,('w',[10,254,16,4,50,0,14])),(5.12,('w',[14,280,34,6,40,0,16])),(5.2,('w',[40,294,46,8,56,0,16]))),(5.27,6.36,upon(c,lambda t:(-.72+.28*float(ease((t-5.5)/.2)),0,THICK+8),10,52,0,-14),(6.43,('w',[50,292,65,10,48,0,0])),(6.51,('w',[56,292,65,10,48,0,0]))),(6.70,7.30,('b',HUG),(7.53,('w',[96,230,72,12,40,0,14])),(7.61,('w',[168,232,44,12,38,0,14])),(7.67,('w',[172,234,14,14,34,0,10]))),(7.76,8.17,np.array([232,262,8,14,26,0,0.]),(8.26,('w',[234,226,16,14,40,0,14])),(8.33,('w',[220,206,18,12,44,0,16])),(8.41,('w',[208,196,18,8,44,0,16]))),(8.53,END+1,low('fl',6)))
        limb(c,'fr',(0,4.80,AT_TOY['fr']),(5.26,6.08,('b',FOLD),(6.18,FOLD),(6.42,('w',[88,250,98,0,70,0,24])),(6.52,('w',[34,266,98,-8,60,0,18]))),(6.66,6.86,np.array([8,264,9,-10,24,0,0.]),(7.08,('w',[5,212,78,-8,40,0,0]))),(7.28,8.02,np.array([-8,172,8,-8,22,0,0.]),(8.13,('w',[42,166,74,-6,46,0,6]))),(8.26,8.74,np.array([92,184,8,-6,20,0,0.])),(8.98,END+1,low('fr',5)))
    feet()          # once so that his weight settles on the legs as they lie, and again when the mouth has bent him
    o.tugs=[(.12,.7),(1.85,.6),(2.42,1.),(2.62,.7),(2.95,1.1),(3.62,1.2),(4.2,.8),(6.78,1.),(7.02,.8),(7.42,1.),(7.86,1.2),(8.0,.8)]          # short pulls: the toy comes with his mouth
    rolled(c,ROLLS,8.7); settled(c)
    bite(c,lambda t:(-.86+.06*n_(t*5.)+.2*float(ease((t-3.8)/.3)),12*float(ease((t-3.8)/.3)),26-24*float(ease((t-3.85)/.35))) if t<5 else (.78,0,24) if t<7.58 else (.16,0,30),spans((-.3,.42,.2,.18),(1.66,2.14,.22,.12),(2.34,3.2,.16,.1),(3.55,4.62,.13,.16),(6.60,7.52,.14,.12),(7.72,8.1,.14,.16)))
    nose=PchipInterpolator([.5,.78,1.,1.2,1.42],[[-20+OVER,286,54],[-58+OVER,296,42],[-34+OVER,300,36],[4+OVER,300,42],[34+OVER,286,56]]); reach(c,lambda t:MOUTH_,lambda t,s,M:nose(np.clip(t,.5,1.42)),spans((.76,1.24,.24,.24)),NECKY*1.6)          # sniffs round over his own right paw
    off_the_floor(c,spans((4.62,6.45,.12,.12)))
    feet(); clear_floor(c); feet(); loose_wrist(c,'fl',spans((4.75,7.6,.12,.14))); loose_wrist(c,'fr',spans((6.32,8.1,.12,.14))); shake(c,9.10,(.085,82),(.165,-70),(.235,0))
    def face(t,s):          # he chews in the bite, blinks when he lets go, licks his lips and opens wide to be rid of the fluff
        b=max(window(t,-1,.4,.15),window(t,1.7,4.6,.2),window(t,6.55,8.15,.15)); chew=.5+.5*n_(TAU*2.3*t+1.1*n_(TAU*.6*t)); wink=max(window(t,x-.10,x+d,.08) for x,d in ((.52,.10),(1.36,.09),(3.36,.09),(8.62,.10),(9.52,.12),(10.30,.10),(11.62,.10),(11.9,.09)))
        s['lid'][:]=np.clip(max(.55*b+.12*b*chew+.85*window(t,5.35,6.08,.25)+window(t,4.6,5.2,.15),window(t,9.04,9.4,.07),wink),0,1); out=window(t,10.38,10.64,.08); s['jaw'][0]+=b*(10+11*chew)+17*out+38*window(t,10.55,10.86,.09); s['tongue'][:]+=[21*out,-14+34*float(ease((10.6-t)/.2))*1. if out>0 else 0.]
    c.wave(face); c.wave(breathe(7/13.2,1.2)); c.root(8.2,0,0); c.root(9.1,X,F); return c.hold(END)


# ---- down to it ----
_first=[]
def first_of_play():
    """The bout as it really begins: mouth and weight have already moved him out of AT_TOY."""
    if not _first: _first.append({k:v.copy() for k,v in toy_play().states()[0].items()})
    return _first[0]
@clip
def toy_down():
    """Sees it, stretches his nose to it, walks his forepaws forward beside it, lets the breast and then the rump down and has it between his teeth."""
    A=first_of_play(); END=2.7; c=Clip('toy_down',STAND,'toy',tags=['toy']); c.loose=.45; c.aim=9.; v0=[122,355,THICK-4,42,0,0,0,0]
    o=Toy(c,[128,372,THICK-4,36,0,0,0,0]); o.go(1.62,1.8,136,378,None,34); o.go(1.95,2.2,*v0); o.hold(END+1); o.lift=lambda t:float(ease((t-2.25)/.3))
    lay(c,'pel',(.25,STAND['pel']),(.75,[0,-152,272,-6,0,-1]),(1.2,[4+.4*OVER,-146-.4*BACK,250,-12,0,1]),(1.6,[8+.8*OVER,-146-.8*BACK,214,-8,0,1]),(2.0,[13+OVER,-150-BACK,158,3,0,2]),(2.2,[12+OVER,-150-BACK,125,9,0,0]),(2.36,[12+OVER,-150-BACK,130,9.6,0,0]),(END,A['pel']))
    lay(c,'back',(.5,[0,0,0]),(1.3,[-6,-2,0]),(2.1,[-19,-5,0]),(END,A['back'])); lay(c,'chest',(.4,[0,0,0]),(1.2,[-8,3,0]),(1.8,[-6,6,0]),(END,A['chest']))
    lay(c,'melt',(1.9,[0,0]),(END,A['melt'])); lay(c,'neck',(.12,STAND['neck']),(.55,[-26,-8,0],.8),(1.25,[-34,-10,0]),(1.7,[-18,2,0]),(2.1,[2,20,2]),(2.5,A['neck'],END))
    lay(c,'head',(.05,STAND['head']),(.36,[-20,-16,2],.7),(1.2,[-34,-20,-4]),(1.5,[-30,-22,0]),(1.95,[-34,8,0]),(2.4,A['head'],END))
    lay(c,'tail',(.4,STAND['tail']),(.9,[14,-34,26,-30,-10,10]),(1.5,[-6,-30,-20,-40,-50,16]),(2.2,[-18,-58,-50,-34,-84,-22]),(END,A['tail']))
    for p in PAWS: lay(c,p+'_j',(.5,STAND[p+'_j']),(1.6,A[p+'_j'],END))
    lay(c,'ear_l',(.3,[0,0,0]),(1.7,[0,0,0]),(2.4,A['ear_l'])); lay(c,'ear_r',(.3,[0,0,0]),(1.7,[0,0,0]),(2.4,A['ear_r'])); lay(c,'lid',(2.1,[0,0]),(2.45,A['lid'])); lay(c,'jaw',(2.05,[0]),(2.22,[24]),(2.4,A['jaw']))
    mid=lambda p,x,f,l:np.array([x,f,5,STAND[p][3],l,0,0.])
    def feet():
        limb(c,'fr',(0,.52,STAND['fr']),(.80,1.32,mid('fr',-36+.5*OVER,222,62)),(1.60,END+1,AT_TOY['fr']))
        limb(c,'fl',(0,.86,STAND['fl']),(1.12,1.4,mid('fl',42+.5*OVER,226,58),(1.66,('w',[100,290,64,0,40,0,0]))),(1.90,END+1,upon(c,lambda t:(HOLD,-20,27),0,24,0,-8)))
        limb(c,'hl',(0,.62,STAND['hl']),(.92,1.62,mid('hl',62+.5*OVER,-62-.5*BACK,50)),(1.90,END+1,AT_TOY['hl'])); limb(c,'hr',(0,1.08,STAND['hr']),(1.36,1.86,mid('hr',-62+.5*OVER,-66-.5*BACK,44)),(2.10,END+1,AT_TOY['hr']))
    feet()
    clear_floor(c); feet(); return c.hold(END)


# ---- the hook, on the clock of the second film (its time is 0.70 s ahead) ----
@clip
def toy_hook():
    """Stretches low, shoots one paw out and hooks it, waits, drags it in with his head turned away, bites, holds still, lifts and swings it, drops it and noses after it."""
    END=5.0; c=Clip('toy_hook',STAND,'crouch',tags=['toy']); c.loose=.5; c.aim=9.; o=Toy(c,[24,414,THICK-4,75,0,0,0,0])
    o.go(.70,1.08,26,406,None,72); o.go(1.12,1.28,22,392,None,66); o.key(1.40,18,374,None,34,bend=-10); o.key(1.52,-6,376,None,8,bend=-4); o.key(1.66,-12,380,None,-14,bend=0); o.go(1.80,1.98,-26,374,None,-34)
    o.go(3.16,3.32,-34,366,66,-62,pitch=-18,bend=-8); o.key(3.42,-24,346,92,-96,-26,bend=-12); o.key(3.54,2,344,84,-128,-16,bend=-6); o.key(3.66,2,350,THICK+2,-140,0,bend=0); o.key(3.72,0,349,THICK+5,-141); o.key(3.80,0,348,THICK-4,-141); o.hold(END+1)
    lay(c,'pel',(.04,STAND['pel']),(.45,[0,-144,243,-12,0,0]),(.62,[-4,-130,230,-12,0,-4]),(.74,[-8,-114,228,-12,0,-5],1.1),(1.40,[-2,-136,218,-12,0,2]),(1.62,[4,-132,216,-12,0,3]),(1.95,[0,-130,210,-10,0,0]),(2.3,[0,-140,206,-11,0,0],3.14),(3.42,[2,-150,204,-7,0,0]),(3.8,[0,-146,194,-7,0,0]),(4.08,[0,-122,203,-9,0,0],4.28),(4.6,[0,-142,204,-5,0,0]),(END,CROUCH['pel']))
    lay(c,'back',(.1,[0,0,0]),(.6,[-6,0,0]),(1.1,[-8,2,0]),(1.4,[-10,-4,0]),(2.3,[-10,0,0],3.2),(4.06,[-6,0,0],4.24),(4.6,CROUCH['back'])); lay(c,'chest',(.1,[0,0,0]),(.6,[-8,4,4]),(1.1,[-8,4,4]),(1.4,[-10,-4,0]),(2.3,[-12,0,0],3.14),(3.4,[-2,6,0]),(4.06,[-12,2,0],4.22),(4.5,CROUCH['chest']))
    lay(c,'neck',(.02,STAND['neck']),(.4,[-34,0,0]),(.72,[-34,4,0],1.08),(1.28,[-24,-12,0]),(1.7,[-24,-6,0]),(2.05,[-24,-4,0]),(2.3,[-26,0,0],3.14),(3.42,[-4,14,0]),(3.6,[-6,18,0]),(4.04,[-60,4,0],4.40),(END,CROUCH['neck']))
    lay(c,'head',(.02,STAND['head']),(.32,[-26,4,0]),(.72,[-22,8,6],1.08),(1.26,[-34,-30,-14]),(1.44,[-34,-14,-20]),(1.7,[-34,-10,-18]),(1.98,[-32,-20,-8]),(2.3,[-34,10,14]),(2.6,[-32,16,20],3.12),(3.3,[-20,14,8]),(3.44,[-8,26,4]),(3.58,[-10,30,0]),(3.95,[-24,6,0],4.38),(END,CROUCH['head']))
    lay(c,'tail',(.1,STAND['tail']),(.6,[-14,-10,-30,-10,-46,20],1.0),(1.4,[-20,-16,-40,-26,-50,0]),(1.9,[-24,-26,-34,-36,-40,-14]),(2.6,[-10,-40,-26,-40,-44,-6]),(2.75,[-12,-38,-30,-30,-50,18]),(3.0,[-10,-42,-26,-42,-44,-10]),(3.5,[8,-50,20,-50,30,-10]),(4.4,CROUCH['tail'],END))
    for p in PAWS: lay(c,p+'_j',(.3,STAND[p+'_j']),(.8,CROUCH[p+'_j'],END))
    lay(c,'fl_j',(1.5,CROUCH['fl_j']),(1.7,[-28,0,6],1.9),(2.15,CROUCH['fl_j'],END))
    BACK_=[-18,34,0]; UP=[0,0,0]
    for e in ('ear_l','ear_r'): lay(c,e,(1.24,UP),(1.42,BACK_,3.2),(3.45,UP))
    q=lambda x,f,yaw=0,l=57:np.array([x,f,5,yaw,l,0,0.]); touch_=lambda t:(.12,30,THICK-12)
    def feet():        # again after the bite: it bends the chest the paws are carried by
        limb(c,'fr',(0,.14,STAND['fr']),(.40,4.50,q(-54,247,-6),(4.61,('w',[-94,218,30,-4,40,0,4]))),(4.71,END+1,CROUCH['fr']))
        limb(c,'hl',(0,.22,STAND['hl']),(.50,END+1,CROUCH['hl'])); limb(c,'hr',(0,.46,STAND['hr']),(.70+.02,END+1,CROUCH['hr']))
        limb(c,'fl',(0,.33,STAND['fl'],(.49,('w',[63,220,29,0,62,0,8])),(.63,('w',[66,296,62,-4,56,0,6]))),(.74,1.36,upon(c,touch_,-10,40,0,-14),(1.48,('w',[66,334,76,-6,46,0,0])),(1.60,('w',[42,364,70,-10,42,0,-4])),(1.67,('w',[24,379,60,-13,40,0,-8]))),(1.75,1.88,upon(c,lambda t:(0,46,THICK-2),-14,40,0,-10),(2.13,('w',[56,290,46,-2,50,0,2]))),(2.32,4.73,q(50,240,4),(4.83,('w',[98,220,18,4,50,0,2]))),(4.93,END+1,CROUCH['fl']))
    feet()
    bite(c,lambda t:(-.84,4,26),spans((1.50,1.66,.14,.12),(2.32,3.52,.2,.08)))
    feet(); clear_floor(c); feet()
    def face(t,s): b=max(window(t,1.42,1.72,.1),window(t,2.2,3.56,.1)); s['jaw'][0]+=18*b; s['lid'][:]=np.clip(.6*window(t,2.4,3.1,.2),0,1)
    c.wave(face); c.wave(breathe(3/5.,1.)); return c.hold(END)
