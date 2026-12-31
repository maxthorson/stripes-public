"""Stripes' body in the standing rest, joined to the measured head -> build/motion/body.npz

    .venv/bin/python art/motion/body.py [voxel mm]
"""
import sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np,trimesh
ROOT=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(ROOT/'art/stripes'),str(ROOT/'art/motion')]
import form
from form import union,step
import rig
from skeleton import *


def cap(p,a,b,ra,rb):
    u=b-a; t=np.clip(((p-a)@u)/(u@u),0,1); return np.sqrt((((p-a-t[...,None]*u))**2).sum(-1))-(ra+(rb-ra)*t)


def ell(p,c,r,tilt=0.):
    q=p-np.array(c,float); c_,s_=np.cos(tilt),np.sin(tilt); q=np.stack([q[...,0],q[...,1]*c_+q[...,2]*s_,-q[...,1]*s_+q[...,2]*c_],-1); r=np.array(r,float)
    k=np.sqrt(((q/r)**2).sum(-1)); g=np.sqrt(((q/r**2)**2).sum(-1)); return k*(k-1)/np.maximum(g,1e-4)


def paw(p,ball,end,hind):
    """A soft mitt, as in photos 33, 44 and 60: a high rounded back, four domed toes that
    blend into it with shallow grooves, the middle two ahead, and a steep round front."""
    w=.94 if hind else 1.; x,f=ball[0],end[1]; s=ell(p,(x,f-(17 if hind else 15),15.5),(19*w,22,16.),-.06)
    toes=None
    for dx,df,r in((-12.8,-8.5,7.6),(-4.9,-1.5,8.2),(4.9,-1.5,8.2),(12.8,-8.5,7.6)):
        t=ell(p,(x+dx*w,f+df,12.4),(r*w,13.5,12.6)); toes=t if toes is None else union(toes,t,2.)
    return union(s,toes,6)


def pads(p):
    """How far inside a pad a point of his sole is, and whether that is the main pad (photo 14)."""
    toe=np.full(p.shape[:-1],-9.); main=toe.copy()
    for k,w in(('hind_',.94),('fore_',1.)):
        for sd in rig.SIDES:
            x,f=rig.REST[k+sd][-2][0],rig.REST[k+sd][-1][1]; at=lambda dx,df,a,b:(1-np.sqrt(((p[...,0]-x-dx*w)/a)**2+((p[...,1]-f-df)/b)**2))*min(a,b)
            for dx,df in((-12.3,-7.5),(-4.8,.5),(4.8,.5),(12.3,-7.5)): toe=np.maximum(toe,at(dx,df,3.7,5.2))
            main=np.maximum(main,union(union(at(-5.5,-22.5,5.6,5.6)*-1,at(5.5,-22.5,5.6,5.6)*-1,4),at(0,-17.5,6.4,6.)*-1,4)*-1)
    return np.maximum(toe,main),main>toe


def flesh(p):
    """Trunk, limbs and tail; the head is joined in head space."""
    s=ell(p,(0,60,245),(88,112,84)); s=union(s,ell(p,(0,-28,246),(112,122,91),.03),60)  # ribs and barrel, widest at the belly (clip 45 at 14 and 28 s)
    s=union(s,ell(p,(0,-137,274),(66,87,79)),56)                                 # high round rump
    s=union(s,ell(p,(0,-24,189),(78,92,31)),30)                                  # belly pouch
    s=union(s,ell(p,(0,138,236),(57,62,71)),46)                                  # chest
    s=union(s,cap(p,np.array([0,92.,262]),np.array([0,196.,292]),63,54),50)      # neck and ruff
    s=s+7                                                                        # the rest of his size is fur
    for sd in rig.SIDES:
        h,f=rig.REST['hind_'+sd],rig.REST['fore_'+sd]; sg=rig.SIDES[sd]
        L=union(cap(p,h[0]+[-sg*5,-4,-6],h[1]+[0,-8,-2],46,33),cap(p,h[0]+[0,-34,-20],h[1]*.55+h[2]*.45+[0,-10,4],46,24),26); L=union(L,cap(p,h[1],h[2],27,13),16)
        L=union(L,cap(p,h[2]+[0,-1,0],h[3]+[0,2,9],13,14.5),12); L=union(L,paw(p,h[3],h[4],1),9); s=union(s,L,40)
        A=union(cap(p,f[0]+[sg*8,0,-14],f[1],18,28),cap(p,f[1],f[2],31,23),16); A=union(A,cap(p,f[2],f[3],23.5,17),15); A=union(A,cap(p,f[3],f[4]+[0,2,10],16.8,16.8),12); A=union(A,paw(p,f[4],f[5],0),9); s=union(s,A,8+36*step(p[...,2]-125,35))       # loose skin runs from his ribs to the elbow, so no upper arm shows
    for i in range(TAIL_BONES): s=union(s,cap(p,rig.TAIL[i],rig.TAIL[i+1],14.-.6*i,13.4-.6*i),40 if i else 30)
    return s


