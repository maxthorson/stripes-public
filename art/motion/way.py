"""Search for the way his forepaws take under him, and when his breast follows, in the clips of rest.TUNE.

    way.py SECONDS NAME...     prints the best offsets
"""
import sys,time,json,os; sys.dont_write_bytecode=True
import numpy as np, mend, clips, rest
from room import overlap,fleshed
from pose import solve,REST,PAWS
W0={PAWS[p][-1]:REST[PAWS[p]][3] for p in ('fl','fr')}; A0={PAWS[p][-1]:REST[PAWS[p]][1] for p in ('fl','fr')}
from multiprocessing import get_context
WIN=dict(sleep_down=[(.3,3.6)],sleep_wake=[(.6,3.6)],sleep_idle2=[(1.1,4.2),(6.1,9.2)])
def cost(n,v,lim=1e9,full=False):
    rest.TUNE[n]=list(v); rest.LATER[:]=[6.,11.] if n=='sleep_idle2' else rest.LATER; c=clips.ALL[n](); c.fps=15 if full else 8
    try: S=c.states()
    except AssertionError: return 1e9        # times out of order
    T=np.array(c.T); o=0; W=(0,)
    I=np.concatenate([np.nonzero((T>=a)&(T<=b))[0][::1] for a,b in WIN[n]]); np.random.default_rng(1).shuffle(I); e=.15*(np.asarray(v)**2).sum()
    for i in I:
        info={}; B=solve(S[i],info)
        for a,b in info.get('missed',{}).values(): o+=(.6*max(0,b-2)**2+.03*max(0,a-6)**2)*(14/len(I))      # a joint at its stop: the paw cannot be where it is asked to be
        if o+e>lim: return o+e
        M=fleshed(S[i])
        for q in 'lr': o+=.25*max(0,72-np.linalg.norm(B[f'hand_{q}'][:3,:3]@W0[q]+B[f'hand_{q}'][:3,3]-B[f'upperarm_{q}'][:3,:3]@A0[q]-B[f'upperarm_{q}'][:3,3]))**2*(14/len(I))      # close under its own shoulder a paw makes the elbow swing round
        for p in ('fr','fl','hl','hr'):
            d,l,_=overlap(S[i],p,False,M)
            o+=(max(0,d-7)**2+max(0,l-7)**2)*(14/len(I)); W=max(W,(d,round(float(T[i]),2),p))
        if o+e>lim: return o+e
    return (float(o+e),W) if full else o+e
def run(a):
    n,seed,sec=a; g=np.random.default_rng(seed); s0=time.time(); v=np.array(FOUND.get(n,[0.]*24)); b=cost(n,v); s=.4 if n in FOUND else 1.; k=0
    while time.time()-s0<sec:
        u=v+g.normal(size=24)*s*(g.random(24)<.3); q=cost(n,u,b); k+=1
        if q<b: v,b=u,q; s=min(1.6,s*1.15)
        else: s=max(.12,s*.985)
    return float(b),k,v.round(2).tolist()
KEEP='build/way.json'; FOUND=json.load(open(KEEP)) if os.path.exists(KEEP) else {}
if __name__=='__main__':
    sec=float(sys.argv[1]); N=sys.argv[2:]; J=[(n,s,sec) for n in N for s in range(15//len(N))]
    for n in N: mend.WAYS.pop(n,None)
    with get_context('fork').Pool(15) as P: R=P.map(run,J,chunksize=1); F=P.starmap(cost,[(n,v,1e9,True) for n in N for v in ([0.]*24,min(r for r,j in zip(R,J) if j[0]==n)[2])],chunksize=1)
    for m,n in enumerate(N): B=sorted(r for r,j in zip(R,J) if j[0]==n); print(n,[(round(b[0]),b[1]) for b in B],'before',F[2*m],'after',F[2*m+1]); print('  ',B[0][2],flush=True); FOUND[n]=B[0][2]
    json.dump(FOUND,open(KEEP,'w'))
