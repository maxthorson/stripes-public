"""Trot and run as states. Footfalls and silhouettes follow Muybridge's plate 718
(a cat trotting, then breaking into a gallop; public domain).

Phase 0 is the left hind paw landing, as in the walk, so gaits can blend by phase.
"""
from pose import *; from scipy.interpolate import PchipInterpolator
import gait as G
from stride import CAT
TOE_H=[(0,2),(.08,0),(.36,0),(.55,8),(.66,24),(.735,46),(.80,62),(.88,24),(.96,-4)]; FOOT_H=[(0,50),(.10,48),(.28,56),(.45,68),(.60,82),(.735,98),(.80,96),(.88,68),(.96,50)]      # a stalk
TOE_F=[(0,2),(.07,0),(.40,0),(.55,14),(.63,38),(.70,72),(.77,110),(.85,80),(.94,14)]; HAND_F=[(0,64),(.08,66),(.30,80),(.50,98),(.62,116),(.70,138),(.77,168),(.85,138),(.94,72)]
# Paws roll and trail as in the measured walk (stride.CAT): the toes hang behind the hand and the heel peels early.
pick=lambda col,k:[(p,v*k) for p,v in zip(CAT[:,0],CAT[:,col])]
CAT_H,CAT_F=(pick(1,1.),pick(2,.92),.77),(pick(3,.97),pick(4,.94),.76)
KICK=[(0,46),(.10,48),(.28,60),(.45,76),(.60,96),(.735,116),(.79,124),(.85,100),(.92,68),(.97,52)]; KICK_T=[(0,3),(.08,0),(.36,0),(.55,9),(.66,28),(.735,52),(.80,68),(.88,40),(.95,13)]      # after the push the hind feet trail, soles up
FLY=[(0,48),(.08,52),(.30,76),(.50,98),(.62,114),(.70,128),(.77,144),(.85,120),(.94,62)]; FLY_T=[(0,2),(.07,0),(.40,0),(.55,10),(.63,28),(.70,56),(.77,112),(.85,106),(.94,34)]


class Gait:
    def __init__(g,stride,cycle,duty,phase,front,lift,trunk,x=(24,22),foot=(FOOT_H,TOE_H,.735),hand=(HAND_F,TOE_F,.70),elbow=((0.,0.),),swing=0.,ahead={},trail=.62):
        g.trail=trail; g.stride=stride; g.cycle=cycle; g.duty=duty; g.phase=phase; g.front=front; g.lift=lift; g.trunk=trunk; g.x=x; g.swing=swing; g.ahead=ahead; e=np.array([(u+k,a) for k in (-1,0,1) for u,a in elbow],float); g.elbow=PchipInterpolator(*e.T)
        g.c={'h':tuple(G.loop(x,foot[2],duty[0]) for x in foot[:2]),'f':tuple(G.loop(x,hand[2],duty[1]) for x in hand[:2])}
    def tip(g,p,k):
        d=g.duty[k]; front=g.front[k]; back=front-g.stride*d
        if p<d: return front-g.stride*p,0.
        u=(p-d)/(1-d); m=-g.stride*(1-d); x=G.hermite(u,back,front,m*(g.trail if k==0 else .62),m*.34); return x,g.lift[k]*np.sin(np.pi*u**(.80 if k==0 else .86))**1.9
    def __call__(g,t):
        s=zero(); g.trunk(s,2*np.pi*t)
        for p in PAWS:
            k=0 if p[0]=='h' else 1; u=(t-g.phase[p])%1; x,z=g.tip(u,k); base=HIP[1] if k==0 else 146.; sg=1 if p[1]=='l' else -1
            toe=float(g.c[p[0]][1](u)); s[p]=np.array([sg*g.x[k],base+g.ahead.get(p,0.)+x,5+z+5*np.clip(toe/70,0,1),0,g.c[p[0]][0](u),0,toe])     # the bent toes stay clear of the floor
            if k:       # close along the ribs: out only while the forearm passes them, and the paw swings a little wide instead
                s[p+'_j'][0]=float(g.elbow(u)); d=g.duty[k]; s[p][0]+=sg*g.swing*np.sin(np.pi*np.clip((u-d)/(1-d),0,1))**2
        return s