def whole(p):
    s=flesh(p); near=(p[...,1]>HEAD[1]-110)
    if near.any():
        q=p[near]-HEAD; s[near]=union(s[near],form.skin(q[...,0],q[...,2],q[...,1]),20*step(-q[...,1]+2,30)+.01)
    low=p[...,2]<16; floor=p[...,2]+.9
    if low.any(): floor[low]-=2.4*(1-step(pads(p[low])[0]+1.2,2.4))               # the pads carry him; the fur between them clears the floor
    return -union(-s,floor,7)


def field(p):
    f=lambda i:whole(p[i:i+20000])
    with ThreadPoolExecutor(14) as ex: return np.concatenate(list(ex.map(f,range(0,len(p),20000))))


def normal(p,e=.8):
    k=np.array([(1,-1,-1),(-1,-1,1),(-1,1,-1),(1,1,1)],float); n=sum(a*field(p+a*e)[:,None] for a in k); return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)


def solid(h,lo,hi):
    """Surface nets: evenly sized quads, so nothing slivers when he bends."""
    ax=[np.arange(a,b,h) for a,b in zip(lo,hi)]
    def f(i): g=np.stack(np.meshgrid(ax[0],ax[1][i:i+4],ax[2],indexing='ij'),-1); return whole(g).astype('f')
    with ThreadPoolExecutor(14) as ex: V=np.concatenate(list(ex.map(f,range(0,len(ax[1]),4))),1)
    n=np.array(V.shape)-1; acc=np.zeros((*n,3)); cnt=np.zeros(n); cell=lambda o:V[tuple(slice(o[k],V.shape[k]-1+o[k]) for k in range(3))]
    for k in range(3):
        i,j=[q for q in range(3) if q!=k]
        for u in(0,1):
            for v in(0,1):
                o=[0,0,0]; o[i],o[j]=u,v; p=cell(o); o2=list(o); o2[k]=1; q=cell(o2); x=(p<0)!=(q<0); t=np.where(x,p/np.where(x,p-q,1),0); w=np.array(o,float); add=np.zeros((*n,3)); add[...]=w; add[...,k]=t; acc+=add*x[...,None]; cnt+=x
    on=cnt>0; idx=np.full(n,-1); idx[on]=np.arange(on.sum()); P=np.array(lo)+(np.argwhere(on)+acc[on]/cnt[on][:,None])*h; Q=[]
    for k in range(3):
        i,j=[(1,2),(2,0),(0,1)][k]; sl=[slice(1,-1)]*3; sl[k]=slice(0,n[k]); A=V[tuple(sl)]; sl2=list(sl); sl2[k]=slice(1,n[k]+1); B=V[tuple(sl2)]; c=np.argwhere((A<0)!=(B<0)); up=A[tuple(c.T)]<0
        c=c+1; c[:,k]-=1; e=np.eye(3,dtype=int); g=lambda *d:idx[tuple((c-sum(d,np.zeros(3,int))).T)]; q=np.stack([g(e[i],e[j]),g(e[j]),g(),g(e[i])],1); q[~up]=q[~up][:,::-1]; Q.append(q)
    Q=np.vstack(Q); Q=Q[(Q>=0).all(1)]
    for _ in range(3):
        S=np.zeros_like(P); m=np.zeros(len(P))
        for a,b in((0,1),(1,2),(2,3),(3,0)): np.add.at(S,Q[:,a],P[Q[:,b]]); np.add.at(m,Q[:,a],1); np.add.at(S,Q[:,b],P[Q[:,a]]); np.add.at(m,Q[:,b],1)
        P=P*.5+S/m[:,None]*.5; N=normal(P); P=P-N*np.clip(field(P),-h,h)[:,None]
    m=trimesh.Trimesh(P,np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]),process=False)
    from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix
    _,lab=connected_components(coo_matrix((np.ones(len(m.edges)),m.edges.T),shape=(len(P),)*2)); keep=lab==np.bincount(lab).argmax(); re=np.cumsum(keep)-1; Q=re[Q[keep[Q].all(1)]]; P=P[keep]
    return P,Q


if __name__=='__main__':
    t=time.time(); h=float(sys.argv[1]) if len(sys.argv)>1 else 2.6; form.RECESS=False      # round his eyes the finer head mesh covers this one
    V,Q=solid(h,(-122,-470,-10),(122,342,410)); F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]); m=trimesh.Trimesh(V,F,process=False); print('body',len(V),'watertight',m.is_watertight,round(time.time()-t,1))
    W=rig.weights(V,F); np.savez(ROOT/'build/motion/body.npz',points=V.astype('f'),faces=F,quads=Q,weights=W)
    print('extent',V.min(0).round(),V.max(0).round(),'volume litres',round(m.volume/1e6,2),round(time.time()-t,1),'s')
