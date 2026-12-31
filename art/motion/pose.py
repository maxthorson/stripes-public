"""Any posture, solved from a few readable controls.

A state is a dict of small vectors. `solve` turns it into one matrix per bone,
each a delta from the standing rest, exactly as rig.walk does. Bones only turn:
paws are targets, the legs bend to meet them, and nothing changes length.

Angles are degrees. pitch + is nose up, side + is to his left, roll + lays him
on his left side. Positions are mm: x to his left, f forward, z up.
    pel   x f z pitch side roll       where the pelvis is
    back  chest  neck  pitch side roll    bend shared along each stretch of spine
    ground  how much the floor carries his rear and his front, and the gap left under each
    head  pitch side roll             gaze; headw 1 = level with the world, 0 = with the chest
    tail  side,rise at root, middle, tip      0,0 is straight back and level
    PAW   x f z yaw lift roll toe     toe tip, then metapodial steepness, toe curl
    PAW_b the same in the trunk's frame, PAW_h in the head's; PAW_w = how much of each
    PAW_j joint turn (knee: + is out, elbow: - is out, but it is always kept back against the ribs, see beside), blade pitch, blade rise
"""
import sys; from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'art/motion'))
import rig; from rig import rot,between,REST,SP,TAIL,LEG,BONES,MUSCLES,SPINE_NAMES,HEAD
from skeleton import *
D=np.radians; PAWS={'hl':'hind_l','hr':'hind_r','fl':'fore_l','fr':'fore_r'}; STEEP={'h':72.,'f':80.}
HEADPIVOT=HEAD+[0,-45,-12]
LIGHT=dict(np.load(ROOT/'build/motion/light.npz')); EARS={'ear_l':LIGHT['ear_root'][0],'ear_r':LIGHT['ear_root'][1]}
JAW=HEAD+np.array([0,14.,-14.]); TONGUE=HEAD+np.array([0,30.,-16.])
EYE={'lid_l':HEAD+np.array([21.4,25.6,1.]),'lid_r':HEAD+np.array([-21.4,25.6,1.])}
EXTRA=['ear_l','ear_r','jaw','tongue','lid_l','lid_r']; NAMES=rig.NAMES+EXTRA


def turn(p,s,r): return rot(2,-D(s))@rot(0,D(p))@rot(1,D(r))


def slerp(A,B,t):
    if t<=0: return A
    if t>=1: return B
    return A@power(A.T@B,t)


def vec(R):
    c=np.clip((np.trace(R)-1)/2,-1,1); a=np.arccos(c); w=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]); n=np.linalg.norm(w); return w/n*a if n>1e-9 else np.zeros(3)


def expm(w):
    a=np.linalg.norm(w)
    if a<1e-9: return np.eye(3)
    k=w/a; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K


def power(R,t): return expm(vec(R)*t)


def frame(d,m):
    d=d/np.linalg.norm(d); m=m-(m@d)*d; m=m/np.linalg.norm(m); return np.c_[d,m,np.cross(d,m)]


def two(a,c,l1,l2,pole,low=None,out=None,least=23.):
    """Two bones from a to c; the middle joint leans toward pole, and swings outward rather than sink below `low`."""
    v=c-a; r=np.linalg.norm(v); q=np.clip(r,np.sqrt(l1*l1+l2*l2-2*l1*l2*np.cos(D(least))),(l1+l2)*.9985); u=v/r; n=pole-(pole@u)*u; n=n/np.linalg.norm(n); k=(l1*l1-l2*l2+q*q)/(2*q); h=np.sqrt(max(l1*l1-k*k,0))
    if low is not None:
        # Only while he is upright and the elbow really points down; otherwise turning it cannot lift it.
        m=a+u*k; b=np.cross(u,n); b=b*(1 if b@out>=0 else -1); top=np.hypot(n[2],b[2]); z=m[2]+h*n[2]; need=low+soft_up(z-low); e=lambda x:x*x*(3-2*x)
        w=e(np.clip((top-.35)/.4,0,1))*e(np.clip((-n[2]/(top+1e-9)-.3)/.45,0,1))*e(np.clip((.62-abs(out[2]))/.35,0,1))
        if need>z+1e-3 and w>0: f0=np.arctan2(b[2],n[2])%(2*np.pi); g=np.arccos(np.clip((need-m[2])/(h*top+1e-9),-1,1)); x=(np.array([f0-g,f0+g])+np.pi)%(2*np.pi)-np.pi; w*=x[np.abs(x).argmin()]; w=np.clip(w,-.8,.8); n=n*np.cos(w)+b*np.sin(w)      # the smaller of the two turns that lift it
    return a+u*k+n*h,a+u*q,np.cross(u,n),r-q


