"""Clips as film strips from a camera that stands still, read from the exported files.

    strip.py OUT.jpg CLIP[@from:to] ... [--fps 30] [--view side] [--cols 10] [--size 230,200] [--scale .3] [--follow]

--follow keeps him in the middle (for gaits).
"""
import json,sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
import cv2,numpy as np,look,check; from pose import NAMES,turn
look.VIEW.update(high=(40,45),low=(88,-4),fq=(60,8),bq=(-40,20))
def frames(n):
    """World matrices in NAMES order, times, and the clip's entry."""
    names,A,st,sec=check.load(n); d=next(x for x in json.loads((check.OUT/'clips.json').read_text()) if x['name']==n); N=len(A); T=np.arange(N)*sec/(N if d['kind']=='loop' else N-1); h=names.index('head'); A=A[:,[names.index(x) if x in names else h for x in NAMES]]
    R=np.array(d.get('root',[[0,0,0,0]]*N),float); G=np.tile(np.eye(4),(N,1,1)); G[:,:3,3]=R[:,:3]*10; G[:,1,3]+=np.arange(N)/N*st
    for i in range(N): G[i,:3,:3]=turn(0,R[i,3],0)
    return np.einsum('fij,fbjk->fbik',G,A),T,d,st
def strip(n,a=None,b=None,fps=30,view='side',cols=10,size=(230,200),scale=.3,follow=False):
    W,T,d,st=frames(n); a=0 if a is None else a; loop=d['kind']=='loop'; b=(T[-1] if not loop else 2*len(T)/len(T)*(T[1]*len(T))-T[1]) if b is None else b; b=min(b,T[-1]) if not loop else b; led=(d['edge']*10,0,d['rise']*10) if 'edge' in d else None; o=[]
    for t in np.arange(a,b+1e-6,1/fps):
        k=int(round(t/T[1])); q=look.shape(W[k%len(T)]); 
        if loop: q=q+[0,(k//len(T))*st,0]
        c=np.median(q[:,1]) if follow else ((W[0,NAMES.index('withers'),1,3]+W[-1,NAMES.index('withers'),1,3])/2-10 if led else (W[0,NAMES.index('withers'),1,3]+W[-1,NAMES.index('withers'),1,3])/2+20); z=max(0,led[2])*.5+190+min(0,led[2])*.5 if led else 150
        im=look.paint(q,view,size,scale,(0,c),ledge=led,cz=z); cv2.putText(im,f'{t:.2f}',(4,13),0,.4,(20,20,160),1,cv2.LINE_AA); o.append(im)
    while len(o)%cols: o.append(np.full_like(o[0],255))
    cv2.putText(o[0],n,(4,size[1]-6),0,.42,(20,20,160),1,cv2.LINE_AA); return np.vstack([np.hstack(o[i:i+cols]) for i in range(0,len(o),cols)])
if __name__=='__main__':
    v=sys.argv[1:]; opt={}; names=[]; out=v.pop(0)
    while v:
        x=v.pop(0)
        if x=='--follow': opt['follow']=True
        elif x[:2]=='--': y=v.pop(0); opt[x[2:]]=y if x=='--view' else tuple(map(int,y.split(','))) if x=='--size' else float(y) if x=='--scale' else int(y)
        else: names.append(x)
    R=[strip(x.split('@')[0],*(map(float,x.split('@')[1].split(':')) if '@' in x else ()),**opt) for x in names]; w=max(r.shape[1] for r in R); cv2.imwrite(out,np.vstack([np.pad(r,((0,4),(0,w-r.shape[1]),(0,0)),constant_values=255) for r in R]),[1,90])
