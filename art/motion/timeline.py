"""Keys, steps and overlays that turn states into a clip.

A planted paw has no key: it stays where its last step left it, so it cannot slide.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import os,pose,soften
from pose import *
LOOSE=int(os.environ.get('LOOSE','1'))
SOFT=('pel','back','chest','neck','head','tail')


def ease(u): u=np.clip(u,0,1); return u*u*u*(10-15*u+6*u*u)
def copy(s): return {k:v.copy() for k,v in s.items()}
def changed(s,**ch):
    """A state with some values replaced. None keeps a component."""
    s=copy(s)
    for k,v in ch.items():
        v=np.atleast_1d(np.array([np.nan if x is None else x for x in np.atleast_1d(np.array(v,object))],float)); a=s[k]; m=~np.isnan(v); a[:len(v)][m]=v[m]
    return s


FLIP=dict(pel=[-1,1,1,1,-1,-1],back=[1,-1,-1],chest=[1,-1,-1],neck=[1,-1,-1],head=[1,-1,-1],tail=[-1,1]*3,soft=[-1,1,1]*2)
PAWFLIP=[-1,1,1,-1,1,-1,1]
def mirror(s):
    """The same posture the other way round."""
    o=copy(s)
    for k,v in s.items():
        if k in FLIP: o[k]=v*FLIP[k]
        elif k[:2] in PAWS: q=k[0]+'lr'['rl'.index(k[1])]+k[2:]; o[q]=v*PAWFLIP if len(v)==7 else v.copy()
    o['ear_l'],o['ear_r']=s['ear_r'].copy(),s['ear_l'].copy(); o['lid']=s['lid'][::-1].copy()
    fix=s['fix'].reshape(18,3)*[1,-1,-1]; o['fix']=fix.ravel(); return o


class Clip:
    def __init__(c,name,start,to=None,kind='once',fps=30,tags=(),blur=.045,**more):
        c.name=name; c.start=copy(start); c.frm=more.pop('frm',None); c.to=to; c.kind=kind; c.fps=fps; c.tags=list(tags); c.blur=blur; c.more=more
        c.keys={k:[(0.,v.copy())] for k,v in c.start.items()}; c.steps=[]; c.over=[]; c.last=[]; c.events=[]; c.now=copy(start); c.length=0.; c.rootkeys=[(0.,np.zeros(4))]; c.exits=None; c.stride=0.; c.fn=None; c.duty=None; c.air=[]; c.flip=False; c.ledge=None; c.make_room=True
    def hold(c,t,*names):
        """Pin channels at their present value at time t, so the next key starts from there."""
        for k in names or list(c.keys):
            if c.keys[k][-1][0]<t-1e-6: c.keys[k].append((t,c.keys[k][-1][1].copy()))
        c.length=max(c.length,t); return c
    def bind(c,**ch):
        """Set a channel from the first frame on, for one that has no weight yet."""
        for k,v in ch.items(): c.keys[k]=[(0.,np.array(v,float))]; c.now[k]=np.array(v,float)
        return c
    def key(c,t,**ch):
        for k,v in ch.items(): c.now=changed(c.now,**{k:v}); c.keys[k].append((t,c.now[k].copy()))
        c.length=max(c.length,t); return c
    def go(c,t0,t1,**ch): c.hold(t0,*ch); return c.key(t1,**ch)
    def pose(c,t0,t1,state,skip=(),lag={}):
        """Everything but the paws eases to a state; lag shifts a channel in time."""
        for k,v in state.items():
            if k in PAWS or k in skip: continue
            d=lag.get(k,0.); w=c.keys[k][-1][1]
            if np.allclose(w,v): continue
            c.hold(t0+d,k); c.keys[k].append((t1+min(d,0),v.copy())); c.now[k]=v.copy()
        c.length=max(c.length,t1); return c
    def step(c,paw,t0,t1,to,lift=24.,curl=None):
        """One paw leaves the floor at t0 and is put down at t1."""
        a=c.now[paw].copy(); b=changed({'v':a},v=to)['v']; c.steps.append((paw,t0,t1,a,b,lift,curl if curl is not None else (26. if paw[0]=='h' else 42.))); c.now[paw]=b; c.length=max(c.length,t1); return c
    def path(c,paw,t0,*ks):
        """The paw goes from where it is through (time, target) points."""
        ks=[(t0,c.now[paw].copy())]+[(t,np.array(v,float)) for t,v in ks]; c.steps.append(('path',paw,ks)); c.now[paw]=ks[-1][1].copy(); c.length=max(c.length,ks[-1][0]); return c
    def settle(c,paw,t0,t1,lift):
        """Heel or wrist sinks (or lifts) behind toes that stay where they are."""
        c.steps.append(('settle',paw,t0,t1,lift-c.now[paw][4])); c.now[paw]=c.now[paw].copy(); c.now[paw][4]=lift; return c
    def root(c,t,x,f,yaw=0,z=0): c.rootkeys.append((t,np.array([x,f,yaw,z],float))); return c
    def wave(c,fn): c.over.append(fn); return c
    def after(c,fn): c.last.append(fn); return c          # fn(times, states) once his weight has settled: contacts belong here
    def event(c,t,n): c.events.append((t,n)); return c

    def states(c):
        from steady import steady
        return steady(c,c.postures())
    def postures(c):
        if LOOSE and c.kind!='loop' and not c.fn and not getattr(c,'longer',0) and c.more.get('to_phase') is None: c.longer=1; c.length+=soften.SETTLE*getattr(c,'loose',1.)
        n=int(round(c.length*c.fps)); N=n if c.kind=='loop' else n+1; T=np.arange(N)*c.length/n; c.fps=n/c.length; c.T=T; tr={}
        if c.fn: return [c.fn(t/c.length) for t in T]
        for k,ks in c.keys.items():
            t=np.array([a for a,_ in ks]); v=np.array([b for _,b in ks]); assert (np.diff(t)>0).all(),(c.name,k,t)
            tr[k]=PchipInterpolator(np.r_[t[0]-1,t,t[-1]+1],np.r_[v[:1],v,v[-1:]])(T) if len(t)>1 else np.repeat(v,N,0)
        for k in SOFT:
            if np.ptp(tr[k],axis=0).max()>0 and c.blur: pad=int(c.fps*c.blur*5)+1; a=tr[k]; mode='wrap' if c.kind=='loop' else 'nearest'; b=gaussian_filter1d(a,c.blur*c.fps,axis=0,mode=mode); e=np.minimum(1,np.minimum(T,(T[-1]-T) if c.kind!='loop' else 9)/.12)[:,None] if c.kind!='loop' else 1; tr[k]=a+(b-a)*ease(e)
        for op in c.steps:
            if op[0]=='settle': _,p,t0,t1,d=op; tr[p]=tr[p].copy(); tr[p][:,4]+=d*ease((T-t0)/(t1-t0)); continue
            if op[0]=='path': _,p,ks=op; t=np.array([k[0] for k in ks]); v=np.array([k[1] for k in ks]); v=PchipInterpolator(np.r_[t[0]-1,t,t[-1]+1],np.r_[v[:1],v,v[-1:]])(np.clip(T,t[0]-1,t[-1]+1)); tr[p]=np.where((T>=t[0])[:,None],v,tr[p]); continue
            p,t0,t1,a,b,lift,curl=op
            # The heel peels off before the toes leave, and the paw comes down toes first.
            u=np.clip((T-t0)/(t1-t0),0,1); w=ease(u)[:,None]; v=a+(b-a)*w; pre=min(.35*(t1-t0),t0); h=np.clip((T-t0+pre)/(t1-t0+pre),0,1)
            v[:,2]+=lift*np.sin(np.pi*u**.85)**1.8*(u<1); v[:,4]+=curl*np.sin(np.pi*h**.95)**2; v[:,6]+=curl*.9*np.sin(np.pi*h**.85)**2
            tr[p]=np.where((T>=t0-pre)[:,None],v,tr[p])
        S=[{k:tr[k][i].copy() for k in tr} for i in range(N)]
        for i,s in enumerate(S):
            for fn in c.over: fn(T[i],s)
        if LOOSE: S=soften.apply(c,S)
        for fn in c.last: fn(T,S)
        import mend; mend.apply(c,T,S)
        if c.flip: S=[mirror(s) for s in S]
        g=[s['ground'].any() for s in S]
        if any(g):
            G=[rest_on_floor(s) if on else s for s,on in zip(S,g)]; d=np.array([a['pel'][[2,3]]-b['pel'][[2,3]] for a,b in zip(G,S)]); mode='wrap' if c.kind=='loop' else 'nearest'; d2=gaussian_filter1d(d,.05*c.fps,axis=0,mode=mode)
            if c.kind!='loop': e=ease(np.minimum(1,np.minimum(T,T[-1]-T)/.12))[:,None]; d2=d+(d2-d)*e
            for s,x in zip(S,d2): s['pel'][[2,3]]+=x
        return S
    def roots(c):
        t=np.array([a for a,_ in c.rootkeys]); v=np.array([b for _,b in c.rootkeys])
        if callable(getattr(c,'rootfn',None)): return np.array([np.r_[c.rootfn(x),0,0][:4] for x in c.T])
        return PchipInterpolator(np.r_[t[0]-1,t,t[-1]+1],np.r_[v[:1],v,v[-1:]])(c.T) if len(t)>1 else np.zeros((len(c.T),4))
    def cross(c,edge,rise):
        """This clip goes over a floor edge `edge` mm ahead, to a floor `rise` mm higher."""
        c.ledge=(float(edge),0.,float(rise)); c.more=dict(c.more,edge=edge/10,rise=rise/10); return c
    def bake(c):
        pose.LEDGE=c.ledge
        S=c.states(); c.room={}
        if c.make_room:
            from room import make_room; c.room=make_room(c,S)
        R=c.roots()*([-1,1,-1,1] if c.flip else 1); c.info=[]; W=[]
        for s in S: i={}; W.append(matrices(solve(s,i))); c.info.append(i)
        from calm import calm
        for f in calm(c,S,c.info): W[f]=matrices(solve(S[f]))
        c.world=np.array(W); c.S=S; c.R=R; inv=[]
        for x,f,y,z in R: m=np.eye(4); m[:3,:3]=turn(0,y,0); m[:3,3]=[x,f,z]; inv.append(np.linalg.inv(m))
        c.A=np.einsum('fij,fbjk->fbik',np.array(inv),c.world); c.planted=c.contact(); return c
    def contact(c):
        """When each paw bears weight: still, on the floor and in the world's frame."""
        out={}; N=len(c.T); lying=any(str(x).startswith('prop') for x in (c.frm,c.to,c.name))      # on one hip the paws lie on their sides, so the tip of a toe is higher
        for p in PAWS:
            v=np.array([s[p] for s in c.S]); w=np.array([s[p+'_w'].max() for s in c.S]); j=NAMES.index({'h':'toes_','f':'fingers_'}[p[0]]+p[1]); e=np.array([(m@np.r_[REST[PAWS[p]][-1],1])[:3] for m in c.world[:,j]])
            if c.stride: e=e+np.outer(np.arange(N)/N*c.stride,[0,1,0])
            still=np.linalg.norm(np.gradient(e,axis=0),axis=1)*c.fps<9; on=still&(e[:,2]-np.array([floor_at(y) for y in e[:,1]])<(24 if lying else 7))&(w<1e-3)&(lying|(np.array([abs(s['pel'][5]) for s in c.S])<50)); L=[]; i=0; den=N if c.kind=='loop' else max(N-1,1)
            while i<N:
                if on[i]:
                    j=i
                    while j+1<N and on[j+1]: j+=1
                    if j-i>=2: L.append([round(i/den,4),round(min(1,(j+(1 if c.kind=='loop' and j==N-1 else 0))/den),4)])
                    i=j+1
                else: i+=1
            out[p]=L
        return out