SWIVEL=D(np.linspace(-65,65,41)); ELBOW_OUT,WALL,WALLK,UPLO,UPW=88.,60.,9.,0.,.9      # mm from his middle: the elbow's outer bound, the side of his ribs it lies on, how firm that is; as he tips from UPLO+UPW of upright down to UPLO he comes to lie on his side and the rule lets go
def beside(B,a,c,l1,l2,pole,sg,low):
    """Turn the elbow about the line from shoulder to wrist until it lies back against his ribs, under his coat, and off the floor.
    An elbow that stands away from the chest looks like a person's. Every turn is weighed, so the choice never jumps."""
    v=c-a; r=np.linalg.norm(v); u=v/r; q=min(max(r,1.),(l1+l2)*.9985); k=(l1*l1-l2*l2+q*q)/(2*q); h=np.sqrt(max(l1*l1-k*k,0)); n=pole-(pole@u)*u; n/=np.linalg.norm(n); m=np.cross(u,n)
    N=n*np.cos(SWIVEL)[:,None]+m*np.sin(SWIVEL)[:,None]; e=a+u*k+N*h; x=(e-a)@B[:,0]*sg+43.; wide=(c-a)@B[:,0]*sg+43.
    lim=ELBOW_OUT+.45*soft_up(wide-70.,8.); up=float(np.clip(B[2,2],0,1)); hang=float(np.clip(.5-u@B[:,2],0,1)); rise,fore=h*(N@B[:,2]),h*(N@B[:,1])      # an elbow points back and down, never up past the shoulder
    cost=(SWIVEL/D(50.))**2+(soft_up(x-lim,3.)/9.)**2+(soft_up(WALL-x,3.)/WALLK)**2+max(up,.5)*(soft_up(low-e[:,2],3.)/7.)**2+hang*((soft_up(rise-4.,3.)/11.)**2+(soft_up(fore-12.,3.)/16.)**2)
    w=np.exp(-(cost-cost.min())); t=np.arctan2((w*np.sin(SWIVEL)).sum(),(w*np.cos(SWIVEL)).sum()); q=np.clip((B[2,2]-UPLO)/UPW,0,1); t*=q*q*(3-2*q); return n*np.cos(t)+m*np.sin(t)


def soft_up(x,k=3.):
    """max(x,0) with a rounded corner."""
    return k*np.logaddexp(0,x/k)


def soft(r,L,a=.93,b=.972):
    """Ease into full stretch: past a*L the reach is only followed part way, never beyond b*L."""
    x=r/L; return r if x<a else L*(a+(b-a)*(1-np.exp(-(x-a)/(b-a))))


REF={}
for p,n in PAWS.items():
    J=REST[n]; a,b,c=(J[0],J[1],J[2]) if p[0]=='h' else (J[1],J[2],J[3]); u=(c-a)/np.linalg.norm(c-a); m=b-a-((b-a)@u)*u; m/=np.linalg.norm(m)
    REF[p]=dict(J=J,u=u,m=m,n=np.cross(u,m),l1=np.linalg.norm(b-a),l2=np.linalg.norm(c-b))
SPLIT=[('back',.34),('back',.36),('back',.30),('chest',.5),('chest',.5),('neck',.36),('neck',.34)]    # joint before lumbar1 ... neck2


def zero():
    s=dict(pel=[*SP[0],0,0,0],back=[0,0,0],chest=[0,0,0],neck=[0,0,0],head=[0,0,0],headw=[1.],tail=[0,-14,0,-55,0,0],fix=[0.]*54,soft=[0.]*6,spread=[0.,0.],ear_l=[0.,0,0],ear_r=[0.,0,0],jaw=[0.],tongue=[0.,0],lid=[0.,0.],ground=[0.,0.,0.,0.],melt=[0.,0.])
    for p,n in PAWS.items():
        e=REST[n][-1]; s[p]=[*e,0,STEEP[p[0]],0,0]; s[p+'_b']=[*e,0,STEEP[p[0]],0,0]; s[p+'_h']=[*e,0,STEEP[p[0]],0,0]; s[p+'_w']=[0.,0.]; s[p+'_j']=[0.,0,0]; s[p+'_t']=[0.,0,0]
    return {k:np.array(v,float) for k,v in s.items()}


