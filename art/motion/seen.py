"""How much of each leg can be seen, for poses that must hide one: seen.py POSE...

Fills the light cat's triangles back to front with the number of the part they belong to and counts pixels.
A pixel is about 1.4 mm. His coat adds 12 mm or more around the trunk, so skin hidden here is hidden in the game.
"""
import sys; from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).parent)); import pose; from pose import LIGHT,NAMES,rig,PAWS
P,F,W,PART=(LIGHT[k] for k in ('points','faces','weights','part')); OWN=np.array(rig.NAMES)[W.argmax(1)]
VIEWS={'side':(0,8),'far':(180,8),'quarter':(50,14),'farquarter':(130,14),'front':(90,8),'low':(90,1),'lowside':(0,1),'lowquarter':(55,2)}
KIND={}      # number of each part: fore paw, forearm, upper arm, hind paw, shin
for i,(k,b) in enumerate((a,b) for a in PAWS for b in ((('hand','fingers'),('forearm','bicep')) if a[0]=='f' else (('foot','toes'),('shin','calf')))): KIND[(k,'paw' if i%2==0 else 'shin')]=(i+1,[f'{x}_{k[1]}' for x in b])
ID=np.zeros(len(P),np.uint8)
for n,(i,b) in KIND.items(): ID[np.isin(OWN,b)&(PART==0)]=i
FID=np.median(ID[F],1).astype(np.uint8)
TOES=np.isin(OWN,['toes_l','toes_r'])


def seen(A,views=VIEWS,px=1.4,names=NAMES):
    """A: matrices in the order of names. {view: {(leg,'paw'|'shin'): visible pixels}}, plus the id picture of each view."""
    M=dict(zip(names,A)); q=rig.skin(P,W,np.array([M[n] for n in rig.NAMES])); out={}; pic={}
    for k,n in ((2,'ear_l'),(3,'ear_r')): m=PART==k; e_=M.get(n,M['head']); q[m]=P[m]@e_[:3,:3].T+e_[:3,3]
    for v,(a,e) in views.items():
        a,e=np.radians([a,e]); right=np.array([-np.sin(a),np.cos(a),0]); back=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]); up=np.cross(back,right); up*=np.sign(up[2])
        u=np.stack([260+(q-[0,20,60])@right/px,150-(q-[0,20,60])@up/px],-1); d=(q@back)[F].mean(1); im=np.zeros((300,520),np.uint8)
        t=(u[F]*8).astype(np.int32); up_=q[F][:,:,2].max(1)>0      # the floor hides the rest
        for j in np.argsort(d):
            if up_[j]: cv2.fillConvexPoly(im,t[j],int(FID[j])+20,cv2.LINE_8,3)
        if e<.4: im[int(150+60/px)+1+int(abs(np.sin(e))*200):]=0
        out[v]={k:int((im==20+i).sum()) for k,(i,_) in KIND.items()}; pic[v]=im
    return out,pic


if __name__=='__main__':
    from postures import ALL
    for k in sys.argv[1:] or ['loaf','loaf_paw']:
        o,_=seen(pose.matrices(pose.solve(pose.rest_on_floor(ALL[k])))); print(k); [print('  ',v.ljust(11),{f'{a} {b}':n for (a,b),n in x.items() if n}) for v,x in o.items()]
