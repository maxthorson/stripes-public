"""Check his build against real side views of him in IMG_4299.

    side.py fit            solve both cameras from paws, hock and elbow, never the trunk
    side.py score          how far his furred outline sits from the traced one, in mm
    side.py show NAME OUT  photo | half overlay | render, with the traced outline

'stand' (near 9.75 s) shaped the body. 'walk' (4.9 s) checks body and stride
together, with the walk of the game (stride.py): his back line is held out. The paws alone
do not settle how high the camera stands, so one belly point, 150 mm up as when he stands, does.
Run fit again after the walk has changed. Frames stay in build/, out of the repository and game.
"""
import json,sys
from pathlib import Path
import cv2,numpy as np
from scipy.optimize import least_squares
import os
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'art/motion')); import rig,pose
D=ROOT/'build/motion/side'; TAG=os.environ.get('TAG',''); F=1500.; AIM=np.array([0,20.,205.])
VIEWS={'stand':dict(photo='clean.png',crop=(100,760,620,440),phase=None,start=(.3,.45),
  paws=[('hind_r',5,(303,1138),1),('hind_l',5,(348,1112),1),('fore_r',5,(553,1180),1),('hind_r',2,(226,1088),.6),('fore_r',2,(480,1058),.2)],
  back=[(163,925),(160,900),(163,870),(172,845),(188,825),(210,812),(245,805),(290,806),(330,815),(370,830),(420,840),(480,848),(530,858)],
  belly=[(330,1048),(350,1050),(400,1050),(430,1047)],chest=[(600,1020),(565,1035)]),
 'walk':dict(photo='clean_walk.png',crop=(120,700,540,440),phase=.04,start=(.3,.3),
  paws=[('hind_r',5,(258,1046),1),('hind_l',5,(368,1053),1),('fore_r',5,(493,1118),1),('hind_r',2,(203,990),.5),('fore_l',5,(490,1070),.4)],
  back=[(215,768),(255,753),(300,760),(340,778),(380,790),(420,800),(470,818),(520,835)],belly=[(290,972),(320,975),(350,983),(380,991)])}


def project(q,p):
    az,el,roll,dist,cx,cy=q; back=np.array([-np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)]); right=np.array([np.sin(az),np.cos(az),0]); up=np.cross(back,right); up*=np.sign(up[2]); v=np.asarray(p,float)-AIM
    a,b,c=v@right,v@up,dist-v@back; r=np.array([[np.cos(roll),-np.sin(roll)],[np.sin(roll),np.cos(roll)]]); uv=np.stack([a,-b],-1)@r.T*F/c[...,None]; return uv+[cx,cy]


def joints(paws,t):
    M=pose.solve(pose.walking(t)) if t is not None else None; out=[]
    for n,i,_,_ in paws:
        k,s=n.split('_'); J=rig.REST[n]; p=J[-1]+[0,13,3] if i==5 else J[i]+([0,-13,4] if k=='hind' else [0,-22,-4]); b=rig.LEG[k][-1] if i==5 else rig.LEG[k][i]
        out.append(p if M is None else (M[f'{b}_{s}']@np.r_[p,1])[:3])
    return np.array(out)


def fit():
    for name,V in VIEWS.items():
        U=np.array([o[2] for o in V['paws']],float); w=np.array([o[3] for o in V['paws']]); t0=V['phase']; X,Y,W,H=V['crop']
        def points(z): p=joints(V['paws'],None if t0 is None else t0+z[7]*.1); p[1,1]+=z[6]*100*(t0 is None); return p
        def err(z): return np.r_[((project([z[0],z[1],z[2],z[3]*1000,z[4],z[5]],points(z))-U)*w[:,None]).ravel(),z[2]*150,(z[3]-1.5)*4,z[6]*6,z[7]*4,0 if t0 is None else (project([z[0],z[1],z[2],z[3]*1000,z[4],z[5]],np.array([[-45.,-25,150]]))[0,1]-977)*.7]
        z=least_squares(err,[*V['start'],0,1.5,X+W/2,Y+H/2,0,0]).x; q=[z[0],z[1],z[2],z[3]*1000,z[4],z[5]]; ph=None if t0 is None else (t0+z[7]*.1)%1
        print(name,'azimuth',np.degrees(z[0]).round(1),'elevation',np.degrees(z[1]).round(1),'distance',round(z[3],2),'phase',ph,'paw misses px',np.linalg.norm(project(q,points(z))-U,axis=1).round(1).tolist())
        json.dump(dict(q=q,phase='rest' if ph is None else f'{ph:.4f}',az=z[0],el=z[1],roll=z[2],dist=z[3]*1000,cx=z[4]-X,cy=z[5]-Y,w=W,h=H,f=F,aim=AIM.tolist()),open(D/f'cam_{name}{TAG}.json','w'))


def score():
    z=np.load(ROOT/'build/motion/cat.npz'); g=np.random.default_rng(0).choice(len(z['strands']),120000,replace=False); out={}
    for name,V in VIEWS.items():
        c=json.load(open(D/f'cam_{name}{TAG}.json')); X,Y,W,H=V['crop']; P,S=z['body'],z['strands'][g][:,3:6]
        if c['phase']!='rest': A=rig.matrices(pose.solve(pose.walking(float(c['phase'])))); P=rig.skin(P,z['body_weights'],A); S=rig.skin(S,z['strand_weights'][g],A)
        m=np.zeros((H*2+400,W*2+400),'uint8'); uv=np.concatenate([project(c['q'],P),project(c['q'],S.reshape(-1,3))]); uv=((uv-[X,Y])*2+200).round().astype(int); ok=(uv>=0).all(1)&(uv[:,0]<m.shape[1])&(uv[:,1]<m.shape[0]); m[uv[ok,1],uv[ok,0]]=255
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),'uint8')); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),'uint8')); sd=(cv2.distanceTransform(m,cv2.DIST_L2,5)-cv2.distanceTransform(255-m,cv2.DIST_L2,5))/2*c['dist']/F
        for part in('back','belly','chest'):
            if part in V:
                a=np.array(V[part],float); a=np.concatenate([a[i]+(a[i+1]-a[i])*np.linspace(0,1,12)[:,None] for i in range(len(a)-1)]); u=((a-[X,Y])*2+200).astype(int); d=sd[u[:,1],u[:,0]]; out[f'{name} {part}']=(round(float(d.mean()),1),round(float(abs(d).mean()),1))
    print('outline, mm (mean signed: + model too big, mean size of miss):',out); return out


def show(name,out):
    V=VIEWS[name]; X,Y,W,H=V['crop']; a=cv2.imread(str(D/V['photo']))[Y:Y+H,X:X+W]; a=(255*(a/255.)**.5).astype('uint8'); r=cv2.imread(str(D/f'model_{name}.png')); s=r.shape[1]/W; a=cv2.resize(a,(r.shape[1],r.shape[0]),interpolation=cv2.INTER_CUBIC); mix=cv2.addWeighted(a,.5,r,.5,0); c=r.copy()
    for im in(a,mix,c):
        for k in('back','belly','chest'):
            if k in V: cv2.polylines(im,[((np.array(V[k])-[X,Y])*s).astype(int)],False,(0,230,255),2,cv2.LINE_AA)
    cv2.imwrite(out,np.hstack([a,mix,c]))


if __name__=='__main__': {'fit':fit,'show':show,'score':score}[sys.argv[1]](*sys.argv[2:])