def paw_frame(p,v): return turn(0,v[3],0)@rot(1,D(v[5]))@rot(0,D(STEEP[p[0]]-v[4])),turn(0,v[3],0)@rot(1,D(v[5]))@rot(0,-D(v[6]))


TAILREST=np.array([34.,32,30,28,27,26,24,22,19]); TAILBEND=70.      # height of the tail's core when it lies on the floor; radius of the bend that lays it down
LEDGE=None          # (f of the edge, floor height before it, floor height past it) while a clip crosses one
def floor_at(f):
    """Height of the floor at f. The corner is ramped over 25 mm on its low side."""
    if LEDGE is None: return 0.
    e,a,b=LEDGE; u=np.clip((f-e+(25 if b>a else 0))/25,0,1); return a+(b-a)*u


MELT=dict(pelvis=.9,lumbar1=1.,lumbar2=1.,thorax1=1.,thorax2=.95,withers=.6,neck1=.25)      # how much of the melt each part of the trunk takes
SPREAD=.45          # what is pressed out of the height comes out at the sides, in part
class Pose(dict):
    """Bone matrices. melt: how his trunk is pressed flat by its own weight, per bone, in the bone's own axes."""
    melt=None
def melted(M):
    """The matrices his skin follows: the solved ones, with the trunk pressed flat and drawn out where he lies relaxed.
    Bones, reaches and contacts are worked out on the unpressed ones, whose axes are true turns."""
    if not getattr(M,'melt',None): return M
    o=dict(M); a,long=M.melt
    for n,k in MELT.items():
        up=M[n][2,:3]**2; g=1-a*k*up+SPREAD*a*k*(1-up); g[1]=1+long*(n not in ('withers','neck1')); i=SPINE_NAMES.index(n); c=SP[i]-[0,0,95 if n!='neck1' else 40]; S=np.eye(4); S[:3,:3]=np.diag(g); S[:3,3]=c-g*c; o[n]=M[n]@S
        for m in ('belly','chest'):
            if MUSCLES[m][0]==n: o[m]=o[n]@np.linalg.inv(M[n])@M[m]
    return o


