"""Detours: small bends in a paw's way so that legs pass the body and each other. Found once by search, kept in detours.json.

    mend.py NAME...     look for places where a leg goes through something, search a way round, write it down
"""
import json,sys
from pathlib import Path
import numpy as np
from timeline import *
FILE=Path(__file__).with_name('detours.json'); WAYS=json.loads(FILE.read_text()) if FILE.exists() else {}
SIG=np.array([16,16,12,18,18,14,10, 14,5,5.])


def bump(x,t,w): return float(ease((x-t+w)/w)*ease((t+w-x)/w))
def base_of(c):
    """A mirrored clip uses the detours of the one it mirrors."""
    n=c.name; return n[:-1]+'l' if c.flip and n.endswith('_r') else n
def add(s,p,d,k):
    b,h=s[p+'_w']; key=p+'_h' if h>.5 else p+'_b' if b>.5 else p
    for q,a in ((p,1-b-h),(p+'_b',b),(p+'_h',h)): 
        if q in s and a>.02: s[q][:]+=k*a*np.asarray(d[:7])
    s[p+'_j'][:]+=k*np.asarray(d[7:])
def apply(c,T,S):
    for p,t,w,d in WAYS.get(base_of(c),()):
        if c.kind!='loop': w=min(w,t,T[-1]-t)          # the shared poses at both ends stay exact
        if w<.08: continue
        for x,s in zip(T,S):
            k=bump(x,t,w)
            if k>0: add(s,p,d,k)


def spots(c,S):
    """(paw, time, half width) of every stretch in which a leg is too deep in something."""
    from room import overlap; out=[]; T=c.T; I=np.unique(np.linspace(0,len(S)-1,min(len(S),max(12,int(c.length/.066)))).round().astype(int)); see={}      # 'floor' beyond 60 mm is the lower ground past a ledge, not a fault
    for p in PAWS:
        v=np.array([overlap(S[i],p,'loaf' in c.name)[:2] for i in I]); v[:,1]*=v[:,1]<60; see[p]=v; bad=(v[:,0]>LIMIT)|(v[:,1]>LOW)
        i=0
        while i<len(I):
            if bad[i]:
                j=i
                while j+1<len(I) and bad[j+1]: j+=1
                a,b=T[I[i]],T[I[j]]; (a+b)/2>.1 and (a+b)/2<T[-1]-.1 and out.append((p,(a+b)/2,(b-a)/2,float(v[i:j+1,0].max()),float(v[i:j+1,1].max()))); i=j+1
            else: i+=1
    return out,see
LIMIT,LOW=9.2,8.


def search(a):
    from room import overlap; p,t,half,T,S,loaf,seed=a; g=np.random.default_rng(seed); w=max(.26,half+.2); end=T[-1]; w=min(w,t,end-t)
    I=[i for i,x in enumerate(T) if abs(x-t)<=w*.95]; I=[I[k] for k in np.unique(np.linspace(0,len(I)-1,6).round().astype(int))]
    def cost(d,part=False):
        c=0; m=0; l=0
        for i in I:
            k=bump(T[i],t,w); s=copy(S[i]); add(s,p,d,k); o,low,_=overlap(s,p,loaf); low*=low<60; c+=max(0,o-6)**2+max(0,low-6.5)**2; m=max(m,o); l=max(l,low)
            if c>best[0]: return c,m,l
        return c+2.5*((d/SIG)**2).sum(),m,l
    best=(1e9,0,0); v=np.zeros(10); best=cost(v); first=best; sc=1.
    for n in range(130):
        if best[0]<2.5: break
        u=v+g.normal(size=10)*SIG*.8*sc*(g.random(10)<.45); q=cost(u)
        if q[0]<best[0]: v,best=u,q; sc=min(1.5,sc*1.2)
        else: sc=max(.15,sc*.975)
    return p,t,w,v,first,best


def main():
    import clips; from multiprocessing import get_context; jobs=[]; names=sys.argv[1:]
    with get_context('fork').Pool(8) as P:
        for n,(T,S,found) in zip(names,P.map(look_at,names,chunksize=1)):
            for p,t,h,o,l in found: jobs.append((n,(p,t,h,T,S,'loaf' in n,0)))
        R=P.map(search,[j for _,j in jobs],chunksize=1)
    for (n,_),(p,t,w,v,a,b) in zip(jobs,R):
        good=b[0]<a[0]*.8; print(n.ljust(14),p,f'{t:.2f}s +-{w:.2f}  inside {a[1]:.0f}->{b[1]:.0f}  floor {a[2]:.0f}->{b[2]:.0f}',v.round().astype(int).tolist() if good else 'nothing found')
        if good: WAYS.setdefault(n,[]).append([p,round(float(t),3),round(float(w),3),v.round(1).tolist()])
    now=json.loads(FILE.read_text()) if FILE.exists() else {}; now.update({n:WAYS[n] for n in names if n in WAYS}); WAYS.clear(); WAYS.update(now)      # another run may have written its own clips meanwhile
    FILE.write_text('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k,v in sorted(WAYS.items()))+'\n}\n')
def look_at(n):
    import clips; c=clips.ALL[n](); assert not c.flip,n; S=c.states()
    from room import make_room; make_room(c,S); return c.T,S,spots(c,S)[0]
if __name__=='__main__': main()
