"""No limb jumps from one way of holding itself to another.

Near a joint's stop there can be two ways to the same place, and from one picture to the next the better one can change. Where that
happens the angles themselves are carried over from one to the other. Every angle in between lies inside the same stops, so he
never passes one on the way.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
KICK=9.      # degrees by which one picture may differ from the middle of its neighbours, at 30 a second
SPAN=.075    # seconds
FLIP,BRIEF=30.,.2      # degrees from one picture to the next, and seconds it lasts


def calm(c,S,infos):
    """Writes PAW_a into the states that need it. Returns their numbers."""
    n=len(S); loop=c.kind=='loop'; mode='wrap' if loop else 'nearest'; did=set()
    if n<8: return did
    for p in infos[0].get('angles',{}):
        near=maximum_filter1d(np.array([p in i.get('missed',{}) for i in infos],float),7,mode=mode)
        if not near.any(): continue
        A=np.array([i['angles'][p] for i in infos])
        f=1      # a way taken for a moment only, and left again, was no better: he keeps to the one before and after
        while f<n-1:
            if near[f] and np.abs(A[f]-A[f-1]).max()>FLIP:
                g=next((g for g in range(f+1,min(n,f+2+int(BRIEF*c.fps))) if np.abs(A[g]-A[f-1]).max()<FLIP*.35*(g-f+1)),None)
                if g:
                    for k in range(f,g): A[k]=A[f-1]+(A[g]-A[f-1])*(k-f+1)/(g-f+1); S[k][p+'_a']=A[k]; did.add(k)
                    f=g; continue
            f+=1
        for _ in range(3):
            B=np.concatenate([A[-1:],A,A[:1]]) if loop else np.concatenate([A[:1],A,A[-1:]]); k=np.abs(B[2:]-2*B[1:-1]+B[:-2]).max((1,2))*(c.fps/30)**2/2*(near>0)
            if not loop: k[:2]=k[-2:]=0
            if k.max()<KICK: break
            w=maximum_filter1d((k>KICK).astype(float),2*int(.13*c.fps)+1,mode=mode); w=np.clip(gaussian_filter1d(w,.05*c.fps,mode=mode)*1.15,0,1)
            if not loop: t=np.minimum(np.arange(n),np.arange(n)[::-1])/c.fps; w=w*np.clip(t/.12,0,1)
            A=A+(gaussian_filter1d(A,SPAN*c.fps,axis=0,mode=mode)-A)*w[:,None,None]
            for f in np.nonzero(w>1e-3)[0]: S[f][p+'_a']=A[f]; did.add(int(f))
    return did