import limits
LIMITS=True
AXES={p:np.array([limits.along(REF[p]['J'][k+1]-REF[p]['J'][k]) for k in range(4 if p[0]=='h' else 5)]) for p in PAWS}
def solve(s,info=None):
    M=Pose(); melt=s.get('melt'); long=0. if melt is None else float(melt[1])
    if melt is not None and abs(melt).max()>1e-6: M.melt=(float(melt[0]),long)
    put=lambda n,R,a,b:M.__setitem__(n,rig.move(R,a,b)); at=lambda n,p:(M[n]@np.r_[p,1])[:3]
    R=turn(*s['pel'][3:]); P=s['pel'][:3].copy(); Rs=[R]
    for g,w in SPLIT: Rs.append(Rs[-1]@turn(*(s[g]*w)))
    H=turn(*s['head']); H=slerp(Rs[5]@H,turn(0,0,0)@H,s['headw'][0])
    # The neck shares the way from the chest to the gaze, on top of its own bend.
    A=Rs[5].T@H; base=turn(*(s['neck'])); rest=base.T@A
    Rs[6]=Rs[5]@turn(*(s['neck']*.5))@power(rest,.22); Rs[7]=Rs[5]@base@power(rest,.55); Rs.append(H)
    T=[]; q=Rs[0]
    for i in range(TAIL_BONES):
        u=i/(TAIL_BONES-1); a=np.interp(u,[0,.5,1],s['tail'][[0,2,4]]); e=np.interp(u,[0,.5,1],s['tail'][[1,3,5]]); T.append((D(a),D(e)))
    fix=s['fix'].reshape(18,3)          # small extra turns per bone, used by the gaits
    if fix.any(): Rs=[r@expm(fix[i]) for i,r in enumerate(Rs)]
    for i,n in enumerate(SPINE_NAMES): put(n,Rs[i],SP[i],P); P=P+Rs[i]@(SP[i+1]-SP[i])*(1+long*(i<5))
    put('head',Rs[8],HEADPIVOT,at('neck2',HEADPIVOT))
    loose=info=='trunk' or isinstance(info,dict) and 'loose' in info; info=None if info=='trunk' else info      # for his weight on the floor the lower legs do not count, so their stops need not be found
    if info=='spine': return M          # just the trunk and head, for reaching with the mouth
    # Tail: directions in the pelvis' heading, carried on without twist, kept off the floor.
    yaw=turn(0,s['pel'][4],0); q=at('pelvis',TAIL[0]); R=Rs[0]; sit=11*np.clip((R[2,1]-.3)/.5,0,1)      # upright, its thick root rolls under him
    over_=4.5*(1-R[2,2])*(1-sit/11)      # on his side or back it lies flatter
    for i,(a,e) in enumerate(T):
        d=yaw@np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]); d0=TAIL[i+1]-TAIL[i]; L=np.linalg.norm(d0); low=TAILREST[i]-over_+(sit if i<4 else 0)+floor_at((q+L*d)[1])
        # It comes down in a curve and lies along the floor, never through it.
        z=max((low-q[2])/L,-np.sin(np.arccos(np.clip(1-max(q[2]-low,0)/TAILBEND,0,1))))
        if d[2]<z: z=np.clip(z,-.98,.98); h=np.hypot(d[0],d[1]); d=np.array([*(d[:2]/max(h,1e-6)*np.sqrt(1-z*z)),z])
        R=between(R@d0,d)@R
        Q=R@expm(fix[9+i]) if fix.any() else R
        put(f'tail{i+1}',Q,TAIL[i],q); q=q+Q@d0
    over={}; auto={}
    for p,n in PAWS.items():
        ref=REF[p]; J=ref['J']; hind=p[0]=='h'; side=n[-1]; sg=1 if side=='l' else -1; host='pelvis' if hind else 'withers'; names=[f'{b}_{side}' for b in LEG[n[:4]]]
        F,Tt=paw_frame(p,s[p]); e=s[p][:3]
        for sp,w,h in (('_b',s[p+'_w'][0],host),('_h',s[p+'_w'][1],'head')):
            if w>0: v=s[p+sp]; f,t=paw_frame(p,v); B=M[h][:3,:3]; e=e+(at(h,v[:3])-e)*w; F=slerp(F,B@f,w); Tt=slerp(Tt,B@t,w)
        ball=e-Tt@(J[-1]-J[-2]); wrist=ball-F@(J[-2]-J[-3])
        free=max(s[p+'_w'].max(),0)
        if free>0: up=soft_up(max(floor_at(e[1])-e[2]+11,floor_at(ball[1])-ball[2]+11,floor_at(wrist[1])-wrist[2]+13),2.)*min(1,free*12); e=e+[0,0,up]; ball=ball+[0,0,up]; wrist=wrist+[0,0,up]      # a paw in the air stays above the floor
        B=M[host][:3,:3]; out,bp,br=s[p+'_j']
        if hind:
            # A leg near full stretch lifts its heel instead of locking the knee.
            a=at(host,J[0]); axis=F@np.array([1.,0,0]); turned=0.
            for _ in range(5):
                r=np.linalg.norm(wrist-a); need=r-soft(r,ref['l1']+ref['l2'])
                if need<.02: break
                g=np.cross(axis,wrist-ball)@(wrist-a)/r
                help_=np.clip((-g-4)/20,0,1)      # with the heel right above the toes, lifting it more brings it no nearer the hip
                d=np.clip(need/min(g,-18.)*help_,-.3-turned,0); turned+=d; F=expm(axis*d)@F; wrist=ball-F@(J[-2]-J[-3])
        else:
            local=np.linalg.inv(M[host])@np.r_[wrist,1]; c0=J[0]+(J[1]-J[0])*.45; v=local[:3]-c0; v0=J[3]-c0
            a1=np.degrees(np.arctan2(v[1],-v[2] if v[2]<-30 else 30)-np.arctan2(v0[1],-v0[2])); lat=np.degrees(np.arctan2(v[0]*sg,max(-v[2],60.))-np.arctan2(v0[0]*sg,-v0[2]))
            b=34*np.tanh(.62*a1/34)+bp; squeeze=max(0,np.linalg.norm(v0)-np.linalg.norm(v)); rise=22*np.tanh(squeeze/130)+br; tilt=9*np.tanh(.35*lat/9)
            auto[p]=(b-bp,rise-br); G=rot(1,-D(tilt)*sg)@rot(0,D(b)); shift=np.array([0,.62*b-.0*rise,rise-.28*max(b,0)]); RB=B@G; top=at(host,c0+shift)+RB@(J[0]-c0); a=top+RB@(J[1]-J[0]); r=np.linalg.norm(wrist-a); top=top+(wrist-a)/r*min(r-soft(r,ref['l1']+ref['l2']),34.); put(names[0],RB,J[0],top); a=top+RB@(J[1]-J[0]); wrist0=J[3]
        r=np.linalg.norm(wrist-a); wrist=wrist+(a-wrist)/r*max(r-soft(r,ref['l1']+ref['l2']),0)      # at full stretch the paw leaves the floor; the joint never locks
        L=ref; u=B.T@(wrist-a); u/=np.linalg.norm(u); pole=B@(expm(u*D(out)*sg)@between(L['u'],u)@L['m'])
        if not hind: pole=beside(B,a,wrist,L['l1'],L['l2'],pole,sg,floor_at((a[1]+wrist[1])/2)+24.)
        if p+'_p' in s: pole=B@s[p+'_p']      # steady.py has settled which way this joint points
        mid,end,nn,o=two(a,wrist,L['l1'],L['l2'],pole,floor_at((a[1]+wrist[1])/2)+18. if hind and p+'_p' not in s else None,B@np.array([sg,0,0.]),25. if hind else 23.); over[p]=o
        if info is not None and 'poles' in info: d=wrist-a; d/=np.linalg.norm(d); d=(mid-a)-((mid-a)@d)*d; info['poles'][p]=B.T@d/(np.linalg.norm(d)+1e-9)
        if hind and free>0:          # a hock folds only so far
            v=included(mid,end,end+F@(J[-2]-J[-3])); d=soft_up(19.-v,1.5)*min(1,free*4)
            if d>.05: m_=np.cross(mid-end,F@(J[-2]-J[-3])); m_/=np.linalg.norm(m_)+1e-9; Q=expm(m_*D(d)); F=Q@F; Tt=Q@Tt
        if not hind and s[p][4]>90 and free<1:      # and a wrist folded under him
            v=included(mid,end,end+F@(J[-2]-J[-3])); d=soft_up(23.-v,1.5)*min(1,(s[p][4]-90)/30)*(1-free)
            if d>.05: m_=np.cross(mid-end,F@(J[-2]-J[-3])); m_/=np.linalg.norm(m_)+1e-9; Q=expm(m_*D(d)); F=Q@F; Tt=Q@Tt
        i=0 if hind else 1; ja,jb,jc=J[i],J[i+1],J[i+2]
        R1=frame(mid-a,nn)@frame(jb-ja,L['n']).T; R2=frame(end-mid,nn)@frame(jc-jb,L['n']).T
        b2=end+F@(J[-2]-J[-3])
        # No joint goes past its stop: beyond it he looks for another way to the same place, and if there is none the paw falls short.
        if LIMITS and not loose:
            fixed_=s.get(p+'_a')      # calm.py has settled the angles
            QK=AXES[p]; kind='h' if hind else 'f'; Rp=[B,R1,R2,F,Tt] if hind else [B,RB,R1,R2,F,Tt]; A_=limits.angles(np.swapaxes(np.array(Rp[:-1]),1,2)@np.array(Rp[1:]),QK,sg); worst=limits.over(A_,kind); hub=a if hind else a-RB@(J[1]-c0)      # the blade turns about its own middle
            if fixed_ is not None: hub=at(host,fixed_[-1]); fixed_=fixed_[:-1]
            hang=(np.linalg.inv(M[host])@np.r_[hub,1])[:3]
            if worst>.05 or fixed_ is not None:
                tip=b2+Tt@(J[-1]-J[-2]); want=np.array(([] if hind else [a])+[mid,end,b2,tip]); K=J if hind else [c0,*J[1:]]
                A_=fixed_ if fixed_ is not None else limits.fit(B,hub,K,QK,sg,A_,want,kind,np.array([min(floor_at(mid[1])+16.,mid[2]),min(floor_at(end[1])+11.,end[2])])); T_,E_=limits.chain(B,hub,K,QK,sg,A_)
                if fixed_ is not None:      # on the way across, the paw stays above the floor
                    low=np.array([min(floor_at(x[1])+g,z) for x,g,z in zip(E_[-3:],(13.,10.,9.),(end[2],b2[2],tip[2]))]); d=low-E_[-3:,2]
                    if d.max()>.3: up=E_.copy(); up[-3:,2]=np.maximum(up[-3:,2],low); up[-3:,2]+=.3*max(d.max(),0); A_=limits.fit(B,hub,K,QK,sg,A_,up,kind,np.array([-1e3,-1e3])); T_,E_=limits.chain(B,hub,K,QK,sg,A_)
                R1,R2,F,Tt=T_[-4:]; mid,end,b2=E_[-4:-1]
                if not hind: a=E_[0]; put(names[0],T_[0],J[0],hub+T_[0]@(J[0]-c0))
                gone=float(np.linalg.norm(E_[-1]-tip)); over[p]=max(over[p],gone)
                if info is not None and fixed_ is None: info.setdefault('missed',{})[p]=(worst,gone)
            if info is not None: info.setdefault('angles',{})[p]=np.vstack([A_,hang])      # and where the leg hangs from, mm
        put(names[i],R1,ja,a); put(names[i+1],R2,jb,mid); put(names[i+2],F,jc,end); put(names[i+3],Tt,J[-2],b2)
        k=included(a,mid,end); m2=included(mid,end,b2)
        if hind: fill={'quad':-.00064*(rig.KNEE-k),'ham':.0022*(rig.KNEE-k),'calf':.0024*(m2-rig.ANKLE)}
        else: fill={'triceps':.0016*(k-rig.ELBOW),'bicep':.0026*(rig.ELBOW-k)}
        for (m,x),t in zip(fill.items(),s[p+'_t']):
            o_,c,_=MUSCLES[f'{m}_{side}']; S=np.eye(4); g=1+np.clip(x+t,-.12,.18); S[:3,:3]*=g; S[:3,3]=c*(1-g); M[f'{m}_{side}']=M[o_]@S
    for j,n in enumerate(('belly','chest')):         # they hang, lag, and spread sideways and forward when he lies on them
        T_=np.eye(4); T_[:3,3]=s['soft'][3*j:3*j+3]; o_,c,_=MUSCLES[n]; w=s['spread'][j]; S=np.diag([1+w,1+.6*w,1-.25*w,1.]); S[:3,3]=c*(1-np.diag(S)[:3]); M[n]=T_@M[o_]@S
    # Face parts ride on the head.
    h=M['head']
    for n,c in EARS.items(): sg=1 if n=='ear_l' else -1; p,y,r=s[n]; M[n]=h@rig.move(rot(2,-D(y)*sg)@rot(1,D(r)*sg)@rot(0,D(p)),c,c)
    M['jaw']=h@rig.move(rot(0,-D(s['jaw'][0])),JAW,JAW); M['tongue']=M['jaw']@rig.move(rot(0,-D(s['tongue'][1])),TONGUE,TONGUE+[0,s['tongue'][0],0])
    for i,n in enumerate(EYE): M[n]=h@rig.move(rot(0,-D(s['lid'][i])),EYE[n],EYE[n])
    if info is not None: info.update(over=over,auto=auto)
    return M


