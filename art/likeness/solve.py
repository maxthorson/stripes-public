"""Recover Stripes's 3D facial landmarks and every photo's camera together.

The face is one bilaterally symmetric set of points plus a small measured
asymmetry. Each photo contributes a rigid pose, and a focal length where the
lens data is missing. Ears are solved afterwards for each photo, since they
swivel. Units are mm: X to the viewer's right, Y up, D toward the viewer.
The brown patch (p) is on -X, his other side (o) on +X.
"""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).resolve().parents[2]
FACE=ROOT/'build/face'
# iPhone 15 main camera: 5.96 mm lens, 8.06 mm wide sensor, 4032 px output.
# View directions along X where the far eye is hidden. The few landmarks
# left in a profile also fit a mirrored near-front pose.
PROFILE={36:-.97,6:.94}
KNOWN={36:2980.,38:2980.,44:2980.,46:2980.}
PAIRS=['eye_in','eye_out','nostril','mouth','iris']
MID=['nose_tip','nose_base','lip','chin','freckle']
EARS=['ear_tip','ear_in','ear_out']
START={'iris':(23,0,42),'eye_in':(12,-3,40),'eye_out':(31,3,32),'nostril':(5,-28,62),'mouth':(17,-44,50),
       'nose_tip':(0,-26,66),'nose_base':(0,-33,64),'lip':(0,-38,62),'chin':(0,-52,54),'freckle':(-1,-17,62),
       'patch':(-13,-34,59),'ear_tip':(50,62,0),'ear_in':(24,40,2),'ear_out':(46,18,-6),'crown':(0,38,5)}
WEIGHT={'iris':.3,'mouth':.5,'chin':.35,'lip':.8,'patch':.5,'nose_tip':.7}


def load(path):
    data=json.loads(Path(path).read_text())
    meta=json.loads((FACE/'crops/crops.json').read_text())
    return {int(n):{k:v for k,v in p.items()} for n,p in data.items()},meta


def to_photo(meta,n,xy):
    M=np.array(meta[str(n)]['matrix'])
    return np.linalg.solve(M[:,:2],(np.atleast_2d(xy)-M[:,2]).T).T


def camera(rot,trans,f,centre,p):
    """World mm to photo pixels. The camera looks along +z with y down."""
    c=(p*[1,-1,-1])@Rotation.from_rotvec(rot).as_matrix().T+trans
    return c[:,:2]/c[:,2:]*f+centre,c[:,2]


