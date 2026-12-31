"""Photo 54, a three-quarter view from 37 cm with the phone's own focal
length, so perspective is accounted for. Solves its camera from eyes, nose and mouth only, then
checks the head's outline and ears against it.

    mid.py solve    -> build/face/cam54.json     mid.py show IN OUT
"""
import json,sys
from pathlib import Path
import cv2,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
import align
from solve import camera
ROOT=Path(__file__).resolve().parents[2]; F=2016*5.96/8.06; CEN=np.array([1008.,756.]); X,Y,S=310,-20,600           # crop
SEEN={'eye_in_p':(464,350),'eye_out_p':(407,312),'eye_in_o':(578,346),'eye_out_o':(632,313),'nostril_p':(463,438),'nostril_o':(508,443),'nose_base':(487,470),'freckle':(470,397),'mouth_o':(590,527),'lip':(490,495)}
EAR={'o':dict(tip=(790,0),inner=(700,152),outer=(832,235)),'p':dict(tip=(343,60))}
def main():
    P=json.load(open(ROOT/'build/face/cams.json'))['points']; ks=[k for k in SEEN if k in P]; p=np.array([P[k] for k in ks]); t=np.array([SEEN[k] for k in ks],float); best=None
    for yaw in np.radians((-50,-30,-10,10,30,50)):
        for pitch in np.radians((-20,0,20)):
            r=(Rotation.from_rotvec([0,0,-.15])*Rotation.from_rotvec([pitch,0,0])*Rotation.from_rotvec([0,yaw,0])).as_rotvec()
            f=lambda z:(camera(z[:3],z[3:]*100,F,CEN,p)[0]-t).ravel(); s=least_squares(f,np.r_[r,(t.mean(0)-CEN)/F*6,6.],loss='soft_l1',f_scale=5,max_nfev=200)
            if s.x[5]>0 and (best is None or s.cost<best.cost): best=s
    cam=(best.x[:3],best.x[3:]*100,F,CEN); e=np.hypot(*(camera(*cam,p)[0]-t).T); print('distance mm',best.x[5]*100,'miss px',dict(zip(ks,e.round(1))))
    s=700/S; c=align.blender(cam,dict(matrix=[[s,0,-X*s],[0,s,-Y*s]]),(1.,np.eye(3),np.zeros(3)),700); json.dump({'54':c},open(ROOT/'build/face/cam54.json','w'))
    z=np.load(ROOT/'build/face/head.npz')['ears']
    for i,E in enumerate(z):
        u=camera(*cam,E)[0]; print('ear',i,'side','o' if E[:,0].mean()>0 else 'p','model tip',u[np.argmax(E[:,1])].round(),'mm',E[np.argmax(E[:,1])].round())
    for a in EAR:
        E=z[0 if (z[0][:,0].mean()>0)==(a=='o') else 1]; d=np.median(E[:,2]); R=Rotation.from_rotvec(cam[0]).as_matrix()
        for n,q in EAR[a].items():                                            # where the photographed point falls at the ear's depth
            ray=R.T@np.array([*(np.array(q)-CEN)/F,1.]); o=-R.T@cam[1]; g=np.array([1,-1,-1.]); ray,o=ray*g,o*g; print(' photo',a,n,'at ear depth ->',(o+ray*(d-o[2])/ray[2]).round())
def show(i,o):
    a=cv2.imread(str(ROOT/'references/photos/batch-3/54.jpg')); M=np.float32([[700/S,0,-X*700/S],[0,700/S,-Y*700/S]]); a=cv2.warpAffine(a,M,(700,700),flags=cv2.INTER_AREA); a=np.clip((a/255.)**.75*255,0,255).astype('u1')
    m=cv2.imread(i,-1); k=m[...,3:]/255.; m=(m[...,:3]*k+115*(1-k)).astype('u1'); cv2.imwrite(o,np.hstack([a,cv2.addWeighted(a,.5,m,.5,0),m]))
if __name__=='__main__': main() if sys.argv[1]=='solve' else show(*sys.argv[2:4])
