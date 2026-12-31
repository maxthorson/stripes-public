"""One rigid ear, turned separately in every photo.

Cats swivel each ear on its own, so the pinna cannot be averaged across
photos. Shape (both margins, mirrored for the other side) is shared. Every
photo gives each ear a swivel about its long axis, two small tilts and a
slight shift. The root stays on the skull and the turn fades in above it.

    python art/likeness/ears.py readings.json   -> build/face/ears.json
"""
import json,sys
from multiprocessing import Pool
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
import align,world

T=np.linspace(0,1,7); FINE=np.linspace(0,1,41)
IN0=np.array([(25,29,8),(28.5,36,7),(34,45.5,4),(41,56,0),(48,66,-4.5),(52.6,72,-8),(56,74.5,-9.5)],float)
OUT0=np.array([(53,8,-6),(56.5,18,-5),(58.6,31,-5.5),(60.6,46,-7),(61.4,60,-9),(60.2,69.5,-10),(56,74.5,-9.5)],float)


def curve(k,t=FINE): return PchipInterpolator(T,k,axis=0)(t)


def frame(I,O):
    """Pivot, long axis, across and facing directions of the rest ear."""
    pivot=(I[1]+O[1])/2; u=lambda v:v/np.linalg.norm(v)
    a=u((I[-1]+O[-1])/2-pivot); c=O[2]-I[2]; c=u(c-(c@a)*a); return pivot,a,c,np.cross(c,a)


def turn(p,t,z,fr):
    """z = swivel (positive turns the opening outward), tilt back, lean out (rad), shift mm."""
    pivot,a,c,f=fr; w=np.clip(t/.32,0,1); w=w*w*(3-2*w); out=p.copy()
    if f[2]<0: f=-f
    s=-1 if np.cross(a,f)@np.array([1,0,0])<0 else 1
    for u in np.unique(w):
        k=w==u; R=Rotation.from_rotvec(a*z[0]*s*u)
        R=Rotation.from_rotvec((c*z[1]+f*z[2])*u)*R; out[k]=R.apply(p[k]-pivot)+pivot+np.asarray(z[3:6])*u
    return out


def distance(q,line):
    a,b=line[:-1],line[1:]; d=b-a; t=np.clip(((q[:,None]-a)*d).sum(2)/np.maximum((d*d).sum(1),1e-9),0,1)
    v=q[:,None]-a-t[...,None]*d; n=np.hypot(v[...,0],v[...,1]); j=n.argmin(1); return v[np.arange(len(q)),j]


def resample(p,n=12):
    p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; return np.stack([np.interp(np.linspace(0,s[-1],n),s,p[:,i]) for i in(0,1)],1)


def observations(path):
    obs={}
    for e in json.load(open(path)):
        if e['visible']=='cropped_or_hidden' and not e['inner_margin'] and not e['outer_margin']: continue
        for side,k in ((0,'inner_margin'),(1,'outer_margin')):
            if len(e[k])>=3: obs.setdefault((e['photo'],e['ear']),[]).append((side,resample(e[k]),e['confidence']))
        if e.get('tip_visible') and e.get('tip'): obs.setdefault((e['photo'],e['ear']),[]).append((2,np.array([e['tip']],float),e['confidence']))
    return obs


def work(j): return j[0].pose(*j[1:])


