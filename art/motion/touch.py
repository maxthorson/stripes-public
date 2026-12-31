"""What bone checks cannot see: skin inside skin, limbs and tail that hover, reach, balance, elbow and knee speed.

Used by check.py on the exported matrices. Every length is mm on the skin of the light cat, without its coat.
"""
from clips import *; from pose import LIGHT; from skeleton import included; from scipy.spatial import cKDTree,ConvexHull
P,F,W,PART=LIGHT['points'],LIGHT['faces'].copy(),LIGHT['weights'],LIGHT['part']; BN=np.array(rig.NAMES); OWN=BN[W.argmax(1)]; SKIN=PART<2
_f=F[(PART[F]==1).all(1)]; _c=P[_f].mean(1); _n=np.cross(P[_f[:,1]]-P[_f[:,0]],P[_f[:,2]]-P[_f[:,0]]); _mid=HEAD+np.array([0,-6.,-6.]); _bad=((_c-_mid)*_n).sum(1)<0; _i=np.nonzero((PART[F]==1).all(1))[0]; F[_i[_bad]]=F[_i[_bad]][:,::-1]      # half of the head was mirrored
F=F[SKIN[F].all(1)]
LOW={'h':('foot','toes'),'f':('hand','fingers')}; MID={'h':('shin','calf'),'f':('forearm','bicep')}; UP={'h':('thigh','quad','ham'),'f':('upperarm','triceps','blade')}
def owned(names): return np.isin(OWN,names)&SKIN
LIMB={p:owned([f'{b}_{p[1]}' for b in LOW[p[0]]+MID[p[0]]]) for p in PAWS}; PAWV={p:np.nonzero(owned([f'{b}_{p[1]}' for b in LOW[p[0]]]))[0] for p in PAWS}
UPPER={p:owned([f'{b}_{p[1]}' for b in UP[p[0]]]) for p in PAWS}; TAILV=[v for v in (np.nonzero(owned([f'tail{i}']))[0] for i in range(1,10)) if len(v)]
SHIN={p:np.nonzero(owned([f'shin_{p[1]}',f'calf_{p[1]}']))[0] for p in PAWS}; SHIN.update({p:np.nonzero(owned([f'forearm_{p[1]}',f'bicep_{p[1]}']))[0] for p in ('fl','fr')}); LIMBV={p:np.nonzero(LIMB[p])[0] for p in PAWS}
FOLD=16.      # a fully folded calf or forearm sinks this far into his soft belly or breast, as in his sitting and loaf photos; an open one may not
UNDER=65.     # in loaf clips a paw or foreleg lower than this may be inside the breast or haunch that lies on it; `seen` proves that no camera finds the forelegs
CORE=SKIN&~np.char.startswith(OWN,'tail')
for p in PAWS: CORE&=~LIMB[p]&~UPPER[p]
MUZZLE=np.nonzero((PART==1)&(P[:,1]>HEAD[1]+34)&(P[:,2]<HEAD[2]-2)&(abs(P[:,0])<16))[0]; MUZZLE=MUZZLE[np.argsort(-P[MUZZLE,1])[:40]]
RIBS=np.nonzero(CORE&np.isin(OWN,['lumbar1','lumbar2','thorax1','thorax2','belly','pelvis','withers'])&(PART==0)&(P[:,1]<150))[0]; RUFF=np.nonzero(CORE&np.isin(OWN,['withers','thorax2','chest','neck1','neck2'])&(PART==0)&(P[:,2]<300))[0]
EARV={s:np.nonzero(PART==k)[0] for s,k in (('l',2),('r',3))}


def surface(m): f=F[m[F].sum(1)>=2]; return f,np.unique(f)
BODY={p:surface(CORE|UPPER[{'h':'f','f':'h'}[p[0]]+p[1]]|UPPER[p[0]+'lr'['rl'.index(p[1])]]|UPPER[{'h':'f','f':'h'}[p[0]]+'lr'['rl'.index(p[1])]]) for p in PAWS}
TUBE={p:surface(LIMB[p]) for p in PAWS}; TRUNK=surface(CORE&(PART==0)|sum(UPPER.values())>0); ALLLIMB=surface(sum(LIMB.values())>0)


