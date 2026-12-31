"""Draw the solved stride beside Muybridge's six walking frames."""
import sys; from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).parent)); from gait import *
S=1.35
def draw(t,w=600,h=470):
    im=np.full((h,w,3),244,np.uint8); P,b,_=pose(t); q=lambda f,z:(int(w*.47+f*S*.8),int(h-40-z*S*.8))
    cv2.line(im,(0,h-40),(w,h-40),(150,150,150),2)
    for n in ('hind_r','fore_r','hind_l','fore_l'):          # far side first: he faces right, his right side is near
        near=n.endswith('r')
    for n in ('hind_l','fore_l','hind_r','fore_r'):
        near=n.endswith('r'); c=(40,60,200) if near else (190,170,150); J=[q(*j) for j in P[n]]
        cv2.polylines(im,[np.array(J)],False,c,9 if near else 7,cv2.LINE_AA)
        for j in J: cv2.circle(im,j,6,(30,30,30),-1,cv2.LINE_AA)
    s=[q(f,z+(b['hip'] if f<0 else b['chest'])) for _,f,z in SPINE]; cv2.polylines(im,[np.array(s)],False,(60,60,60),6,cv2.LINE_AA)
    cv2.circle(im,q(HEAD[1],HEAD[2]),int(48*S*.8),(60,60,60),3,cv2.LINE_AA); return im
if __name__=='__main__':
    m=cv2.imread('build/motion/muybridge/walk.jpg'); H,W=m.shape[0]//3,m.shape[1]//2; rows=[]
    ph=[-.15,-.08,0,.05,.10,.17]                              # near fore paw's phase in each plate frame
    top=[cv2.resize(m[(i//2)*H:(i//2+1)*H,(i%2)*W:(i%2+1)*W],(600,420)) for i in range(6)]
    bot=[draw(p-PHASE['fore_r']) for p in ph]
    for r in (0,3): rows+=[np.hstack(top[r:r+3]),np.hstack(bot[r:r+3])]
    cv2.imwrite('build/motion/match.jpg',np.vstack(rows))
