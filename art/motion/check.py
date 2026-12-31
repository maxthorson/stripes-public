"""Measure every exported clip: check.py [NAME...]. Reads the .bin files and clips.json, as the game does.

bones   largest gap at any joint, mm (a bone that changed length opens one)
slide   how far a planted paw moves in the world, mm
scuff   fastest a paw moves while touching the floor and not listed as planted, mm/s (reported, gaits land moving)
floor   deepest skin below the floor, mm, and which part (up to 9 is a pad, elbow or haunch flattened by weight; a ledge's upright face allows 3)
clash   deepest overlap of limb, tail or head with another part beyond their flesh, mm
joint   knee, hock, elbow, wrist outside a cat's passive range (Jaeger 2007), degrees over
jerk    largest single-frame kick over the motion around it, mm at 30 fps
seam    loop: last-to-first step against its neighbours, mm. once: distance from the shared posture, mm
hover   tail, paw, foreleg or chest above what it should be resting on in a floor posture, mm
inside  deepest skin of a leg inside the skin of the trunk or another leg, mm (a folded calf or forearm may sink 16 into the belly or breast first)
muzzle  the same for his muzzle in the trunk or a leg, mm
reach   gap from the muzzle to the fur it licks, or from the nose to the floor it sniffs, mm
lean    how far his weight falls outside what touches the floor, unless he is speeding up hard, mm
seen    pixels (1.4 mm) of a tucked foreleg that show in any of eight views of a loaf; in loaf clips the hidden foreleg itself may sink into the breast
joints  fastest an elbow or knee moves against the trunk, mm/s
ledge   how deep his coat (skin pushed out 15 mm, paws left out) gets into the ledge in any frame, mm; for clips in MARK the ledge a jump would start from
skin    share of skin edges stretched past 2.2x or crushed under .25x, percent
"""
import json,struct,sys
from clips import *; import touch; from pose import LIGHT; from skeleton import included
P,F,W,PART=LIGHT['points'],LIGHT['faces'],LIGHT['weights'],LIGHT['part']; body=PART<2; E=np.unique(np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); E=E[body[E].all(1)]; L0=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); E=E[L0>2.5]; L0=L0[L0>2.5]
LIMIT=dict(bones=.6,slide=2.,floor=9.,clash=14.,joint=3.,jerk=20.,seam=1.,skin=1.0,hover=12.,inside=10.,melt=1.,muzzle=8.,reach=14.,lean=15.,joints=650.,seen=60.,ledge=0.)      # his coat is about 12 mm thick on the belly and legs, 15 on the flank
LOOSE=dict(sharpen=1.9,stretch_bow=1.3,climb_up=1.4,step_down=1.6,jump_up=2.4,jump_down=1.8,scratch_l=1.2,scratch_r=1.2,wash_paw_l=1.2,wash_paw_r=1.2)      # loose skin in the armpit and groin pulls out at full reach, under the fur
GAIT={x:0 for x in ('run_start_l','run_start_r','run_slow_l','run_slow_r','trot_run_l','trot_run_r','run_trot_l','run_trot_r')}; TROTS={x:0 for x in ('trot_start_l','trot_start_r','trot_slow_l','trot_slow_r')}
QUICK=dict(sharpen=4.,walk_b=1.1,trot=2.2,**{k:2.2 for k in TROTS},run=5.,run_b=5.,**{k:5. for k in GAIT},bat_l=1.6,bat_r=1.6,scratch_l=2.,scratch_r=2.,shake=2.,climb_up=4.,step_down=4.,jump_up=5.,jump_down=5.,jump=5.,pounce=5.)      # faster legs change speed faster
SWIFT=dict(sharpen=2.2,walk=1.4,walk_b=1.4,walk_c=1.4,walk_start=1.2,walk_stop_l=1.4,walk_stop_r=1.4,trot=2.3,**{k:2.35 for k in TROTS},run=2.9,run_b=2.9,**{k:2.9 for k in GAIT},scratch_l=1.3,scratch_r=1.3,shake=1.4,startle=1.3,climb_up=3.6,step_down=3.6,jump_up=4.2,jump_down=4.2,jump=4.2,pounce=4.2)      # elbows and knees of gaits and leaps; a hind leg that throws him 30 cm up opens its knee at about 2.2 m/s
FUR=15.; MARK=dict(stand_idle=1,stand_look=1,walk_stop_l=1,walk_stop_r=1)      # where the player stops before a jump: jump_up's edge
COATED=np.nonzero(body&~np.isin(np.array(rig.NAMES)[W.argmax(1)],[f'{b}_{s}' for b in ('foot','toes','hand','fingers') for s in 'lr']))[0]; CF=touch.F
def coat_in(B,e,h):
    """How far his coat is inside the ledge over the frames of B, mm, and where."""
    worst=(0.,0,0)
    for i in range(len(B)):
        s=rig.skin(P,W,B[i]); n=np.zeros_like(s); t=s[CF]; g=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); [np.add.at(n,CF[:,k],g) for k in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        q=np.vstack([(s+n*FUR)[COATED],s[COATED]]); d=np.minimum(max(0,h)-q[:,2],(q[:,1]-e)*np.sign(h)); d[q[:,2]<min(0,h)]=0; k=d.argmax()
        if d[k]>worst[0]: worst=(float(d[k]),i,int(COATED[k%len(COATED)]))
    return worst
for _s in 'lr':      # lying on one hip the free foreleg goes right up beside or behind the head: the armpit skin is drawn out (measured 1.6 to 2.1 %), and the elbow swings a little faster than in a step (measured to 700 deg/s; leaps reach 1700). Looseness only: slide, floor, clash and inside keep their limits
    LOOSE.update({f'prop_down_{_s}':2.2,f'prop_up_{_s}':2.,f'wash_face_{_s}':1.8,f'wash_face2_{_s}':2.6,f'wash_neck_{_s}':1.8,f'wash_paw2_{_s}':1.2}); SWIFT.update({f'prop_down_{_s}':1.1,f'wash_face2_{_s}':1.25,f'wash_paw_{_s}':1.1,f'wash_paw2_{_s}':1.25})
# The toy bout: he throws himself over his cheek (his weight falls outside his feet, that is the flop), hauls himself up over a paw that lies on the toy (which the balance test does not count as ground) and throws the other foreleg round in a fifth of a second, as measured in the film. Stretched out on his side the belly skin draws 2.7 %, and he tips 63 mm for a tenth of a second as the leg goes round (7.5 s); going down to it the armpit draws 2.5 %. Looseness only: slide, floor, clash and inside keep their limits
# toy_hook: the paw shoots out and lands within three frames of the film, and is snatched back as fast; the full reach draws out the armpit skin (measured 1.6). Looseness only
LOOSE['toy_hook']=1.7; QUICK['toy_hook']=1.6; SWIFT['toy_hook']=3.; LOOSE['toy_down']=2.6; SWIFT['toy_down']=1.3; LOOSE['toy_play']=2.8; QUICK['toy_play']=1.6; SWIFT['toy_play']=3.2; TIPS=dict(sharpen=5.,toy_play=4.3)
# Over onto his side and up again. A flop is a fall: for a moment nothing holds him, the foreleg under him folds within a fifth of a second (filmed: docs/mannerisms.md, Weight), and the armpit skin is drawn out as in prop_down. Looseness only
SWIFT.update(side_down=1.3,side_up=1.2); LOOSE.update(side_down=1.25,side_up=2.)
LOOSE.update(eat=1.35,drink=1.35,crouch_down=1.1)      # loose skin of the armpit, as the breast hangs between bent elbows
YIELDS=dict(sleep_down=(.13,.13),sleep_idle=(.13,.13),sleep_idle2=(.13,.13),sleep_wake=(.13,.13),toy_play=(.32,.12),toy_down=(.32,.12))      # share his trunk may be pressed flat, and drawn out in length, while he lies relaxed; every other clip: not at all
RANGE=dict(knee=(24,164),hock=(21,175),elbow=(22,163),wrist=(22,200))
HEADS={n:b[1] for n,b in BONES.items()}; TAILS={n:b[2] for n,b in BONES.items()}
FAT={n:np.mean(b[3])*.86 for n,b in BONES.items()}; FAT.update({f'tail{i}':16. for i in range(1,10)})
def segs():
    a=[]; limb=lambda k,s:{'h':[f'shin_{s}',f'foot_{s}',f'toes_{s}'],'f':[f'forearm_{s}',f'hand_{s}',f'fingers_{s}']}[k]
    G={'hl':limb('h','l'),'hr':limb('h','r'),'fl':limb('f','l'),'fr':limb('f','r'),'tail':[f'tail{i}' for i in range(4,10)],'head':['head'],'trunk':['lumbar1','lumbar2','thorax1','thorax2']}
    K=list(G)
    for i,x in enumerate(K):
        for y in K[i+1:]:
            if (x,y)==('head','trunk') or 1: a+=[(p,q,{'trunk':22.,'head':10.}.get(y,0)+(12. if y=='trunk' and x=='tail' else 14. if y=='trunk' and p[:4]=='shin' else 0)) for p in G[x] for q in G[y]]
    return a
PAIRS=[q for q in segs() if not {q[0].split('_')[0],q[1].split('_')[0]}&{'hand','fingers','foot','toes'} or 'head' not in q[:2]]      # paws meet the face, so they are tested against its skin
from scipy.spatial import cKDTree
_h=[rig.NAMES.index(n) for n in ('head','neck1','neck2')]; _s=(W[:,_h].sum(1)>.55)&(PART<2); HF=F[_s[F].all(1)]; HV=np.unique(HF); HF=np.searchsorted(HV,HF)
_r=P[HV]; _n=np.cross(_r[HF[:,1]]-_r[HF[:,0]],_r[HF[:,2]]-_r[HF[:,0]]); _c=_r[HF].mean(1); _mid=np.stack([0*_c[:,0],np.minimum(_c[:,1],270),np.interp(_c[:,1],[150,200,250,300],[290,305,325,322])],1); HF[((_c-_mid)*_n).sum(1)<0]=HF[((_c-_mid)*_n).sum(1)<0][:,::-1]      # all faces look outward
PAWSKIN={q:np.nonzero(np.isin(np.array(rig.NAMES)[W.argmax(1)],[a+q[1] for a in (('foot_','toes_') if q[0]=='h' else ('hand_','fingers_'))])&(PART<2))[0][::4] for q in PAWS}
def face_depth(B):
    """How far each paw's skin is inside the skin of the head and neck, mm."""
    v=rig.skin(P[HV],W[HV],B); f=np.cross(v[HF[:,1]]-v[HF[:,0]],v[HF[:,2]]-v[HF[:,0]]); n=np.zeros_like(v); [np.add.at(n,HF[:,k],f) for k in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; T=cKDTree(v); out={}
    for q,vs in PAWSKIN.items(): s=rig.skin(P[vs],W[vs],B); d,i=T.query(s); x=((v[i]-s)*n[i]).sum(1); out[q]=max(0.,np.where((x>.7*d)&(d<45),x,0).max())
    return out


def closest(a,b,c,d):
    """Distance between segments ab and cd, over frames."""
    u=np.linspace(0,1,7); p=a[:,None]+(b-a)[:,None]*u[None,:,None]; v=d-c; t=np.clip(((p-c[:,None])*v[:,None]).sum(-1)/(v*v).sum(-1)[:,None],0,1); return np.linalg.norm(p-c[:,None]-t[...,None]*v[:,None],axis=-1).min(1)


def load(n):
    r=(OUT/(n+'.bin')).read_bytes(); b,f,st,sec=struct.unpack_from('<iiff',r); names=[r[16+24*i:40+24*i].rstrip(b'\0').decode() for i in range(b)]; A=np.frombuffer(r,'<f4',offset=16+24*b).reshape(f,b,3,4).astype(float); assert A.size*4+16+24*b==len(r); A=A.copy(); A[...,3]*=10; full=np.zeros((f,b,4,4)); full[:,:,:3]=A; full[:,:,3,3]=1; return names,full,st*10,sec


def jump_edge(J):
    for x in J:
        if x['name']=='jump_up': return x['edge']
    raise RuntimeError('this check needs jump_up baked in the same folder')
def check(n):
    J=json.loads((OUT/'clips.json').read_text()); d=next(x for x in J if x['name']==n); names,A,stride,sec=load(n); N=len(A); loop=d['kind']=='loop'; idx={x:i for i,x in enumerate(names)}
    R=np.array(d.get('root',[[0,0,0,0]]*N),float); G=np.tile(np.eye(4),(N,1,1))
    for i,(x,y,z,w) in enumerate(R): G[i,:3,:3]=turn(0,w,0); G[i,:3,3]=[x*10,y*10,z*10]
    if stride: G[:,1,3]+=np.arange(N)/N*stride
    Wd=np.einsum('fij,fbjk->fbik',G,A); at=lambda b,p:Wd[:,idx[b]][:,:3,:3]@p+Wd[:,idx[b]][:,:3,3]; out={}; note={}
    # joints meet
    gap=0; soft_=n in YIELDS; A,Wd=(A.copy(),Wd.copy()) if soft_ else (A,Wd); out['melt']=0.
    if soft_:        # his trunk is pressed flat and drawn out on purpose: judge how far, and its turns without it
        for b in pose.MELT: g=np.linalg.norm(A[:,idx[b],:3,:3],axis=1); long_=g[:,1].max(); out['melt']=max(out['melt'],(1-g[:,[0,2]].min())/YIELDS[n][0],(g[:,[0,2]].max()-1)/YIELDS[n][0],(long_-1)/YIELDS[n][1]); A[:,idx[b],:3,:3]/=g[:,None]
    for b,(p,h,_,_) in BONES.items():
        if p and not b.startswith('blade'):
            g=np.linalg.norm(at(b,h)-at(p,h),axis=1).max()
            if soft_ and (b in pose.MELT or p in pose.MELT): out['melt']=max(out['melt'],g/20)      # his thighs and tail root sit in the pressed flesh
            else: gap,note['bones']=max((gap,note.get('bones','')),(g,b))
    rigid=A[:,[idx[b] for b in BONES],:3,:3]; gap=max(gap,abs(np.einsum('fbji,fbjk->fbik',rigid,rigid)-np.eye(3)).max()*100); out['bones']=gap
    # planted paws
    sl=0; sc=0; fps=N/sec if loop else (N-1)/sec
    for p,q in PAWS.items():
        b=('toes_' if p[0]=='h' else 'fingers_')+p[1]; e=at(b,REST[q][-1]); on=np.zeros(N,bool)
        for a,z in d['planted'][p]:
            k=np.arange(N)/(N if loop else max(N-1,1)); m=(k>=a-1e-4)&(k<=z-(1e-3 if loop and z>=1 else -1e-4)); on|=m; s=np.linalg.norm(e[m]-e[m][0],axis=1).max() if m.any() else 0
            if s>sl: sl=s; note['slide']=p
        v=np.linalg.norm(np.diff(e[:,:2],axis=0),axis=1)*fps; low=(e[1:,2]<8)&('edge' not in d)&~on[1:]&~on[:-1]; sc=max(sc,v[low].max() if low.any() else 0)
    out['slide']=sl; out['scuff']=sc
    # floor and skin
    B=Wd[:,[idx[x] for x in rig.NAMES]]; low=0; bad=0; step=max(1,int(__import__('os').environ.get('STEP',N//40)));   # about 40 samples; STEP=1 looks at every frame
    part=np.array(rig.NAMES)[W.argmax(1)]
    for i in range(0,N,step):
        s=rig.skin(P[body],W[body],B[i]); z=-s[:,2]
        if 'edge' in d:          # inside the block is as deep as the nearer of its top and its face
            e_,h_=d['edge']*10,d['rise']*10; top=max(0,h_)-s[:,2]; face=(s[:,1]-e_)*np.sign(h_); z=np.maximum(min(0,h_)-s[:,2],np.minimum(top,face)); z=np.where((face>0)&(face<top)&(face>3),face+LIMIT['floor']-3,z)   # nothing presses into the upright face: 3 mm there counts as the whole allowance
        if z.max()>low: low=z.max(); note['floor']=f"{part[body][z.argmax()]}@{i/fps:.2f}"
        m=np.full(len(P),-1); m[body]=np.arange(body.sum()); r=np.linalg.norm(s[m[E[:,0]]]-s[m[E[:,1]]],axis=1)/L0; w=(r>2.2)|(r<.25); x=w.mean()*100
        if x>bad: bad=x; q=part[E[w][:,0]]; u,c=np.unique(q,return_counts=True); note['skin']=f"{u[c.argmax()]}@{i/fps:.2f}"
    out['floor']=low; out['skin']=bad
    out['ledge']=0.
    if 'edge' in d or n in MARK:
        e_,h_=(d['edge']*10,d['rise']*10) if 'edge' in d else (R[-1][1]*10+jump_edge(J)*10,280.); x,i,v=coat_in(B,e_,h_); out['ledge']=x; note['ledge']=f'{part[v]}@{i/fps:.2f}'
    # parts through parts
    cl=0; H={b:(at(b,HEADS[b]),at(b,TAILS[b])) for b in BONES}
    for x,y,slack in PAIRS:
        o=(FAT[x]+FAT[y]-slack-closest(*H[x],*H[y])); r=FAT[x]+FAT[y]-slack-np.linalg.norm(0); 
        if x[-2:] in ('_l','_r') and y[-2:] in ('_l','_r') and {x.split('_')[0],y.split('_')[0]}<=set(LEG['fore']) and {d['from'],d['to']}&{'loaf','loaf_paw'}: o=np.where(np.maximum(sum(H[x])[:,2],sum(H[y])[:,2])/2<touch.UNDER,0,o)      # folded away under the breast
        k=o.argmax()
        if o[k]>cl: cl=o[k]; note['clash']=f'{x}/{y}@{k/fps:.2f}'
    for i in range(0,N,step):
        for q,x in face_depth(B[i]).items():
            if x>cl: cl=x; note['clash']=f'{q} in face@{i/fps:.2f}'
    out['clash']=cl
    # joints
    ov=0
    for p,q in PAWS.items():
        r=REST[q]; s=p[1]; bs=[f'{b}_{s}' for b in LEG[q[:4]]]; pts=[at(b,r[i]) for i,b in enumerate(bs)]+[at(bs[-1],r[-1])]
        for nm,i in ((('knee',0),('hock',1)) if p[0]=='h' else (('elbow',1),('wrist',2))):
            a=np.array([included(pts[i][f],pts[i+1][f],pts[i+2][f]) for f in range(N)])
            if nm=='wrist': pass
            lo,hi=RANGE[nm]; e=np.maximum(lo-a,a-hi); k=e.argmax()
            if e[k]>ov: ov=e[k]; note['joint']=f'{nm} {p} {a[k]:.0f}@{k/fps:.2f}'
    out['joint']=ov
    # smoothness
    pts=np.stack([H[b][1] for b in BONES],1); a=np.linalg.norm(np.diff(np.concatenate([pts[-4:]-[0,stride,0],pts,pts[:4]+[0,stride,0]]) if loop else pts,2,axis=0),axis=-1)*(fps/30)**2; q=np.pad(a,((2,2),(0,0)),mode='edge'); a=a-1.7*np.maximum(q[4:],q[:-4]); a=a[4:-4] if loop else a; k=np.unravel_index(a.argmax(),a.shape); out['jerk']=a[k]; note['jerk']=f'{list(BONES)[k[1]]}@{(k[0]+1)/fps:.2f}'
    loc=np.stack([(A[:,idx[b]]@np.r_[TAILS[b],1])[:,:3] for b in BONES],1)
    if loop:
        v=np.linalg.norm(np.diff(np.concatenate([loc[-3:],loc[:3]]),axis=0),axis=-1).max(1); out['seam']=max(0,v[2]-max(v[1],v[3])*1.25)
    else:
        e=0
        for k,key in ((0,'from'),(-1,'to')):
            s=ALL_POSES.get(d[key])
            if s is None: s={'walk':walking,'run':RUN}[d[key]](d['to_phase' if k else 'from_phase']) if d[key] in ('walk','run') else None
            if s is None: continue
            M=pose.melted(solve(rest_on_floor(s))); q=[np.linalg.norm(loc[k][j]-(M[b]@np.r_[TAILS[b],1])[:3]) for j,b in enumerate(BONES)]; e,note['seam']=max((e,note.get('seam','')),(max(q),f'{key} {list(BONES)[int(np.argmax(q))]}'))
        out['seam']=e
    if loop and d['from'] in ALL_POSES and not stride: M=pose.melted(solve(rest_on_floor(ALL_POSES[d['from']]))); out["seam"]=max(out['seam'],max(np.linalg.norm(loc[0][j]-(M[b]@np.r_[TAILS[b],1])[:3]) for j,b in enumerate(BONES)))
    x,y=touch.measure(n,d,names,Wd,fps,loop,max(1,int(__import__("os").environ.get("STEP",N//30)))); out.update(x); note.update(y); return n,out,note


if __name__=='__main__':
    want=[a for a in sys.argv[1:] if a in ALL] or [d['name'] for d in json.loads((OUT/'clips.json').read_text())]; keys=['bones','slide','scuff','floor','clash','joint','jerk','seam','skin','hover','inside','muzzle','melt','reach','lean','joints','seen','ledge']; print('clip'.ljust(18),*[k.rjust(6) for k in keys]); fails=0
    rows=list(run_all(check,want)); assert len(rows)==len(want),'some clips were not measured'
    for n,o,note in rows:
        bad=[k for k in keys if k in LIMIT and o[k]>LIMIT[k]*(QUICK.get(n,1) if k=='jerk' else LOOSE.get(n,1) if k=='skin' else SWIFT.get(n,1) if k=='joints' else TIPS.get(n,1) if k=='lean' else 1)]; fails+=bool(bad); print(n.ljust(18),*[f'{o[k]:6.1f}' for k in keys],'  ok' if not bad else '  FAIL '+', '.join(f"{k} {note.get(k,'')}" for k in bad))
    print(len(want)-fails,'of',len(want),'pass'); sys.exit(bool(fails))