class Face:
    def __init__(self,points,meta,scale=1.):
        self.views=sorted(points); self.meta=meta; self.points=points
        self.names=PAIRS+MID+['patch']
        x=[np.array(START[k],float) for k in self.names]
        self.shape0=np.concatenate(x)
        self.asym0=np.zeros(3*len(PAIRS))
        self.obs=[]
        for n in self.views:
            for k,v in points[n].items():
                base=k[:-2] if k[-2:] in('_p','_o') else k
                if base in self.names:
                    s=to_photo(meta,n,v[:2])[0]
                    M=np.array(meta[str(n)]['matrix']); mag=np.hypot(M[0,0],M[0,1])
                    self.obs.append((n,k,s,mag,WEIGHT.get(base,1)*np.clip(v[2],.2,1)))
        self.free=[n for n in self.views if n not in KNOWN]

    def geometry(self,q):
        k=len(self.shape0); s=q[:k].reshape(-1,3); a=q[k:k+len(self.asym0)].reshape(-1,3)
        out={}
        for name,p in zip(self.names,s):
            if name in PAIRS:
                d=a[PAIRS.index(name)]
                out[name+'_p']=p*[-1,1,1]+d*[-1,1,1]; out[name+'_o']=p-d*[-1,1,1]*[-1,1,1]
            else: out[name]=p
        return out

    def cams(self,q):
        q=q[len(self.shape0)+len(self.asym0):]; c={}
        for i,n in enumerate(self.views):
            m=self.meta[str(n)]; f=KNOWN.get(n)
            if f is None: f=max(m['width'],m['height'])*np.exp(q[6*len(self.views)+self.free.index(n)])
            c[n]=(q[6*i:6*i+3],q[6*i+3:6*i+6],f,np.array([m['width'],m['height']])/2)
        return c

    def start(self):
        q=[self.shape0,self.asym0]; foc=np.full(len(self.free),np.log(.95)); g=self.geometry(np.r_[self.shape0,self.asym0])
        for n in self.views:
            m=self.meta[str(n)]; cen=np.array([m['width'],m['height']])/2
            f=KNOWN.get(n,.95*max(m['width'],m['height']))
            ks=[(k,s) for v,k,s,_,_ in self.obs if v==n]; P=np.array([g[k] for k,_ in ks]); T=np.array([s for _,s in ks])
            tilt=np.arctan2(m['matrix'][0][1],m['matrix'][0][0]); best=None
            for yaw in np.radians((-90,90) if n in PROFILE else (-50,-25,0,25,50)):
                for pitch in np.radians([-15,20,50]):
                    r=(Rotation.from_rotvec([0,0,tilt])*Rotation.from_rotvec([pitch,0,0])*Rotation.from_rotvec([0,yaw,0])).as_rotvec()
                    fun=lambda z:(camera(z[:3],z[3:]*100,f,cen,P)[0]-T).ravel()
                    if n in PROFILE:
                        base=fun; fun=lambda z,base=base:np.r_[base(z),self.side(z,n)*60]
                    s=least_squares(fun,np.r_[r,(T.mean(0)-cen)/f*4,4.],loss='soft_l1',f_scale=20,max_nfev=80)
                    if s.x[5]>0 and (best is None or s.cost<best.cost): best=s
            q.append(np.r_[best.x[:3],best.x[3:]*100])
        return np.concatenate(q+[foc])

    @staticmethod
    def side(z,n): return Rotation.from_rotvec(z[:3]).as_matrix()[2,0]-PROFILE[n]

    def residual(self,q):
        g=self.geometry(q); c=self.cams(q); r=[]
        for n in self.views:
            ks=[o for o in self.obs if o[0]==n]
            uv,z=camera(*c[n],np.array([g[o[1]] for o in ks]))
            for o,u in zip(ks,uv): r.extend((u-o[2])*o[3]*o[4]/6.)   # 6 px of a 1400 px crop is one sigma.
        k=len(self.shape0); a=q[k:k+len(self.asym0)]
        s=q[:k].reshape(-1,3)
        r=np.r_[np.array(r)]
        prior=[a/.8,(q[:k]-self.shape0)/60.]
        mid=[s[self.names.index(m)][0]/.7 for m in MID]
        # Fix the frame: eyes level at y=0, centred, at a chosen depth and unit scale.
        i,o=s[0],s[1]
        gauge=[(i[1]+o[1])/2/.01,(i[2]*.5+o[2]*.5-36)/.01,((i[0]+o[0])/2-21.8)/.01,(s[self.names.index('nose_base')][1]+33*0)/1e6]
        foc=(q[-len(self.free):]-np.log(.95))/.35 if self.free else []
        side=[self.side(c[n][0],n)/.05 for n in self.views if n in PROFILE]
        return np.r_[r,*prior,mid,gauge,foc,side]

    def solve(self):
        q=self.start()
        s=least_squares(self.residual,q,loss='soft_l1',f_scale=2.,max_nfev=300,x_scale='jac')
        self.q=s.x; return s

    def report(self):
        g=self.geometry(self.q); c=self.cams(self.q); out={}
        for n in self.views:
            ks=[o for o in self.obs if o[0]==n]
            uv,_=camera(*c[n],np.array([g[o[1]] for o in ks]))
            e=[np.hypot(*((u-o[2])*o[3])) for o,u in zip(ks,uv)]
            out[n]=dict(rms=float(np.sqrt(np.mean(np.square(e)))),worst=sorted([(round(float(x),1),o[1]) for x,o in zip(e,ks)])[-3:],distance=float(c[n][1][2]),focal=float(c[n][2]))
        return g,c,out