def winding(q,v,f):
    """How many times the surface goes round each point (1 inside, 0 outside); open ends hardly matter."""
    a,b,c=[v[f[:,k]][None]-q[:,None] for k in range(3)]; la,lb,lc=[np.sqrt((x*x).sum(-1)) for x in (a,b,c)]
    d=np.einsum('ijk,ijk->ij',a,np.cross(b,c)); e=la*lb*lc+(a*b).sum(-1)*lc+(b*c).sum(-1)*la+(c*a).sum(-1)*lb; return np.arctan2(d,e).sum(1)/(2*np.pi)
try:        # the same sum compiled, about ten times as fast (pip install numba)
    from numba import njit
    @njit(cache=True,fastmath=True)
    def _wound(q,v,f):
        out=np.zeros(len(q))
        for n in range(len(q)):
            x,y,z=q[n]; t=0.
            for k in range(len(f)):
                i,j,l=f[k]; ax=v[i,0]-x; ay=v[i,1]-y; az=v[i,2]-z; bx=v[j,0]-x; by=v[j,1]-y; bz=v[j,2]-z; cx=v[l,0]-x; cy=v[l,1]-y; cz=v[l,2]-z
                la=np.sqrt(ax*ax+ay*ay+az*az); lb=np.sqrt(bx*bx+by*by+bz*bz); lc=np.sqrt(cx*cx+cy*cy+cz*cz)
                t+=np.arctan2(ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx),la*lb*lc+(ax*bx+ay*by+az*bz)*lc+(bx*cx+by*cy+bz*cz)*la+(cx*ax+cy*ay+cz*az)*lb)
            out[n]=t/(2*np.pi)
        return out
    slow_winding=winding
    def winding(q,v,f): return _wound(np.asarray(q,'f8'),np.asarray(v,'f8'),np.asarray(f,'i8'))
except ImportError: pass


def depth(s,i,surf,least=4.,most=60.):
    """Deepest that skin points i lie inside a surface, or 0 if no deeper than `least`."""
    f,u=surf; v=s[u]; q=s[i]; lo,hi=v.min(0),v.max(0); q=q[((q>lo)&(q<hi)).all(1)]
    if not len(q): return 0.
    d,i=cKDTree(v).query(q); k=d>least
    if not k.any(): return 0.
    t=s[f]; g=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n=np.stack([np.bincount(f.ravel(),np.repeat(g[:,j],3),len(s)) for j in range(3)],1); k&=((v[i]-q)*n[u][i]).sum(1)>0; q=q[k]; d=d[k]; o=np.argsort(-d)
    for k in range(0,len(o),6):         # deepest first, so the first one found inside is the answer
        j=o[k:k+6]; w=abs(winding(q[j].astype('f'),s.astype('f'),f))>.55
        if w.any(): return float(min(d[j][w].max(),most))
        if k>=60: return 0.
    return 0.


# Mass of each part from its flesh, for the balance over his paws.
def _mass():
    m={}
    for n,(p,a,b,(r0,r1)) in BONES.items(): r=(r0+r1)/2*(.8 if n in SPINE_NAMES else 1); m[n]=r*r*np.linalg.norm(b-a)*(1.3 if n=='head' else 1)
    t=sum(m.values()); return {n:x/t for n,x in m.items()}
MASS=_mass(); MID_={n:(b[1]+b[2])/2 for n,b in BONES.items()}
FLOORED=('prop','prop_r','sit','lie','loaf','loaf_paw','crouch','side','back','sleep')
WASH=dict(wash_paw='paw',wash_paw2='paw',wash_flank='ribs',wash_chest='ruff',wash_face='paw',wash_face2='paw',wash_neck='paw',wash_side='paw',wash_breast='ruff',wash_leg='leg',wash_shoulder='shoulder',stand_idle2='shoulder',sit_idle2='shoulder',lie_idle2='forearm')


