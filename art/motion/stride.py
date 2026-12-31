"""His walk as a state: paws that peel, trail, flick and land as measured cats' do, under a trunk that bobs, rolls and sways.

Joint shapes: hind strides of 122 and forelegs of the lab cats published with
  Cat-FullBody-Neuromechanics (MIT) and CatForelimbNeuromechanics (BSD-3), github.com/smarahmati, and
  Lecomte et al. 2021, doi 10.3389/fninf.2021.712623 (CC BY 4.0), averaged and fitted to his bones.
Stride length, rhythm, the low head and the uneven halves are Stripes' own (IMG_4299). Only numbers come from footage.
Phase 0 is the left hind paw landing. A paw's own phase p runs from its landing.
"""
from pose import *; import gait as G
from scipy.interpolate import CubicSpline
#            p     hind lift toe   fore lift toe
CAT=np.array([(0,47,0,43,1),(.05,49,0,43,0),(.1,50,0,44,0),(.2,55,0,52,0),(.3,64,0,63,0),(.4,74,0,74,0),(.5,85,4,83,4),(.6,96,18,95,17),(.65,102,25,104,26),(.7,108,37,115,47),(.75,114,54,130,84),
              (.8,117,77,138,121),(.85,98,73,103,105),(.9,65,39,65,57),(.95,48,10,47,19)],float)
BLEND=.70
PHASE=dict(hl=0.,fl=.235,hr=.48,fr=.72); DUTY=dict(h=G.HIND_DUTY,f=G.FORE_DUTY)
FRONT=dict(h=HIP[1]+98.,f=204.); WIDE=dict(hl=23.,hr=-23.,fl=19.,fr=-20.); AHEAD=dict(hl=0.,hr=-5.,fl=4.,fr=-4.)      # his two sides do not step alike
TIP=dict(h=CubicSpline([0,.12,.3,.5,.7,.88,1],[0,9,19,16,10,4,0],bc_type='clamped'),f=CubicSpline([0,.12,.3,.5,.7,.88,1],[0,11,21,18,12,7,0],bc_type='clamped'))      # height of the toe tip through the swing


def curve(col,mine,d0,d):
    """The cats' angle, partly mixed with the one that fitted his film, stretched to his own share of ground time."""
    p,v=CAT[:,0],CAT[:,col]; q=np.where(p<=d0,p*d/d0,d+(p-d0)*(1-d)/(1-d0)); k=np.where(p>.78,.92,BLEND); v=k*v+(1-k)*mine(q); s=CubicSpline(np.r_[q,q[0]+1],np.r_[v,v[0]],bc_type='periodic'); return lambda x:float(s(x%1))
ANGLE=dict(h=(curve(1,G.HIND['foot'],.77,DUTY['h']),curve(2,lambda q:np.maximum(G.HIND['toe'](q),0),.77,DUTY['h'])),f=(curve(3,G.FORE['hand'],.76,DUTY['f']),curve(4,lambda q:np.maximum(G.FORE['toe'](q),0),.76,DUTY['f'])))


def c2(w,peak,n=2): return np.cos(n*(w-2*np.pi*peak))


def bump(t,a,b): t=(t-a)%1+a; return np.sin(np.pi*(t-a)/(b-a))**2 if a<t<b else 0.


