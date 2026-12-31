"""Contact sheets of clips without Blender: look.py CLIP... [--n 10] [--views side,quarter]

Paints the light cat in clay with his coat pattern. Files go to build/motion/sheets/.
"""
import sys; from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).parent)); import pose; from pose import LIGHT,NAMES,EARS,ROOT,rig
P,F,W,TONE,PART=[LIGHT[k] for k in ('points','faces','weights','tone','part')]; OUT=ROOT/'build/motion/sheets'; OUT.mkdir(exist_ok=True)
VIEW={'side':(0,8),'quarter':(52,16),'front':(88,10),'top':(20,72),'far':(180,8),'back':(-55,18)}      # turn toward his nose, height
from skeleton import HEAD
def ball(c,r=11.7,n=6):
    u=np.linspace(0,np.pi,n); v=np.linspace(0,2*np.pi,2*n,endpoint=False); p=np.array([[np.sin(a)*np.cos(b),np.cos(a),np.sin(a)*np.sin(b)] for a in u for b in v])*r+c; m=2*n; return p,np.array([t for i in range(n-1) for j in range(m) for t in ([i*m+j,i*m+(j+1)%m,(i+1)*m+j],[i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j])])
EY=[ball(HEAD+np.array([sg*21.4,25.6,1.])) for sg in (1,-1)]
FA=np.vstack([F]+[f+len(P)+i*len(EY[0][0]) for i,(p,f) in enumerate(EY)]); TN=np.vstack([TONE]+[np.where(p[:,1:2]>HEAD[1]+25.6+10.2,.02,np.array([[.35,.38,.12]])) for p,_ in EY])

PART2=np.r_[PART==1,np.zeros(sum(len(p) for p,_ in EY),bool)][FA[:,0]]        # the head was mirrored, so half its faces look inward


def shape(A):
    """Skin the light cat with one frame of matrices in NAMES order."""
    M=dict(zip(NAMES,A)); q=rig.skin(P,W,A[:len(rig.NAMES)])
    for k,n in ((2,'ear_l'),(3,'ear_r')): m=PART==k; q[m]=P[m]@M[n][:3,:3].T+M[n][:3,3]
    h=M['head']; return np.vstack([q]+[p@h[:3,:3].T+h[:3,3] for p,_ in EY])