def trot_trunk(s,w):
    c,n=np.cos,np.sin
    s['pel'][:]=[3*n(w),-158+3*c(2*w-1.),270+8.5*c(2*w+.5),-1+2.2*n(2*w+.2),-6*c(w-.2),3.5*n(w-.6)]; s['back'][:]=[-3+2.5*n(2*w+.6),5*c(w-.35),-3.5*n(w-.9)]; s['chest'][:]=[1.2*n(2*w+1.2),4*c(w-.6),-2*n(w-1.3)]
    s['neck'][:]=[-14+2.2*c(2*w-.7),0,0]; s['head'][:]=[-4+1.6*n(2*w+.8),0,1.*n(w-1.5)]; s['tail'][:]=[2*c(w-.9),-10+4*n(2*w-.6),4*c(w-1.9),-28+7*n(2*w-1.5),12*c(w-2.8),-6+10*n(2*w-2.4)]
    s['soft'][:]=[3.5*n(w-1.),4*n(2*w),-6*c(2*w-.5),1.2*n(w-1.),1.6*n(2*w),-2.5*c(2*w-.3)]


def run_trunk(s,w):
    """A gallop is made in the loins: the pelvis swings far under him and back, the chest and the head stay nearly level (Schilling and
    Hackert 2006: bend grows toward the tail, most folded just before the hind paws land, longest just after they leave)."""
    c,n=np.cos,np.sin; f=c(w+.55)+.12*c(2*w+.4); g=c(w+.10)+.10*c(2*w)          # +1 gathered, -1 stretched out; the chest answers the loins a little late
    s['pel'][:]=[3*n(w),-150+20*f,265-9*c(w-1.1),5+22*f,3.7*n(w),4.2*n(w-.5)]; s['back'][:]=[-12-35*f,-4.2*n(w-.2),-3.5*n(w-.3)]; s['chest'][:]=[1-8*g,-2.5*n(w-.5),-2*n(w-.7)]
    s['neck'][:]=[-11+10*c(w+.35),.8*n(w-.4),0]; s['head'][:]=[-6+2.5*n(w-.4),0,1.2*n(w-1.)]; s['tail'][:]=[4*n(w-.6),-5+11*n(w-.6),8*n(w-1.5),-10+20*n(w-1.5),14*n(w-2.4),-4+29*n(w-2.5)]
    s['soft'][:]=[2.5*n(w-.3),8.5*n(w+.1),-10*c(w-1.3),1.5*n(w-.2),3.2*n(w-.2),-4.5*c(w-1.)]

TROT=Gait(500.,.50,(.44,.44),dict(hl=0.,fr=.03,hr=.49,fl=.53),(104,92),(24.,21.),trot_trunk,x=(23,21),foot=CAT_H,hand=CAT_F,elbow=((.05,0),(.20,-6),(.30,-15),(.40,-26),(.50,-26),(.60,-33),(.65,-26),(.70,-11),(.76,0),(.85,0)),swing=9.,ahead=dict(fl=4.,fr=-4.,hr=-4.))
RUN=Gait(860.,.38,(.27,.25),dict(hl=0.,hr=.10,fl=.44,fr=.57),(116,120),(64.,56.),run_trunk,trail=.84,x=(28,20),foot=(KICK,KICK_T,.735),hand=(FLY,FLY_T,.70),elbow=((.05,0),(.15,-4),(.25,-10),(.33,-8),(.41,6),(.50,9),(.57,5),(.75,6),(.85,2)),ahead=dict(fl=12.,fr=-8.,hr=0.))



