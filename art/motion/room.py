"""Room for a bent leg: turns elbows and knees out just enough that the skin stays outside the body.

The paws keep their places. For each leg the clip is sampled, a few turns are tried at each moment,
and the smoothest run through them that clears the body is laid over the pose. The first and last
frame keep the shared posture.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from timeline import *
AIM=6.            # mm of skin overlap that his fur hides anyway
TURNS=dict(f=(8,0,-8,-16,-24,-32,-42,-52),h=(-10,0,10,20,30,40))


def fleshed(s):
    import touch as t
    M=solve(s); B_=pose.melted(M); return M,rig.skin(t.P,t.W,np.array([B_[n] for n in rig.NAMES]))
def overlap(s,p,loaf=False,flesh=None):
    """Skin of one leg inside the trunk or its neighbours, and its deepest point under the floor, mm."""
    import touch as t
    M,k=flesh or fleshed(s); q=t.SHIN[p]; b=[f'{x}_{p[1]}' for x in ({'h':('thigh','shin'),'f':('upperarm','forearm')}[p[0]])]
    j=[(M[n]@np.r_[BONES[n][e],1])[:3] for n,e in ((b[0],1),(b[0],2),(b[1],2))]; slack=t.FOLD*float(np.clip((80-included(*j))/25,0,1))
    up=lambda v,fore:v[k[v,2]>t.UNDER] if loaf and fore else v      # what the breast lies on may be inside it
    F=p[0]=='f'; d=max(0,t.depth(k,up(q,F),t.BODY[p],AIM+slack)-slack); d=max(d,t.depth(k,up(t.PAWV[p],True),t.BODY[p],AIM))
    for o in PAWS:
        if o!=p: O=o[0]=='f'; d=max(d,t.depth(k,up(t.LIMBV[p],F and O),t.TUBE[o],AIM),t.depth(k,up(t.LIMBV[o],F and O),t.TUBE[p],AIM))
    f=k[t.UPPER[p]|t.LIMB[p]]; low=-(f[:,2]-np.array([floor_at(y) for y in f[:,1]]) if pose.LEDGE else f[:,2]).min(); return d,low,j[1]


CLOSE=(24,16)          # turns inward, tried only for clips with `tuck`
def aside(s,p):
    """How far an elbow stands out from the middle of his chest, mm."""
    M=solve(s); return abs((np.linalg.inv(M['withers'])@M[f'upperarm_{p[1]}']@np.r_[BONES[f'upperarm_{p[1]}'][2],1])[0])


def make_room(c,S,every=.066,legs=PAWS):
    """Adds to PAW_j of the states in S. Returns what it did, for the record."""
    over=lambda s,p:overlap(s,p,'loaf' in c.name); every=.034 if getattr(c,'tuck',False) else every; n=len(S); loop=c.kind=='loop'; I=np.unique(np.linspace(0,n-1,max(5,int(np.ceil(c.length/min(every,c.length/12)))+1)).round().astype(int))
    if len(I)>150: I=np.unique(np.linspace(0,n-1,150).round().astype(int))
    did={}; aim=getattr(c,'aim',AIM)
    for p in legs:
        base=[over(S[i],p) for i in I]; d0=np.array([b[0] for b in base]); under=np.array([b[1] for b in base])>8.      # an elbow or knee pushed through the floor turns out too
        tuck=getattr(c,'tuck',False) and p[0]=='f'      # with `tuck` the elbow also comes in along the ribs wherever there is space
        if d0.max()<=aim+1 and not under.any() and not tuck: continue
        T=(CLOSE if tuck else ())+TURNS[p[0]]; m=len(T); z=T.index(0); need=np.convolve((d0>aim)|under,np.ones(3),'same')>0; C=np.zeros((len(I),m)); J=np.zeros((len(I),m,3))
        for a,i in enumerate(I):
            for b,x in enumerate(T):
                if x and not need[a] and not tuck: C[a,b]=d0[a]; J[a,b]=base[a][2]; continue
                if x: s=copy(S[i]); s[p+'_j'][0]+=x; d,low,j=over(s,p)
                else: d,low,j=base[a]
                C[a,b]=max(0,d-aim)**2*1.+max(0,low-7)**2+(x/14.)**2*(.1 if tuck else .5); J[a,b]=j
                if tuck: s=copy(S[i]); s[p+'_j'][0]+=x; w=aside(s,p); C[a,b]+=(max(0,w-58)/10.)**2+(max(0,38-w)/6.)**2+2*max(0,d-aim+1.5)**2+(4*max(0,low+2)**2 if pose.LEDGE else 0)
        fixed=not loop or c.kind=='loop' and c.start is not None and not c.fn
        pin=np.full(m,1e6); pin[z]=0
        if fixed: C[0]+=pin; C[-1]+=pin*(1 if not loop else 1e-3)
        step=np.array([[(x-y)**2 for y in T] for x in T])/90.; cost=C[0].copy(); back=[]
        for a in range(1,len(I)): dt=(I[a]-I[a-1])/c.fps; t=cost[:,None]+step*(.066/dt); k=t.argmin(0); back.append(k); cost=t[k,range(m)]+C[a]
        k=[int(cost.argmin())]; [k.append(int(b[k[-1]])) for b in back[::-1]]; v=np.array([T[x] for x in k[::-1]],float)
        w=PchipInterpolator(I,v)(np.arange(n)); w=gaussian_filter1d(w,(.05 if tuck else .07)*c.fps,mode='wrap' if loop else 'nearest')
        if fixed: t=np.arange(n)/c.fps; w=w*ease(np.minimum(1,np.minimum(t,(n if loop else n-1)/c.fps-t)/(.5 if loop else .12)))
        for s,x in zip(S,w): s[p+'_j'][0]+=x
        did[p]=(float(d0.max()),float(max(over(S[i],p)[0] for i in I)),float(v[abs(v).argmax()]))
    return did
