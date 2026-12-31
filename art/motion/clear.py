"""clear.py SECONDS TROT|RUN|STALK: finds how a gait's forelegs swing past his belly without going through it.

Searches the numbers of gaits.Past, with a price on every change, and prints them.
"""
import sys,time
import numpy as np
import gaits as g_
from gaits import Past
from pose import *
from room import overlap
from multiprocessing import get_context
def gait(n):
    if n=='STALK': import clips,mood; g=mood.STALK
    else: g=getattr(g_,n)
    return (g.g,np.r_[g.v,g.w]) if hasattr(g,'v') else (g,np.zeros(37))
PRICE=1/np.r_[5.,9.,10.,8.,3.,8.,np.full(10,14.),np.full(7,22.),np.full(7,14.),np.full(7,16.)]
def cost(g,v,all_=False):
    o=Past(g,v[:16],v[16:]); D=[overlap(o((u+g.phase[p])%1),p)[0] for p in ('fl','fr') for u in (np.arange(20)/20 if all_ else (.43,.49,.55,.61,.67,.74))]; e=np.r_[v[6:16],v[6]]; w=v[16:].reshape(3,7)
    c=sum(max(0,d-5.5)**2 for d in D)+2*((v*PRICE)**2).sum()+.02*(np.diff(e)**2).sum()+.012*(np.diff(w,axis=1)**2).sum(); return (c,max(D),np.round(D,1)) if all_ else c
def run(a):
    n,sec,seed=a; g,v=gait(n); r=np.random.default_rng(seed); b=cost(g,v); sc=.8; end=time.time()+sec; k=0
    while time.time()<end:
        u=v+r.normal(size=37)*sc/PRICE*(r.random(37)<.25); u[0]=np.clip(u[0],-2,9); c=cost(g,u); k+=1
        if c<b: v,b=u,c; sc=min(1.2,sc*1.15)
        else: sc=max(.12,sc*.985)
    return b,k,v
if __name__=='__main__':
    sec=float(sys.argv[1]); m=12//len(sys.argv[2:])
    with get_context('fork').Pool(12) as P: R=P.map(run,[(n,sec,s) for n in sys.argv[2:] for s in range(m)],chunksize=1)
    for i,n in enumerate(sys.argv[2:]):
        b,k,v=min(R[i*m:i*m+m],key=lambda x:x[0]); w=cost(gait(n)[0],v,True); print(n,k,'tries; cost',round(w[0]),'deepest',round(w[1],1)); print('  ',v[:16].round(1).tolist()); print('  ',v[16:].round(1).tolist())