KNOT=np.array([.02,.14,.26,.38,.48,.56,.64,.72,.80,.90]); WAY=np.array([.36,.44,.52,.60,.68,.76,.86])
class Past:
    """A gait whose forelegs swing past his belly, not through it. The numbers were searched with clear.py.

    v: paw width, extra swing, lift, reach (mm), chest pitch, trunk up, then elbow turn at KNOT; way: paw forward, up and hand pitch at WAY.
    """
    def __init__(o,g,v,way=None):
        o.g=g; o.v=v=np.asarray(v,float); o.w=np.zeros(21) if way is None else np.asarray(way,float); x=np.r_[KNOT-1,KNOT,KNOT+1]; o.turn=PchipInterpolator(x,np.r_[v[6:16],v[6:16],v[6:16]]); w=o.w
        o.path=PchipInterpolator(np.r_[0,.28,WAY,.95,1],np.r_[np.zeros((2,3)),w.reshape(3,7).T,np.zeros((2,3))])
        for k in ('stride','cycle','duty','phase','front','lift','x','ahead'): setattr(o,k,getattr(g,k))
    def __call__(o,t):
        s=o.g(t); v=o.v; s['chest'][0]+=v[4]; s['pel'][2]+=v[5]; s['neck'][0]-=v[4]
        for p,sg in (('fl',1),('fr',-1)):
            u=(t-o.phase[p])%1; d=o.duty[1]; q=np.sin(np.pi*np.clip((u-d)/(1-d),0,1)); a=o.path(u); s[p][0]+=sg*(v[0]+v[1]*q*q); s[p][1]+=v[3]+a[0]; s[p][2]+=v[2]*q**1.9+a[1]; s[p][4]+=a[2]; s[p+'_j'][0]+=float(o.turn(u))
        return s
TROT=Past(TROT,[-2.0,1.7,-13.9,2.3,.7,-2.2,-3.1,1.5,-2.2,-.5,3.4,1.6,4.6,1.7,2.9,1.0]); RUN=Past(RUN,[4.6,6.6,1.0,-.4,-2.0,9.9,.6,-5.0,-7.0,0,-.2,1.6,1.7,-1.1,3.1,2.7])


class Again:
    """The same gallop, not quite: another reach, lift and flex of the back in between, nothing at phase 0 and at the two exits.

    A paw may land `early` (share of the cycle) on the very spot it would have had, so the footprints stay in step.
    """
    def __init__(g,of,at,early,lift,flex,sway):
        g.of=of; g.at=at; g.early=early; g.lift=lift; g.flex=flex; g.sway=sway
        for k in ('stride','cycle','duty','phase','front','x','ahead'): setattr(g,k,getattr(of,k))
        S=[of(i/48) for i in range(48)]; g.mean={k:np.mean([s[k] for s in S],0) for k in ('pel','back','chest','neck','head','tail','soft')}
    def __call__(g,t):
        t=t%1; s=g.of(t); a,b=g.at; e=lambda x:x*x*(3-2*x); i=np.searchsorted((a,b),t,'right'); lo,hi=((0.,a),(a,b),(b,1.))[i]; near=lambda x:e(np.clip(x/.09,0,1)); B=near(t-lo)*near(hi-t)
        for k,m in g.mean.items(): s[k]=s[k]+(s[k]-m)*g.flex*B
        s['pel'][0]+=g.sway*B*np.sin(np.pi*(t-lo)/(hi-lo))*(1,-1,1)[i]; s['head'][1]+=.8*g.sway*B
        for p in PAWS:
            k=0 if p[0]=='h' else 1; d=g.duty[k]; q=(t-g.phase[p])%1; n=g.early.get(p,0.)
            if q<=d: continue
            z=(q-d)/(1-d); s[p][2]+=B*g.lift.get(p,0.)*g.of.lift[k]*np.sin(np.pi*z)**2
            if n:           # hurry the end of the swing: down n sooner, then ride with the ground
                x=(1-q)/n; v=g.of((g.phase[p]+(d+min(z/(1-n/(1-d)),1)*(1-d)*.99999))%1)[p]; w=B if x>1 else 1.
                s[p][2]+=(v[2]-s[p][2])*w; s[p][1]+=((g.of(g.phase[p])[p][1]+g.stride*(1-q) if x<=1 else v[1]+g.stride*n*e(z/(1-n/(1-d))))-s[p][1])*w; s[p][4]+=(v[4]-s[p][4])*w; s[p][6]+=(v[6]-s[p][6])*w
        return s
RUN_B=Again(RUN,(.2,.62),dict(fl=.013),dict(hl=.10,hr=-.12,fl=-.08,fr=.12),.06,3.)
