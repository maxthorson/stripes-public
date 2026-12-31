"""One walking stride, solved from the paws up.

Stride length, order and timing are Stripes' own, read from IMG_4299. A
side-on slow-motion clip of another cat agrees on the order. Limb shapes are compared with Muybridge's plate 716.
Only timings and joint shapes come from footage; no pixels enter the game.
"""
import os
import numpy as np
from scipy.interpolate import CubicSpline
from skeleton import *
K=float(os.environ.get('STRIDE_SCALE',.82))    # .82 fits his paws in IMG_4299 at 4.9 s; 1 is an average cat
STRIDE,CYCLE=325.*K,1.10
RISE=9.                                         # he walks a little taller than he stands
# Read frame by frame from Stripes' own walk, IMG_4299 from 3.9 to 5.6 s.
HIND_DUTY,FORE_DUTY,FORE_LAG=.79,.75,.235


HIP_TOP,CHEST_TOP=.395,.61; HIP_BOB,CHEST_BOB,HIP_SWAY,CHEST_SWAY=5.,7.,4.,5.; LOOSE=int(os.environ.get('LOOSE','1'))
def loop(points,d0,d):
    """Joint angles keyed on a stride whose paw lifts at d0, retimed to lift at d."""
    p,v=np.array(points,float).T; p=np.where(p<=d0,p*d/d0,d+(p-d0)*(1-d)/(1-d0)); s=CubicSpline(np.r_[p,p[0]+1],np.r_[v,v[0]],bc_type='periodic')
    return lambda t: s((np.asarray(t)-p[0])%1+p[0])