class Ears:
    def __init__(self,obs,cams):
        self.obs=obs; self.c=cams; self.keys=sorted(k for k in obs if k[0] in cams)

    def shape(self,q):
        I=IN0+q[:21].reshape(7,3); O=OUT0+q[21:42].reshape(7,3); m=(I[-1]+O[-1])/2; I[-1]=O[-1]=m; return I,O

    def misfit(self,key,z,I,O,fr):
        n,e=key; r=[]; line=[]
        for k in (I,O):
            p=turn(curve(k),FINE,z,fr)
            if e=='p': p=p*[-1,1,1]
            line.append(align.project(self.c[n],p))
        for side,q,w in self.obs[key]:
            v=(line[0][-1:]-q) if side==2 else distance(q,line[side])
            r.append(v.ravel()/9*np.sqrt(w)*(1.2 if side==2 else 1/np.sqrt(3)))
        return np.concatenate(r)

    PRIOR=np.r_[np.radians([55,14,14]),1.6,1.6,1.6]

    def pose(self,key,I,O,starts=(-.3,0,.4,.8,1.3,1.9,2.6)):
        fr=frame(I,O); f=lambda z:np.r_[self.misfit(key,z,I,O,fr),z/self.PRIOR]
        # A mirrored ear can trace the same outline. Ears barely turn inward.
        lo,hi=np.r_[-.45,[-np.inf]*5],np.r_[2.6,[np.inf]*5]
        s=[least_squares(f,np.r_[np.clip(a,-.44,2.59),np.zeros(5)],bounds=(lo,hi),loss='soft_l1',f_scale=1.5,max_nfev=30) for a in starts]
        s.sort(key=lambda a:a.cost); return s[0].x,s[0].cost,[(round(float(np.degrees(a.x[0]))),round(float(a.cost),1)) for a in s]

    def total(self,q):
        I,O=self.shape(q); fr=frame(I,O); r=[]
        for i,k in enumerate(self.keys):
            z=q[42+6*i:48+6*i]; r.append(self.misfit(k,z,I,O,fr)); r.append(z/self.PRIOR)
        d=q[:42].reshape(2,7,3); r.append((d/7).ravel()); r.append((np.diff(d,2,axis=1)/1.6).ravel()); r.append((d[:,0]/2).ravel())
        # Rest means facing forward: the averaged frontal photos define zero.
        k=[i for i,a in enumerate(self.keys) if a[0] in('44','48','2','47')]; r.append([np.mean([q[42+6*i] for i in k])/.05,np.mean([q[43+6*i] for i in k])/.05,np.mean([q[44+6*i] for i in k])/.05])
        return np.concatenate([np.ravel(a) for a in r])

    def solve(self,rounds=3):
        q=np.zeros(42+6*len(self.keys)); 
        for it in range(rounds):
            I,O=self.shape(q); alt={}
            jobs=[(self,k,I,O,(0,.7,1.4,2.2) if it<2 else (q[42+6*i],q[42+6*i]+.5)) for i,k in enumerate(self.keys)]
            with Pool(8) as pool:
                for i,(k,(z,_,a)) in enumerate(zip(self.keys,pool.map(work,jobs))): q[42+6*i:48+6*i]=z; alt[k]=a
            lo,hi=np.full(len(q),-np.inf),np.full(len(q),np.inf); lo[42::6],hi[42::6]=-.46,2.61
            s=least_squares(self.total,q,bounds=(lo,hi),loss='soft_l1',f_scale=1.5,max_nfev=6); q=s.x; print('round',it,'cost',round(s.cost,1),flush=True)
        self.q=q; self.alt=alt; return q

    def report(self):
        I,O=self.shape(self.q); fr=frame(I,O); out={}
        for i,k in enumerate(self.keys):
            z=self.q[42+6*i:48+6*i]; e=[]
            for side,q,w in self.obs[k]:
                n,ear=k; p=turn(curve(O if side==1 else I),FINE,z,fr); p=p*[-1,1,1] if ear=='p' else p; l=align.project(self.c[n],p)
                e.append(np.hypot(*((l[-1:]-q) if side==2 else distance(q,l)).T))
            out[' '.join(k)]=dict(turn=z.tolist(),swivel=round(float(np.degrees(z[0]))),tilt=[round(float(np.degrees(a))) for a in z[1:3]],shift=z[3:6].round(1).tolist(),rms=round(float(np.sqrt(np.mean(np.concatenate(e)**2))),1),other=self.alt[k])
        return I,O,out


if __name__=='__main__':
    cams,_=world.cameras(); E=Ears(observations(sys.argv[1]),cams); E.solve(); I,O,out=E.report()
    json.dump(dict(inner=I.round(2).tolist(),outer=O.round(2).tolist(),poses=out),open(world.FACE/'ears.json','w'),indent=1)
    for k,v in out.items(): print(k,'swivel',v['swivel'],'tilt',v['tilt'],'shift',v['shift'],'rms',v['rms'],'px',v['other'][:3])
    print('inner',I.round(1).tolist()); print('outer',O.round(1).tolist()); print('width',np.linalg.norm(O-I,axis=1).round(1),'height',round(float(np.linalg.norm(I[-1]-(I[0]+O[0])/2)),1))
