"""Turn the solved photo cameras into Blender cameras around a model head.

One similarity carries the model's landmarks onto the photographed ones, so
every view shares it. A wrong depth in the model cannot hide in a new pose.
"""
import json,sys
import numpy as np
from scipy.spatial.transform import Rotation
from solve import Face,FACE,load


def similarity(a,b,w):
    w=w/w.sum(); ca,cb=w@a,w@b; A,B=a-ca,b-cb
    U,S,V=np.linalg.svd((B*w[:,None]).T@A)
    D=np.diag([1,1,np.linalg.det(U@V)]); R=U@D@V
    k=np.trace(np.diag(S)@D)/(w@(A*A).sum(1))
    return k,R,cb-k*R@ca


def blender(cam,crop,place,size=1400):
    """The crop is a turned and scaled window on the photo plane."""
    rot,trans,f,centre=cam; k,Ra,ta=place
    M=np.array(crop['matrix']); s=np.hypot(M[0,0],M[0,1]); turn=np.eye(3); turn[:2,:2]=M[:,:2]/s
    flip=np.diag([1.,-1,-1])
    R=turn@Rotation.from_rotvec(rot).as_matrix()@flip@Ra
    t=turn@(Rotation.from_rotvec(rot).as_matrix()@flip@ta+trans)/k
    pp=M[:,:2]@centre+M[:,2]
    # Model mm (x,y,d) to Blender metres (x,-d,y), camera looking along -z.
    B=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
    C=B@R.T@flip; loc=B@(-R.T@t)/1000
    m=np.eye(4); m[:3,:3]=C; m[:3,3]=loc
    return dict(matrix=m.tolist(),lens=float(f*s/size*36),shift=[float((size/2-pp[0])/size),float((pp[1]-size/2)/size)],size=size)


def project(c,p):
    m=np.array(c['matrix']); q=(np.stack([p[:,0],-p[:,2],p[:,1]],1)/1000-m[:3,3])@m[:3,:3]
    s=c['size']; f=c['lens']/36*s
    return np.stack([s/2-c['shift'][0]*s+f*q[:,0]/-q[:,2],s/2+c['shift'][1]*s-f*q[:,1]/-q[:,2]],1)
