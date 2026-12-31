"""Bones, muscles and slack skin. Every matrix maps the standing rest to a pose.

Coordinates are x to his left, f forward, z up, in mm. Muscle and belly bones
have no joint of their own: they swell or lag because of what the skeleton does.
"""
import numpy as np
import gait as G
from skeleton import *
SIDES={'l':1,'r':-1}


def rot(axis,a):
    c,s=np.cos(a),np.sin(a); i,j=[(1,2),(2,0),(0,1)][axis]; m=np.eye(3); m[i,i]=m[j,j]=c; m[i,j]=-s; m[j,i]=s; return m


def between(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+k+k@k/(1+c)


def move(R,a,b):
    m=np.eye(4); m[:3,:3]=R; m[:3,3]=b-R@a; return m


def lerp(a,b,t): return a+(b-a)*t


def stand():
    """Square stance: hind paws under the hips, forelegs upright."""
    J={}
    for s,sg in SIDES.items():
        end=np.array([HIP[1]+28,5.]); ball=end-[TOE,0]; m=np.radians(72); an=ball+FOOT*np.array([-np.cos(m),np.sin(m)]); k,_=ik(HIP[1:],an,FEMUR,TIBIA,1)
        J['hind_'+s]=np.c_[sg*np.array([36,44,36,35,35.]),np.array([HIP[1:],k,an,ball,end])]
        end=np.array([164.,5.]); ball=end-[FINGER,0]; m=np.radians(80); w=ball+HAND*np.array([-np.cos(m),np.sin(m)]); a=np.radians(-62); top=BLADE[1:]; sh=top+SCAPULA*np.array([np.cos(a),np.sin(a)]); e,_=ik(sh,w,HUMERUS,RADIUS,-1)
        J['fore_'+s]=np.c_[sg*np.array([22,43,42,33,31,31.]),np.array([top,sh,e,w,ball,end])]
    return J


REST=stand(); SP=SPINE
LEG={'hind':['thigh','shin','foot','toes'],'fore':['blade','upperarm','forearm','hand','fingers']}
# Capsule radii at head and tail: how far each bone's flesh reaches.
FLESH={'thigh':(60,38),'shin':(28,14),'foot':(13,13),'toes':(15,13),'blade':(26,38),'upperarm':(38,25),'forearm':(23,15),'hand':(15,16),'fingers':(17,15),
 'pelvis':(66,82),'lumbar1':(84,94),'lumbar2':(94,96),'thorax1':(94,90),'thorax2':(88,80),'withers':(76,62),'neck1':(56,50),'neck2':(50,46),'head':(48,48)}


def tail_rest():
    """Hangs behind him, then lifts a little at the tip, as in IMG_4299."""
    a=np.radians([-14,-32,-50,-60,-58,-46,-28,-8,10]); p=[np.array([0,-196.,284.])]
    for t in a: p.append(p[-1]+TAIL_LENGTH*np.array([0,-np.cos(t),np.sin(t)]))
    return np.array(p)


TAIL=tail_rest()


def bones():
    """name -> parent, head, tail, radii in the rest pose."""
    B={}
    for i,n in enumerate(SPINE_NAMES): B[n]=(SPINE_NAMES[i-1] if i else None,SP[i],SP[i+1],FLESH[n])
    B['head']=('neck2',HEAD+[0,-45,-12],HEAD+[0,40,-12],FLESH['head'])
    for i in range(TAIL_BONES): B[f'tail{i+1}']=(f'tail{i}' if i else 'pelvis',TAIL[i],TAIL[i+1],(19-1.1*i,18-1.1*i))
    for s in SIDES:
        for k,names in LEG.items():
            J=REST[f'{k}_{s}']
            for i,n in enumerate(names): B[f'{n}_{s}']=(f'{names[i-1]}_{s}' if i else ('pelvis' if k=='hind' else 'withers'),J[i],J[i+1],FLESH[n])
    return B


BONES=bones()
# Muscle masses: owner bone, centre along it, offset, reach, joint that fills them.
def muscles():
    M={}
    for s,sg in SIDES.items():
        h,f=REST['hind_'+s],REST['fore_'+s]
        M['quad_'+s]=('thigh_'+s,lerp(h[0],h[1],.5)+[sg*16,16,4],34.)
        M['ham_'+s]=('thigh_'+s,lerp(h[0],h[1],.55)+[sg*12,-30,-6],32.)
        M['calf_'+s]=('shin_'+s,lerp(h[1],h[2],.3)+[sg*4,-12,2],22.)
        M['triceps_'+s]=('upperarm_'+s,lerp(f[1],f[2],.45)+[sg*12,-22,8],30.)
        M['bicep_'+s]=('forearm_'+s,lerp(f[2],f[3],.2)+[sg*6,8,0],18.)
    M['belly']=('lumbar2',np.array([0,-30.,162.]),80.); M['chest']=('withers',np.array([0,168.,200.]),46.)
    return M


MUSCLES=muscles(); NAMES=list(BONES)+list(MUSCLES)
KNEE=included(*[REST['hind_l'][i][1:] for i in (0,1,2)]); ANKLE=included(*[REST['hind_l'][i][1:] for i in (1,2,3)]); ELBOW=included(*[REST['fore_l'][i][1:] for i in (1,2,3)])


def slack(drive,rate,damping):
    """Periodic answer of soft tissue on a spring to the motion that carries it."""
    F=np.fft.rfft(drive); w=np.arange(len(F))/G.CYCLE/rate; return np.fft.irfft(F*(w**2/(1-w**2+2j*damping*w)),len(drive))


_t=np.linspace(0,1,128,endpoint=False); _b=[G.trunk(t) for t in _t]
_bob=slack(np.array([.6*b['hip']+.4*b['chest'] for b in _b]),3.1,.32); _sway=slack(np.array([60*b['roll']-55*b['yaw'] for b in _b]),2.3,.30); _surge=slack(np.array([2.2*np.sin(4*np.pi*t+.3) for t in _t]),3.0,.3)
at=lambda a,t:np.interp(t%1,np.r_[_t,1],np.r_[a,a[0]])


def walk(t):
    """All bone matrices at stride phase t, walking on the spot."""
    legs,b,_=G.pose(t); M={}; w=2*np.pi*t
    # Spine: chest and pelvis counter-rotate, so the back curves toward the planted hind leg.
    f0,f1=SP[0,1],SP[5,1]; P=[];Ro=[]
    for x,f,z in SP:
        u=np.clip((f-f0)/(f1-f0),0,1); yaw=lerp(b['yaw'],b['chest_yaw'],u); roll=lerp(b['roll'],b['chest_roll'],u)
        P.append(np.array([26*np.sin(b['yaw'])*np.cos(np.pi*u)*1.6+b['sway'](u),f,z+lerp(b['hip'],b['chest'],u)])); Ro.append((yaw,roll))
    P=np.array(P)
    if G.LOOSE:         # the head follows the shoulders 50 degrees of a step late
        for i,e in ((6,.02),(7,.045),(8,.07)): c=G.trunk(t-e); P[i,2]+=c['chest']-b['chest']; P[i,0]+=(c['sway'](1)-b['sway'](1))
    P[6:,2]+=np.array([-7,-18,-31])+3*np.sin(2*w-.5)*np.array([.3,.6,1])
    for i,n in enumerate(SPINE_NAMES):
        y,r=Ro[i]; M[n]=move(between(SP[i+1]-SP[i],P[i+1]-P[i])@rot(1,-r)@rot(2,y*.3),SP[i],P[i])
    # The gaze stays level while the neck gives.
    hr=HEAD+[0,-45,-12]; hp=hr+(P[8]-SP[8]); M['head']=move(rot(0,-np.radians(7)+b['nod'])@rot(2,-.3*b['chest_yaw']),hr,hp)
    pel=M['pelvis']; q=(pel@np.r_[TAIL[0],1])[:3]
    for i in range(TAIL_BONES):
        a=np.radians(2.0+1.15*i)*np.sin(w-.5-.42*i); e=np.radians(.8+.4*i)*np.sin(2*w-.6*i); R=rot(2,a)@rot(0,e)@pel[:3,:3]; M[f'tail{i+1}']=move(R,TAIL[i],q); q=q+R@(TAIL[i+1]-TAIL[i])
    for n,J in legs.items():
        k,s=n.split('_'); sg=SIDES[s]; r0=REST[n]; p=(t+G.PHASE[n])%1; d=G.HIND_DUTY if k=='hind' else G.FORE_DUTY; sw=np.sin(np.pi*np.clip((p-d)/(1-d),0,1))
        # He places his paws close to one line and swings each slightly out.
        x=sg*(np.array([36,42+3*sw,27+4*sw,23+3*sw,23+3*sw]) if k=='hind' else np.array([22,42,40+2*sw,25+4*sw,20+4*sw,20+4*sw])); x=x+(P[0,0] if k=='hind' else P[5,0])*np.linspace(1,0,len(J))
        q=np.c_[x,J]
        for i,m in enumerate(LEG[k]): M[f'{m}_{s}']=move(between(r0[i+1]-r0[i],q[i+1]-q[i]),r0[i],q[i])
        if k=='hind':
            kn,ak=included(J[0],J[1],J[2]),included(J[1],J[2],J[3]); st=p<d
            fill={'quad':.10*st*np.sin(np.pi*min(p/d,1))+.0016*(KNEE-kn)*-.4,'ham':.0022*(KNEE-kn)+.05*st*(p>.35),'calf':.0024*(ak-ANKLE)+.05*st*(p>.4)}
        else:
            el=included(J[1],J[2],J[3]); st=p<d; fill={'triceps':.0016*(el-ELBOW)+.07*st*np.sin(np.pi*min(p/d,1)),'bicep':.0026*(ELBOW-el)}
        for m,v in fill.items():
            o,c,_=MUSCLES[f'{m}_{s}']; S=np.eye(4); g=1+np.clip(v,-.12,.18); S[:3,:3]*=g; S[:3,3]=c*(1-g); M[f'{m}_{s}']=M[o]@S
    for n,g in (('belly',1.),('chest',.35)):
        o,_,_=MUSCLES[n]; T=np.eye(4); T[:3,3]=np.array([1.25*at(_sway,t),at(_surge,t),1.5*at(_bob,t)])*g; M[n]=T@M[o]
    return M


def matrices(M): return np.array([M[n] for n in NAMES])


def weights(p,faces=None,smooth=14):
    """Skin weights from distance to each bone's flesh, softened over the surface."""
    W=np.zeros((len(p),len(NAMES)),'f')
    for j,n in enumerate(BONES):
        _,a,b,(ra,rb)=BONES[n]; u=b-a; t=np.clip((p-a)@u/(u@u),0,1); d=np.linalg.norm(p-a-t[:,None]*u,axis=1)/(ra+(rb-ra)*t); w=1/(d**7+.02)
        if n[-2:]=='_l': w*=np.clip(.5+p[:,0]/12,0,1)
        if n[-2:]=='_r': w*=np.clip(.5-p[:,0]/12,0,1)
        if n.startswith('blade'): w*=.55
        if n.startswith(('thigh','upperarm')): w*=np.clip((abs(p[:,0])-14)/26,0,1)
        if n=='head': w*=np.clip((p[:,1]-(HEAD[1]-62))/40,0,1)*3
        if n.startswith('neck'): w*=np.clip((HEAD[1]-4-p[:,1])/30,0,1)
        if n.startswith('tail'): w*=np.clip((-190-p[:,1])/16,0,1)
        W[:,j]=w
    W/=W.sum(1,keepdims=True)
    if faces is not None:
        from scipy.sparse import coo_matrix,diags
        e=np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]); e=np.vstack([e,e[:,::-1]]); A=coo_matrix((np.ones(len(e),'f'),(e[:,0],e[:,1])),shape=(len(p),)*2).tocsr(); A.data[:]=1; A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
        for _ in range(smooth): W=.4*W+.6*(A@W)
    W=np.asarray(W,'f'); left=np.ones(len(p),'f')
    for n,(o,c,r) in MUSCLES.items():
        g=.85*np.exp(-(((p-c)/(r*np.array([1,1.25,.95])))**2).sum(1)); g*=np.clip(.5+p[:,0]*{'l':1,'r':-1}.get(n[-1],0)/10,0,1) if n[-2:] in('_l','_r') else 1
        if n not in('belly','chest'): g*=W[:,NAMES.index(o)]
        W[:,:len(BONES)]*=(1-g)[:,None]; W[:,NAMES.index(n)]=g*W[:,len(BONES):].sum(1).clip(0,0)+g
    return (W/W.sum(1,keepdims=True)).astype('f')


