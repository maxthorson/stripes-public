"""Shared solved cameras, and helpers that lift traced photo curves to 3D."""
import json,pickle
import numpy as np
from solve import Face,FACE,load
import align

SKIP={36:['mouth_o','chin','lip','iris_o'],6:['chin','lip','mouth_p','iris_p'],2:['mouth_p','mouth_o'],16:['mouth_o','chin']}
IDENT=(1.,np.eye(3),np.zeros(3))


def cameras(refresh=False):
    f=FACE/'cams.json'
    if refresh or not f.exists():
        pts,meta=load(FACE/'landmarks.json')
        for n,ks in SKIP.items():
            for k in ks: pts.get(n,{}).pop(k,None)
        F=Face(pts,meta); F.solve(); g,c,r=F.report()
        out={str(n):align.blender(c[n],meta[str(n)],IDENT) for n in c}
        for n in out: out[n]['rms']=r[int(n)]['rms']; out[n]['worst']=r[int(n)]['worst']
        json.dump(dict(cams=out,points={k:v.tolist() for k,v in g.items()}),open(f,'w'),indent=1)
    d=json.load(open(f)); return d['cams'],{k:np.array(v) for k,v in d['points'].items()}


def ray(c,uv):
    """Crop pixels to a model-space origin and unit directions, in mm (x,y,d)."""
    m=np.array(c['matrix']); s=c['size']; f=c['lens']/36*s; uv=np.atleast_2d(np.asarray(uv,float))
    q=np.stack([(uv[:,0]-s/2+c['shift'][0]*s)/f,-(uv[:,1]-s/2-c['shift'][1]*s)/f,-np.ones(len(uv))],1)@m[:3,:3].T
    o=m[:3,3]*1000; t=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1)
    d=t(q); return t(o),d/np.linalg.norm(d,axis=1,keepdims=True)


def on_plane(c,uv,x=0.):
    o,d=ray(c,uv); return o+d*((x-o[0])/d[:,0])[:,None]


def curves(n):
    f=FACE/f'curves/{n}.json'
    return [(c['name'],np.array(c['points'],float),bool(c.get('closed')),c.get('confidence',1)) for c in json.load(open(f))['curves']] if f.exists() else []


def named(n,name): return [p for k,p,_,_ in curves(n) if k==name]