def matrices(M): M=melted(M); return np.array([M[n] for n in NAMES])


# Skin points for resting him on the floor and for checks.
_t=(LIGHT['part']==0); _legs=[i for i,n in enumerate(rig.NAMES) if n.split('_')[0] in('shin','foot','toes','forearm','hand','fingers','calf','bicep') or n.startswith('tail')]
TP=LIGHT['points'][_t][::3]; TW=LIGHT['weights'][_t][::3]; _k=TW[:,_legs].sum(1)<.05; TP=TP[_k]; TW=TW[_k]; _f=TP[:,1]; REAR=_f<-10; FRONT=_f>30


def skin(M,p=TP,W=TW): M=melted(M); return rig.skin(p,W,np.array([M[n] for n in rig.NAMES]))


SINK=np.array([-2.,-2.])
def rest_on_floor(s,n=4):
    """Lower or lift the trunk until its lowest skin just meets the floor."""
    g=s['ground']
    if g[0]<=0 and g[1]<=0: return s
    s={k:v.copy() for k,v in s.items()}
    for _ in range(n):
        z=skin(solve(s,'trunk'))[:,2]; r=(g[2]-z[REAR].min())*min(g[0],1); f=(g[3]-z[FRONT].min())*min(g[1],1)
        if g[0]>0: s['pel'][2]+=r
        if g[1]>0: s['pel'][3]+=np.degrees(np.arctan((f-(r if g[0]>0 else 0))/260.))*.9
    return s


def walking(t):
    """His walk at phase t. See stride.py."""
    from stride import WALK
    return WALK(t)


if __name__=='__main__':
    I=solve(zero()); print('rest differs from identity by',{n:float(abs(I[n]-np.eye(4)).max().round(3)) for n in NAMES if abs(I[n]-np.eye(4)).max()>.002})