def skin(p,W,A):
    """Blend p (n,3) or strands (n,k,3) by per-root weights."""
    B=(W@A.reshape(len(A),16).astype('f')).reshape(-1,4,4)
    return np.einsum('nij,nj->ni',B[:,:3,:3],p)+B[:,:3,3] if p.ndim==2 else np.einsum('nij,nkj->nki',B[:,:3,:3],p)+B[:,None,:3,3]


if __name__=='__main__':
    print('rest knee',KNEE.round(),'ankle',ANKLE.round(),'elbow',ELBOW.round(),'| belly bob',np.ptp(_bob).round(2),'sway',np.ptp(_sway).round(2),'mm'); print(len(BONES),'bones',len(MUSCLES),'soft masses')
    I=matrices(walk(0)); assert np.isfinite(I).all()
    for n,(p,a,b,_) in BONES.items():
        if p and p in BONES: assert max(np.linalg.norm((walk(t)[n]@np.r_[a,1])[:3]-(walk(t)[p]@np.r_[a,1])[:3]) for t in (0,.3,.6))<26,n
    from pathlib import Path
    T=np.arange(48)/48; np.savez(Path(__file__).resolve().parents[2]/'build/motion/walk.npz',matrices=np.array([matrices(walk(t)) for t in T]).astype('f'),phase=T,names=np.array(NAMES),stride=G.STRIDE,cycle=G.CYCLE,
        parent=np.array([(BONES[n][0] or 'root') if n in BONES else MUSCLES[n][0] for n in NAMES]),at=np.array([[BONES[n][1],BONES[n][2]] if n in BONES else [MUSCLES[n][1],MUSCLES[n][1]+[0,0,20]] for n in NAMES]))