def bump(u,a,c,w): return a*np.clip((np.cos(2*np.pi*(u-c))+w)/(1+w),0,1)**1.5
def hermite(u,a,b,m0,m1): return (2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*m0+(3*u*u-2*u**3)*b+(u**3-u*u)*m1


def tip(p,duty,front,lift,peak):
    """Toe tip against the hip or shoulder: planted at floor speed, then swung."""
    p=p%1; back=front-STRIDE*duty
    if p<duty: return front-STRIDE*p,0.
    u=(p-duty)/(1-duty); m=-STRIDE*(1-duty)
    x=hermite(u,back,front,m*.55,m*.45)
    w=u**peak; return x,lift*np.sin(np.pi*w)**1.9


D=.735
HIND=dict(front=8+110*K,lift=27.,peak=.72,
  toe=loop([(0,2),(.08,0),(.40,0),(.56,5),(.66,18),(D,38),(.80,50),(.88,18),(.96,-6)],D,HIND_DUTY),
  foot=loop([(0,56),(.08,55),(.25,62),(.42,70),(.58,78),(D,90),(.80,86),(.88,66),(.96,55)],D,HIND_DUTY))
D=.70
FORE=dict(front=16+114*K,lift=43.,peak=.86,
  toe=loop([(0,-2),(.07,0),(.40,0),(.55,12),(.63,34),(D,66),(.77,104),(.85,78),(.94,6)],D,FORE_DUTY),
  hand=loop([(0,62),(.08,68),(.30,80),(.50,96),(.62,112),(D,132),(.77,158),(.85,132),(.94,74)],D,FORE_DUTY),
  blade=loop([(0,29),(.2,17),(.45,-3),(D,-15),(.82,2),(.93,25)],D,FORE_DUTY))


def leg(p,kind,anchor):
    """Joints in the f,z plane, from the trunk down."""
    g=HIND if kind=='hind' else FORE; duty=HIND_DUTY if kind=='hind' else FORE_DUTY
    L1,L2=(FOOT,TOE) if kind=='hind' else (HAND,FINGER)
    x,z=tip(p,duty,g['front'],g['lift'],g['peak']); t=np.radians(g['toe'](p)); m=np.radians(g['foot' if kind=='hind' else 'hand'](p))
    end=np.array([x+(HIP[1] if kind=='hind' else 146.),z+5.]); ball=end+L2*np.array([-np.cos(t),np.sin(t)]); wrist=ball+L1*np.array([-np.cos(m),np.sin(m)])
    if kind=='hind':
        mid,r=ik(anchor,wrist,FEMUR,TIBIA,1); return np.array([anchor,mid,wrist,ball,end]),r
    # The blade slides on the ribs: it swings about its middle, slides
    # forward and down to reach, and rises under load.
    s=np.radians(-62+g['blade'](p)); load=np.sin(np.pi*np.clip((p%1)/duty,0,1)) if p%1<duty else 0.
    top=anchor+np.array([.62*g['blade'](p),7*load-2-.28*max(g['blade'](p),0)]); c=top+SCAPULA*.45*np.array([np.cos(np.radians(-62)),np.sin(np.radians(-62))])
    d=np.array([np.cos(s),np.sin(s)]); top=c-d*SCAPULA*.45; sh=c+d*SCAPULA*.55
    mid,r=ik(sh,wrist,HUMERUS,RADIUS,-1); return np.array([top,sh,mid,wrist,ball,end]),r


def trunk(t):
    """Small coupled motion of pelvis and chest: rise, roll, yaw."""
    w=2*np.pi*t
    if not LOOSE: return dict(hip=RISE+3.5*np.cos(2*w-1.6),chest=RISE-6+3.*np.cos(2*w+1.0),sway=lambda u:1.5*np.sin(w),roll=np.radians(3.2)*np.sin(w-.6),yaw=np.radians(3.4)*np.cos(w-.15),
                chest_roll=np.radians(2.2)*np.sin(w-2.0),chest_yaw=-np.radians(2.6)*np.cos(w-.5),nod=np.radians(1.8)*np.sin(2*w+.4))
    # Each end of him vaults over the leg that carries it: highest half way through single support, lowest when both paws are down.
    p=2*np.pi; ha,ca=HIP_TOP*p,CHEST_TOP*p
    return dict(hip=RISE-2+HIP_BOB*np.cos(2*(w-ha)),chest=RISE-9+CHEST_BOB*np.cos(2*(w-ca)),sway=lambda u:(1-u)*HIP_SWAY*np.cos(w-ha)+u*CHEST_SWAY*np.cos(w-ca),roll=np.radians(3.2)*np.sin(w-.6),yaw=np.radians(3.4)*np.cos(w-.15),
                chest_roll=np.radians(2.2)*np.sin(w-2.0),chest_yaw=-np.radians(2.6)*np.cos(w-.5),nod=np.radians(1.8)*np.sin(2*w+.4))


PHASE={'hind_l':0.,'fore_l':-FORE_LAG,'hind_r':.5,'fore_r':.5-FORE_LAG}


def pose(t):
    b=trunk(t); out={}; reach={}
    for n,o in PHASE.items():
        side=1 if n.endswith('l') else -1; k=n[:4]
        if k=='hind': a=np.array([HIP[1]+36*np.sin(b['yaw'])*-side,HIP[2]+b['hip']+36*np.sin(b['roll'])*side])
        else: a=np.array([BLADE[1],BLADE[2]+b['chest']+24*np.sin(b['chest_roll'])*side])
        out[n],reach[n]=leg((t+o)%1,k,a)
    return out,b,reach


if __name__=='__main__':
    T=np.linspace(0,1,200,endpoint=False); P=[pose(t) for t in T]
    for k,names in (('hind_l',['hip','knee','ankle','knuckle']),('fore_l',['shoulder','elbow','wrist','knuckle'])):
        J=np.array([p[0][k] for p in P]); r=[p[2][k] for p in P]
        print(k,'longest reach',round(max(r),3),'lowest joint',round(J[:,:,1].min(),1),'toe slip in stance',end=' ')
        o=PHASE[k]; ph=(T+o)%1; st=ph<(HIND_DUTY if 'hind' in k else FORE_DUTY); print(round(np.ptp((J[:,-1,0]+STRIDE*ph)[st]),3))
        off=0 if 'fore' in k else -1
        for i,n in enumerate(names):
            if i+off<0:
                a=np.degrees(np.arctan2(*(J[:,1]-J[:,0]).T)); a=np.degrees(np.unwrap(np.radians(a))); print('  ',n,'swing',a.min().round(),a.max().round()); continue
            j=i+off; a=np.array([included(q[j],q[j+1],q[j+2]) for q in J]); at=lambda v: round(a[np.argmin(abs((ph-v+.5)%1-.5))])
            print('  ',n,'range',round(a.min()),round(a.max()),'| contact',at(0),'mid stance',at(.33),'lift',at(.68),'mid swing',at(.84))