def paint(q,view='side',size=(420,300),scale=.62,centre=(0,20),floor=0.,ledge=None,cz=130.):
    a,e=np.radians(VIEW[view]); w,h=size; right=np.array([-np.sin(a),np.cos(a),0]); back=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]); up=np.cross(back,right); up*=np.sign(up[2])
    c=np.array([centre[0],centre[1],cz]); cam=2600.; lo=min(0.,ledge[2]) if ledge else 0.
    def pr(v,at=0.): v=v-c+[0,0,at]; d=cam-v@back; return np.stack([w/2+v@right*scale*cam/d,h*.56-v@up*scale*cam/d],-1),d
    im=np.full((h,w,3),(214,218,222),np.uint8); g=np.array([[x,y,0] for x in range(-400,401,100) for y in range(-600,601,100)],float)
    corner,_=pr(np.array([[-500,-700,0],[500,-700,0],[500,700,0],[-500,700,0.]]),lo); cv2.fillConvexPoly(im,corner.astype(int),(196,200,205),cv2.LINE_AA)
    for x in range(-500,501,100):
        l,_=pr(np.array([[x,-700,0],[x,700,0.]]),lo); cv2.line(im,*[tuple(map(int,i)) for i in l],(182,186,191),1,cv2.LINE_AA)
    for y in range(-700,701,100):
        l,_=pr(np.array([[-500,y,0],[500,y,0.]]),lo); cv2.line(im,*[tuple(map(int,i)) for i in l],(182,186,191),1,cv2.LINE_AA)
    if ledge:
        e_,_,r_=ledge; hi=max(0.,r_); far=e_+np.sign(r_)*900; B=np.array([[x,y,z] for x in (-170,170) for y in (e_,far) for z in (lo,hi)],float); u_,_=pr(B)
        for ix,cl in (((0,1,3,2),(168,174,180)),((0,1,5,4),(176,182,188)),((4,5,7,6),(186,192,198)),((1,3,7,5),(206,210,214))): cv2.fillConvexPoly(im,u_[list(ix)].astype(int),cl,cv2.LINE_AA)
    sh=q.copy(); sh[:,2]=0 if not ledge else np.where((q[:,1]-ledge[0])*np.sign(ledge[2])>0,max(0,ledge[2]),lo); s2,_=pr(sh[::3]); hull=cv2.convexHull(s2.astype('f')).astype(int); o=im.copy(); cv2.fillConvexPoly(o,hull,(150,152,156),cv2.LINE_AA); im=cv2.addWeighted(o,.45,im,.55,0)
    uv,d=pr(q); t=q[FA]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; both=PART2; n[both&(n@back<0)]*=-1; f=n@back>-.05; z=d[FA].mean(1)
    L=np.array([.45*right+.35*back+.82*np.array([0,0,1])]).ravel(); L/=np.linalg.norm(L); s=.42+.5*np.clip(n@L,0,1)+.16*np.clip(n@back,0,1); col=np.sqrt(np.clip(TN[FA].mean(1),0,1))*.8+.12; col=np.clip(col*s[:,None]*255,0,255)[:,::-1]
    i=np.nonzero(f)[0]; i=i[np.argsort(-z[i])]; pts=(uv[FA]*8).astype(np.int32)
    under=t[:,:,2].min(1)<floor-3 if not ledge else np.maximum(lo-t[:,:,2],np.minimum(max(0,ledge[2])-t[:,:,2],(t[:,:,1]-ledge[0])*np.sign(ledge[2]))).max(1)>3
    for j in i: cv2.fillConvexPoly(im,pts[j],col[j].tolist() if not under[j] else (40,40,220),cv2.LINE_8,3)
    return im[:,::-1].copy()        # x is to his left, so the projection above is a mirror image


def sheet(c,n=10,views=('side','quarter'),cols=5,size=(420,300),scale=.62):
    N=len(c.T); idx=np.unique(np.linspace(0,N-1 if c.kind!='loop' else N-max(1,N//n),n).round().astype(int)); rows=[]
    for v in views:
        t=[]
        for i in idx:
            q=shape(c.world[i]); r=c.R[i] if v!='x' else 0; im=paint(q,v,size,scale*(1 if not c.ledge else .78),(r[0],20+r[1]),ledge=c.ledge,cz=150.+r[3]*1. if not c.ledge else 165.+c.R[i][3]); cv2.putText(im,f'{c.T[i]:.2f}s',(6,18),0,.5,(60,20,20),1,cv2.LINE_AA); t.append(im)
        while len(t)%cols: t.append(np.full_like(t[0],255))
        rows+=[np.hstack(t[i:i+cols]) for i in range(0,len(t),cols)]
    im=np.vstack(rows); cv2.putText(im,c.name,(6,size[1]-8),0,.7,(20,20,160),2,cv2.LINE_AA); f=OUT/f'{c.name}.jpg'; cv2.imwrite(str(f),im,[1,88]); return f


def stills(states,path,views=('side','quarter','front'),size=(460,330),scale=.7):
    rows=[]
    for name,s in states.items():
        s=pose.rest_on_floor(s); q=shape(pose.matrices(pose.solve(s))); r=np.hstack([paint(q,v,size,scale) for v in views]); cv2.putText(r,f"{name} low {q[:,2].min():.0f}",(6,20),0,.6,(20,20,160),2,cv2.LINE_AA); rows.append(r)
    cv2.imwrite(str(path),np.vstack(rows),[1,88])


if __name__=='__main__':
    import clips
    a=sys.argv[1:]; n=int(a[a.index('--n')+1]) if '--n' in a else 10; v=a[a.index('--views')+1].split(',') if '--views' in a else ('side','quarter'); want=[x for x in a if x in clips.ALL] or list(clips.ALL)
    def one(k): return sheet(clips.ALL[k]().bake(),n,v)
    from multiprocessing import get_context
    with get_context('fork').Pool(8) as pool: [print(f) for f in pool.imap(one,want)]
