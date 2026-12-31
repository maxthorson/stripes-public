"""Which way his elbows and knees point, made steady over time.

pose.py chooses that direction from one posture alone. When a paw passes close under its own shoulder, or a limb is nearly straight, the choice
can swing right round between two pictures, and the whole forearm snaps. Here the directions of a clip are worked out first and then smoothed.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from pose import solve
SPAN=dict(wash_neck_l=.05,sleep_down=.12,sleep_wake=.12,sleep_idle2=.12)      # seconds. Measured on the leaps, gaits and sleep too: their jolts come from elsewhere, so they are left alone


def steady(c,S):
    by=SPAN.get(c.name)
    if not by: return S
    P=[]
    for s in S: info={'poles':{},'loose':True}; solve(s,info); P.append(info['poles'])
    T=np.arange(len(S))/c.fps; loop=c.kind=='loop'; k=np.ones(len(S)) if loop else np.clip(np.minimum(T,T[-1]-T)/.15,0,1); k=(k*k*(3-2*k))[:,None]
    for p in P[0]:
        a=np.array([x[p] for x in P]); b=gaussian_filter1d(a,by*c.fps,axis=0,mode='wrap' if loop else 'nearest'); b=a+(b-a)*k; b/=np.linalg.norm(b,axis=1)[:,None]+1e-9
        for s,v in zip(S,b): s[p+'_p']=v
    return S