def outside(p,pts):
    """Distance from p to the convex hull of pts (2D), 0 inside."""
    if len(pts)<2: return 99.
    try: h=pts[ConvexHull(pts,qhull_options='QJ').vertices]
    except Exception: h=pts
    a=h; b=np.roll(h,-1,0); e=b-a; t=np.clip(((p-a)*e).sum(1)/np.maximum((e*e).sum(1),1e-9),0,1); d=np.linalg.norm(p-a-t[:,None]*e,axis=1).min(); x=e[:,0]*(p[1]-a[:,1])-e[:,1]*(p[0]-a[:,0]); return 0. if (x>=0).all() or (x<=0).all() else float(d)


def measure(n,d,names,Wd,fps,loop,step):
    """n: clip name, d: its entry in clips.json, Wd: world matrices (frames, bones, 4, 4)."""
    N=len(Wd); idx={x:i for i,x in enumerate(names)}; out=dict(hover=0.,inside=0.,muzzle=0.,reach=0.,lean=0.,joints=0.,seen=0.); note={}; loafs=('loaf','loaf_paw'); tucks=d['from'] in loafs or d['to'] in loafs
    def worst(k,v,t):
        if v>out[k]: out[k]=float(v); note[k]=t
    B=Wd[:,[idx[x] for x in rig.NAMES]]; hi=(lambda f:np.where((f-d['edge']*10)*1>0,d['rise']*10,0.)) if 'edge' in d else (lambda f:0*f)
    fl=(d['from'] in FLOORED,d['to'] in FLOORED); both=all(fl) or (loop and d['from'] in FLOORED); T=np.arange(N)/fps; S={}
    def at(i):
        if i not in S:
            S[i]=rig.skin(P,W,B[i]); h=Wd[i][idx['head']]
            for k in (2,3): S[i][PART==k]=P[PART==k]@h[:3,:3].T+h[:3,3]
        return S[i]
    frames=sorted(set(range(0,N,step))|{N-1})
    # skin inside skin
    for i in frames:
        s=at(i)
        def into(v,surf,note_,k='inside',slack=0.):
            x=depth(s,v,surf,max(4,out[k]+slack)) if len(v) else 0.; worst(k,max(0,x-slack),f'{note_}@{T[i]:.2f}')
        up=lambda v,p:v[s[v,2]>UNDER] if tucks and p[0]=='f' else v
        for p in PAWS:
            j=[(Wd[i][idx[f'{b}_{p[1]}']]@np.r_[BONES[f'{b}_{p[1]}'][e],1])[:3] for b,e in ((UP[p[0]][0]+'_',1),(UP[p[0]][0]+'_',2),(MID[p[0]][0]+'_',2)) for b in (b[:-1],)]
            into(PAWV[p][s[PAWV[p],2]>UNDER] if tucks else PAWV[p],BODY[p],f'{p} in body'); into(up(SHIN[p],p),BODY[p],f"{MID[p[0]][0]} {p} in body",slack=FOLD*float(np.clip((80-included(*j))/25,0,1)))
            for q in PAWS:
                if q!=p: into(up(LIMBV[p],p) if q[0]=='f' else LIMBV[p],TUBE[q],f'{p} in {q}')
        into(MUZZLE,TRUNK,'muzzle in trunk','muzzle'); into(MUZZLE,ALLLIMB,'muzzle in leg','muzzle')
    # what should rest does rest: whole loops in a floor posture, and the first and last frame of the others
    for i in frames:
        where=d['from'] if i==0 or loop else d['to'] if i==N-1 else None
        if not (where in FLOORED or both): continue
        s=at(i); z=np.array([s[v,2].min() for v in TAILV]); worst('hover',z[4 if where in ('crouch',None) or d['from']=='crouch' else 2:-1].max()*(1. if where else .6),f'tail@{T[i]:.2f}')
        if where in (None,'back'): continue
        hid=[] if where not in loafs else ['fl','fr'] if where=='loaf' else ['fr']
        if hid:
            import seen
            for v_,c in seen.seen(Wd[i],names=names)[0].items(): worst('seen',sum(c[p,k] for p in hid for k in ('paw','shin')),f'{v_}@{T[i]:.2f}')
        for p in PAWS:
            if p in hid: continue
            v=PAWV[p]; low=s[v,2].min()
            if low>10: o=SKIN&~LIMB[p]&~UPPER[p]; g=cKDTree(s[o]).query(s[v])[0].min(); low=min(low,g+8)
            if where in ('side','sleep') or p[0]=='h' or where!='sit': worst('hover',low,f'{p}@{T[i]:.2f}')
            if p[0]=='f' and where in ('lie','loaf','loaf_paw'): e=owned([f'forearm_{p[1]}',f'bicep_{p[1]}']); worst('hover',np.percentile(s[e,2],2),f'forearm {p}@{T[i]:.2f}')
        if where in ('loaf','loaf_paw','lie'): c=CORE&(PART==0)&(P[:,1]>60)&(P[:,1]<190); worst('hover',s[c,2].min(),f'chest@{T[i]:.2f}')
    # washing and sniffing reach what they are for
    base=n.rsplit('_',1)[0] if n[-2:] in ('_l','_r') else n
    for t,e in d.get('events',[]):
        i=int(round(t*(N if loop else N-1))); s=at(i); m=s[MUZZLE]
        if e=='lick':
            k=WASH[base]; q=n[-1] if n[-1] in 'lr' else 'l'; to=PAWV['f'+q] if k=='paw' else RIBS if k=='ribs' else np.nonzero(LIMB['h'+q]|UPPER['h'+q])[0] if k=='leg' else np.nonzero(LIMB['f'+q])[0] if k=='forearm' else np.r_[RIBS,RUFF,np.nonzero(UPPER['f'+q])[0]] if k=='shoulder' else RUFF; worst('reach',cKDTree(s[to]).query(m)[0].min(),f'lick@{T[i]:.2f}')
        if e=='sniff': worst('reach',max(0,m[:,2].min()-12),f'nose@{T[i]:.2f}')
    # balance: where the load meets the floor must lie between what touches it
    C=np.zeros((N,3))
    for b,m in MASS.items(): M=Wd[:,idx[b]]; C+=m*(M[:,:3,:3]@MID_[b]+M[:,:3,3])
    if not d['stride']:
        from scipy.ndimage import gaussian_filter1d as G1
        g=G1(C,.07*fps,axis=0,mode='wrap' if loop else 'nearest'); a=np.gradient(np.gradient(g,axis=0),axis=0)*fps*fps; v=np.linalg.norm(np.gradient(g,axis=0),axis=1)*fps
        for i in frames:
            if np.linalg.norm(a[i])>1500 or v[i]>220: continue
            s=at(i)[SKIN]; on=s[:,2]-hi(s[:,1])<11; h=C[i,2]-hi(C[i,1]); worst('lean',outside(C[i,:2]-h/9810*a[i,:2],s[on][:,:2]),f'@{T[i]:.2f}')
    # elbows and knees, seen from the trunk they hang on
    for p in PAWS:
        b=('thigh_' if p[0]=='h' else 'upperarm_')+p[1]; e=BONES[b][2]; w=Wd[:,idx[b]]; h=Wd[:,idx['pelvis' if p[0]=='h' else 'withers']]; q=w[:,:3,:3]@e+w[:,:3,3]; q=np.einsum('fji,fj->fi',h[:,:3,:3],q-h[:,:3,3]); v=np.linalg.norm(np.diff(q,axis=0),axis=1)*fps
        if len(v): worst('joints',v.max(),f"{'knee' if p[0]=='h' else 'elbow'} {p}@{T[v.argmax()]:.2f}")
    return out,note
