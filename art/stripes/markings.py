"""Stripes' own markings, as signed distances in mm on any set of points.

Each traced outline is projected through the camera that saw it. The view
that faces a point most squarely decides, so the forehead fingers stay crisp
and the cheeks come from the profiles.
"""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import map_coordinates

VIEWS=json.load(open(Path(__file__).with_name('likeness.json')))
TRUST={'44':3.,'4':3.,'48':1.6,'38':1.1,'7':.9,'2':.7,'47':.6,'34':.5,'16':.4,'36':2.2,'6':1.6}


def project(c,p):
    m=np.array(c['matrix']); q=(np.stack([p[:,0],-p[:,2],p[:,1]],1)/1000-m[:3,3])@m[:3,:3]
    s=c['size']; f=c['lens']/36*s; z=-q[:,2]
    return np.stack([s/2-c['shift'][0]*s+f*q[:,0]/z,s/2+c['shift'][1]*s-f*q[:,1]/z],1),z*1000,f


def eye_of(c):
    m=np.array(c['matrix'])[:3,3]*1000; return np.array([m[0],m[2],-m[1]])


def white(c):
    """Close the blaze and both cheek borders into one white region."""
    g={}
    for k in c['curves']: g.setdefault(k['name'],np.array(k['points']))
    bp,bo,tp,to=[g.get(k) for k in('blaze_p','blaze_o','tabby_low_p','tabby_low_o')]
    far=[]
    if bp is not None and bo is not None and tp is not None and to is not None:
        far=[tp[::-1],bp,bo[::-1],to,[[to[-1][0]+300,to[-1][1]],[2200,2200],[-800,2200],[tp[-1][0]-300,tp[-1][1]]]]
    elif to is not None and bo is not None and bp is None:
        far=[to[::-1],bo,[[bo[-1][0]-40,bo[-1][1]-60],[-800,bo[-1][1]-60],[-800,2200],[2200,2200],[2200,to[-1][1]]]]
    elif tp is not None and bp is not None:
        o=bo[::-1] if bo is not None else bp[-1:]
        far=[tp[::-1],bp,o,[[2200,o[-1][1]],[2200,2200],[-800,2200],[-800,tp[-1][1]]]]
    return [np.vstack([np.asarray(f,float) for f in far])] if far else []


def field(polys,size,pad=0):
    k=np.zeros((size,size),np.uint8)
    for p in polys: cv2.fillPoly(k,[np.round(p*16).astype(np.int32)],1,shift=4)
    a=cv2.distanceTransform(k,cv2.DIST_L2,5); b=cv2.distanceTransform(1-k,cv2.DIST_L2,5)
    return a-b


class Markings:
    def __init__(self,points,normals,occluder=None):
        self.p=points; self.w={}; self.uv={}; self.scale={}
        for n,c in VIEWS.items():
            uv,z,f=project(c,points); s=c['size']; v=eye_of(c)-points; v/=np.linalg.norm(v,axis=1,keepdims=True)
            face=np.clip((v*normals).sum(1)-.12,0,1)
            ok=(uv[:,0]>4)&(uv[:,0]<s-4)&(uv[:,1]>4)&(uv[:,1]<s-4)
            if occluder is not None:
                ouv,oz,_=project(c,occluder); g=200; i=np.clip((ouv/s*g).astype(int),0,g-1); near=np.full(g*g,1e9)
                np.minimum.at(near,i[:,1]*g+i[:,0],oz); j=np.clip((uv/s*g).astype(int),0,g-1); ok&=z<near[j[:,1]*g+j[:,0]]+7
            self.w[n]=(face*TRUST.get(n,.3)**.33)**5*ok; self.uv[n]=uv.astype('f'); self.scale[n]=(z/f).astype('f')

    def get(self,*names,default=-30.,only=None,build=None):
        num=np.zeros(len(self.p)); den=np.full(len(self.p),1e-7); num+=default*1e-7
        for n,c in VIEWS.items():
            if only and n not in only: continue
            polys=build(c) if build else [np.array(k['points'],float) for k in c['curves'] if k['name'] in names and k['closed']]
            if not polys: continue
            F=field(polys,c['size']).astype('f'); d=map_coordinates(F,self.uv[n].T[::-1],order=1,mode='nearest')*self.scale[n]
            num+=self.w[n]*np.clip(d,-30,30); den+=self.w[n]
        return num/den

    def white(self): return self.get(build=white)