class Walk:
    """`more` makes one stride a little different from the next. Every difference is gone at the phases where he may leave the walk."""
    stride=G.STRIDE; cycle=G.CYCLE; phase=PHASE; duty=(G.HIND_DUTY,G.FORE_DUTY)
    def __init__(g,lift=None,look=0.,nod=0.,sway=0.,tail=0.,early=0.,wide=None): g.lift=lift or {}; g.look=look; g.nod=nod; g.sway=sway; g.tail=tail; g.early=early; g.wide=wide or {}
    def paw(g,k,t):
        """Toe tip, metapodial and toe angles of paw k at stride phase t."""
        h=k[0]; d=DUTY[h]; p=(t-PHASE[k])%1; front=FRONT[h]+AHEAD[k]; e=g.early if k=='hr' else 0.; end=1-e
        if p<d: q=p; x,z=front-g.stride*p,0.; air=0.
        elif p>=end: q=1-(1-p)*.5; x,z=front+g.stride*(1-p),0.; air=0.
        else:
            air=(p-d)/(end-d); q=d+air*(1-d) if e==0 else d+air*(1-e*.5-d); m=-g.stride*(end-d)
            x=G.hermite(air,front-g.stride*d,front+g.stride*e,m*.50,m*.42); z=float(TIP[h](air))*(1+g.lift.get(k,0.))
        toe=max(ANGLE[h][1](q),0.); lift=ANGLE[h][0](q)+(6*np.sin(np.pi*p/d)**2 if h=='h' and p<d else 0.); s=np.sin(np.pi*air)      # the hind foot rolls up a little under him, so that the leg reaches the floor at his standing height
        return np.array([WIDE[k]+np.sign(WIDE[k])*(5*s+g.wide.get(k,0)*s*s),x,5+z+4*np.clip(toe/70,0,1),0,lift,0,toe]),p
    def __call__(g,t):
        t=t%1; w=2*np.pi*t; s=zero(); C,N=np.cos,np.sin; B,D3=bump(t,.262,.762),bump(t,.762,1.262)*0+bump(t,.762,1.)+bump(t,0.,.262)
        s['pel'][:]=[5*c2(w,.40,1),-158+3.5*c2(w,.20),276+4.6*c2(w,.42)+1.5*c2(w,.34,1),11.8+3.4*c2(w,.08),-7*C(w-.35),4.8*C(w+.55)]
        s['back'][:]=[-24+2.6*c2(w,.30),4.5*C(w-.45),-6.5*C(w+.55)]; s['chest'][:]=[5+1.0*c2(w,.12),5.5*C(w-.75),-3.5*C(w+.2)]
        s['neck'][:]=[-25-1.4*c2(w,.14)+g.nod*B,-1.5*C(w-.8),0]; s['head'][:]=[-8+1.6*c2(w,.16)+.5*g.nod*B,g.look*B+1.2*C(w-1.2),1.2*C(w+.2)]
        # the swing starts at the root of the tail and reaches the tip about a fifth of a stride later
        k=1+g.tail*(B-D3); s['tail'][:]=[5*k*C(w-1.7),-12+2.5*N(2*w-.6),16*k*C(w-2.8),-40+4*N(2*w-1.5),24*k*C(w-3.9),-4+6*N(2*w-2.4)]
        s['pel'][0]+=g.sway*(B-D3)
        s['soft'][:]=[5*N(w-.5),7*C(w-1.0)+3.5*C(2*w-.6),-12+5.5*C(2*w-2*np.pi*.95)+3*C(w-2.2),1.8*N(w-.9),2.2*C(w-1.2),2.2*C(2*w-.9)]
        for q in PAWS: s[q],_=g.paw(q,t)
        info={}; solve(s,info)
        for q in ('fl','fr'):       # the shoulder blade slides on the ribs: forward and down to reach, up over the standing leg
            p=(t-PHASE[q])%1; a=info['auto'][q]; s[q+'_j'][1:]=[.75*G.FORE['blade'](p)-a[0],1+15*C(2*np.pi*(p-.40))-a[1]]; s[q+'_j'][0]-=G.bump(p,26.,.73,.45)      # and the elbow swings past the ribs
        return s
WALK=Walk()
WALKS=dict(walk=WALK,walk_b=Walk(lift=dict(hr=-.1,fr=-.2,fl=.25,hl=-.2),look=5.,nod=-2.5,sway=2.5,tail=.35,early=0.,wide=dict(fr=4.,hr=2.)),walk_c=Walk(lift=dict(hr=-.25,fr=.2,fl=-.2,hl=.15),look=-6.,nod=2.5,sway=-2.,tail=-.3,early=-0.,wide=dict(fl=4.,hl=2.)))
PACE=dict(walk=1.,walk_b=.955,walk_c=1.045)      # he is never exactly in time


if __name__=='__main__':
    n=100; T=np.arange(n)/n; M=[solve(WALK(t)) for t in T]; at=lambda b,p:np.array([(m[b]@np.r_[p,1])[:3] for m in M])
    def show(k,v):
        F=np.fft.rfft(v-v.mean())/n*2; print(f'{k:14s} total {np.ptp(v):5.1f}  1/stride {abs(F[1]):4.1f} peak {-np.angle(F[1])/2/np.pi%1:.2f}  2/stride {abs(F[2]):4.1f} peak {-np.angle(F[2])/4/np.pi%.5:.2f}  mean {v.mean():.0f}')
    show('head z',at('head',HEAD)[:,2]); show('head f',at('head',HEAD)[:,1]); show('withers z',at('withers',SP[5])[:,2]); show('mid back z',at('thorax1',SP[3])[:,2]); show('rump z',at('pelvis',SP[0])[:,2]); show('tail tip x',at('tail9',TAIL[-1])[:,0]); show('blade l f',at('blade_l',BLADE_L:=REST['fore_l'][0])[:,1]-at('withers',BLADE_L)[:,1]); show('blade l z',at('blade_l',BLADE_L)[:,2]-at('withers',BLADE_L)[:,2])
    a=at('pelvis',SP[0]); b=at('withers',SP[5]); show('trunk pitch',np.degrees(np.arctan2(b[:,2]-a[:,2],b[:,1]-a[:,1])))
    print('crown',at('head',HEAD+[0,0,45])[:,2].mean().round(),'back',at('thorax1',SP[3]+[0,0,0])[:,2].mean().round(),'nose',at('head',HEAD+[0,45,-10])[:,2].mean().round())
    for q,(x,y,z,v) in dict(hl=('thigh_l','shin_l','foot_l','toes_l'),fl=('upperarm_l','forearm_l','hand_l','fingers_l')).items():
        J=[at(b,BONES[b][1]) for b in (x,y,z,v)]; k=[included(*[j[i] for j in J[:3]]) for i in range(n)]; an=[included(*[j[i] for j in J[1:]]) for i in range(n)]; p=np.round((T-PHASE[q])%1,2); f=J[2]-J[1]; r=np.degrees(np.arctan2(-f[:,2],f[:,1]))
        print(q,'phase knee|elbow, ankle|wrist, shank|forearm slope'); print('  ',[(float(x),int(k[i]),int(an[i]),int(r[i])) for x in np.arange(0,1,.1).round(2) for i in [np.argmin(abs(p-x))]],'range',int(min(k)),int(max(k)),int(min(an)),int(max(an)))
