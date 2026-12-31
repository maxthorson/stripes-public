"""His living face: lids that close, a jaw that opens, a tongue. Used by art/motion/unreal.py.

    .venv/bin/python art/motion/face.py out.png      # his bare face, open and shut, without the game

The coat's own head (cat.npz) stays as it is. Its skin is cut along the line of his mouth, so shut it looks the same.
Clips keep their old keys: lid_l and lid_r turn by one degree for a shut eye, jaw and tongue turn and slide in full.
The game spreads a lid's one degree over the bones shut1..3 and under (Lids in Stripes.cpp), because skin that turns
half with a single bone would sink into his eye.
"""
import sys; from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(ROOT/'art/stripes'),str(ROOT/'art/motion')]
from skeleton import HEAD; from form import tear,TEAR,EYE,UP,LO,SEAM,IN,OUT,SNOUT,lid,lip_line
to_head=lambda p:np.stack([p[...,0],p[...,2]-HEAD[2],p[...,1]-HEAD[1]],-1)
to_cat=lambda q:np.stack([q[...,0],q[...,2]+HEAD[1],q[...,1]+HEAD[2]],-1)
CORNER=14.6; UPPER,LOWER=56.,13.; LIFT=np.array([.9,0,.75])          # half the width of his mouth, mm; degrees the lids travel; mm they ride up on the ball (out, up, forward)
JAW=np.array([0,-14.,14.]); TONGUE=np.array([0,-16.,30.])      # the same pivots as in pose.py, in the head's own axes: x, up, forward
TIP=np.array([0,-38.,41.]); CLEAR=6.4      # where his tongue bends; mm it rises to pass over his lower lip and teeth
LEAD=(1.,1.,1.,.6)      # shut1, 2, 3, under: how the lids share the way, as powers
FROWN=7.      # degrees the lid leans in toward his nose, most when half shut: unimpressed, never sad (photos 38, 54 and 60)
TILT=0.      # degrees the whole eye turns as it shuts: none, his shut line keeps the slant of his eye (photos 25 and 59)
BONES={'jaw':JAW,'tongue':TONGUE,'lick':TIP}
for s_,g_ in (('l',1),('r',-1)): BONES.update({n+s_:EYE*[g_,1,1] for n in ('lid_','shut1_','shut2_','shut3_','under_')})
smooth=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1))


def jaw_weight(q):
    """How much of the jaw's turn a point of his skin takes: a slit that opens to an oval and closes to both corners."""
    x,y,d=q.T; l=y-lip_line(x); z=abs(x)+1j*l; f=np.sqrt(z*z-CORNER**2+0j); f=np.where(f.imag*l<0,-f,f); w=.5-.5*np.clip(f.imag/CORNER,-1,1)
    w=np.where(l>0,w*np.exp(-(l/4.5)**2),w); return w*smooth((d-14)/24)*smooth((33-abs(x))/16)


def lid_weights(q,W,index):
    """Skin round each eye turns about the eye's own middle: at the rim all the way to the seam, less and less away from it."""
    for s,g in (('l',1),('r',-1)):
        # Only the lid itself travels: his brow stands farther from the eye's middle, and turned along it would swing out
        # over the inner corner as a bald bulge with its hair sunk inside.
        p=(q*[g,1,1])-EYE; r=np.linalg.norm(p,axis=1); near=np.where((r<25)&(p[:,0]>-13)&(p[:,0]<14))[0]; p=p[near]; x=np.clip(p[:,0]+EYE[0],IN,OUT); X=np.linspace(IN,OUT,35)
        def ang(c,like=None):      # where the rim really lies, seen from the eye's middle: at the outer corner it is set back
            c_=c if like is None else like; rim=np.array([np.median(p[m,2]) if (m:=(abs(p[:,0]+EYE[0]-v)<.7)&(abs(p[:,1]+EYE[1]-lid(c_,v))<.9)&(p[:,2]>2)&(r[near]>11.9)).any() else np.nan for v in X]); ok=~np.isnan(rim); rim=np.interp(X,X[ok],rim[ok])
            R_=np.hypot(lid(c_,X)-EYE[1],rim); return np.interp(x,X,np.degrees(np.arcsin(np.clip((lid(c,X)-EYE[1])/R_,-1,1))))
        e=np.degrees(np.arctan2(p[:,1],p[:,2])); u,s0,lo=ang(UP),ang(SEAM,UP),ang(LO); s1=ang(SEAM,LO)
        wide=smooth((x-IN-2.6)/8); fade=1-smooth((r[near]-12.6-.9*wide)/(4.5+2.5*wide)); over=3.*smooth((x-IN-.2)/2.5); fade=fade*smooth((p[:,0]+EYE[0]-11.2)/2.4)
        up=np.where(e>=s0,(u-s0+over)*(1-smooth((e-u)/62)),0)*fade*smooth((p[:,1]+EYE[1]-lid(LO,x)+.9)/1.2); dn=np.where(e<s0,(s1-lo+.4*over)*(1-smooth((lo-e)/50)),0)*fade
        k=np.clip(up/UPPER,0,1)*3; own=W[near].copy(); share=np.zeros((len(near),4)); share[:,0]=np.clip(1-abs(k-1),0,1); share[:,1]=np.clip(1-abs(k-2),0,1); share[:,2]=np.clip(k-2,0,1); share[:,3]=np.clip(dn/LOWER,0,1)
        own*=(1-share.sum(1))[:,None]
        for j,n in enumerate(('shut1_','shut2_','shut3_','under_')): own[:,index[n+s]]+=share[:,j]
        W[near]=own
        # And the corners go with him as he shuts: all the skin round the eye turns a little, less and less away from it.
        p=(q*[g,1,1])-EYE; t=W[:,index['head']]*(1-smooth((np.linalg.norm(p,axis=1)-13.5)/10))*smooth((p[:,0]+EYE[0]-8.4)/5)*(q[:,2]>4); W[:,index['head']]-=t; W[:,index['lid_'+s]]+=t
    return W


def lid_line(q):
    """The dark margin of his lids, thin at both corners and drawn out a little past the outer one (photo 51, toy films). -> (0 to 1, height over the upper rim)"""
    from form import leather
    x=abs(q[:,0]); y=q[:,1]; thick=np.interp(x,[IN-.2,14.4,17.2,22,25.8,OUT],[.5,.9,1.5,1.7,1.4,.8]); up=y-lid(UP,x); lo=lid(LO,x)-y; into=(x>IN-.4)&(x<OUT+.3)&(q[:,2]>16)
    a=np.where(into&(up>-1.5),1-smooth((up-thick)/.7),0); b=np.where(into&(lo>-1.5),1-smooth((lo-(.65+.3*smooth((x-20)/6))*thick)/.6),0)*(up<0); tail=np.where(((x>=OUT-.8)|(x<IN+.8))&(q[:,2]>4),(1-smooth((leather(x,y)+.2)/.5))*(1-.8*smooth((-5.8-y)/2.6)*(x<IN+.8)),0); return np.maximum(np.maximum(a,b),tail),up


def part(q,F,C,W):
    """Cut the skin along the mouth. Returns everything with the lower lip on points of its own, and the pairs of the cut."""
    l=q[:,1]-lip_line(q[:,0]); front=(q[:,2]>36)&(abs(q[:,0])<CORNER+3); snap=front&(abs(l)<.10); l=np.where(snap,0,l); q=q.copy(); q[snap,1]=lip_line(q[snap,0])
    s=np.sign(l); T=s[F]; act=front[F].all(1)&(T.min(1)<0)&(T.max(1)>0); keep=F[~act]; Q=list(q); Cc=list(C); Ww=list(W); new={}; low={}; out=[]
    on=set(np.where(snap)[0].tolist())
    def edge(a,b):
        k=(min(a,b),max(a,b))
        if k not in new:
            t=l[a]/(l[a]-l[b]); new[k]=len(Q); Q.append(q[a]+t*(q[b]-q[a])); Cc.append(C[a]+t*(C[b]-C[a])); Ww.append(W[a]+t*(W[b]-W[a])); on.add(new[k])
        return new[k]
    def under(i):
        if i not in on or abs(Q[i][0])>=CORNER: return i
        if i not in low: low[i]=len(Q); Q.append(Q[i]); Cc.append(Cc[i]); Ww.append(Ww[i])
        return low[i]
    for t in F[act].tolist():
        for side in (1,-1):
            poly=[]
            for a,b in zip(t,t[1:]+t[:1]):
                if s[a]*side>=0: poly.append(a)
                if s[a]*s[b]<0: poly.append(edge(a,b))
            if len(poly)<3: continue
            if side<0: poly=[under(i) for i in poly]
            out+=[[poly[0],poly[j],poly[j+1]] for j in range(1,len(poly)-1)]
    touch=np.isin(keep,list(on)).any(1)&(T[~act].min(1)<0); rest=keep.copy()
    for i in np.where(touch)[0]: rest[i]=[under(int(v)) for v in keep[i]]
    ends=[min((i for i in on if Q[i][0]*g>=CORNER),key=lambda i:Q[i][0]*g) for g in (-1,1)]; pairs=sorted([(Q[a][0],a,b) for a,b in low.items()]+[(Q[i][0],i,i) for i in ends]); return np.array(Q),np.array(rest.tolist()+out),np.array(Cc),np.array(Ww),pairs


def parts(head,faces,tone,wet,weights,index):
    """-> list of (points in cat axes, faces, rgb and wetness, weights over all bones)."""
    q=to_head(np.asarray(head,float)); C=np.c_[tone,wet]; Q,F,C,W,pairs=part(q,np.asarray(faces),C,weights.astype(float))
    w=jaw_weight(Q); a=np.array([p[1] for p in pairs]); b=np.array([p[2] for p in pairs]); line=Q[a][:,1]
    ell=.5*np.sqrt(np.clip(1-(Q[a][:,0]/CORNER)**2,0,1)); mid=np.where(a==b,w[a],.5); w[a]=mid-ell; w[b]=mid+ell
    def ride(W,w,name='jaw'): W=W*(1-w)[:,None]; W[:,index[name]]+=w; return W
    W=lid_weights(Q,ride(W,w),index)
    # The skin that lies folded over his open eye takes a middling brown: white, it would be a pale smear on
    # the shut eye, and as dark as his brow it looks like an empty socket and, half shut, like a frown.
    size=lambda t:np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; now=posed(to_cat(Q),W,index,moves(lids=1.)); a_,b_=size(Q[F]),size(now[F]); A_,B_=np.zeros(len(Q)),np.zeros(len(Q))
    for i in range(3): np.add.at(A_,F[:,i],a_); np.add.at(B_,F[:,i],b_)
    up=W[:,[index[n+s] for n in ('shut1_','shut2_','shut3_') for s in 'lr']].sum(1); fold=(smooth((B_/np.maximum(A_,1e-9)-1.25)/.6)*smooth((up-.1)/.4))[:,None]*(Q[:,2:]>26); C[:,:3]=C[:,:3]*(1-fold)+(np.array([.215,.170,.130])+np.array([.20,.17,.14])*(1-smooth((abs(Q[:,:1])-17)/7)))*fold      # lighter toward his nose, where little light falls
    b=lid_line(Q)[0][:,None]; C[:,:3]=C[:,:3]*(1-b)+(np.array([.010,.008,.007])+TEAR(Q[:,1])*tear(Q[:,0],Q[:,1])[:,None]+np.array([.060,.034,.030])*smooth((14.2-abs(Q[:,:1]))/1.2))*b; C[:,3:]=C[:,3:]*(1-b)+.35*b      # the bare dark margin of his lids: an outline while he looks, a line from corner to corner when they meet
    out=[(to_cat(Q),F,C,W)]
    # Inside: a dark bag from the lips back to his throat.
    n=len(a); T=np.array([0,.03,.09,.2,.36,.55,.78,1]); deep=np.array([0,.55,.85,1,1,.95,.85,.7]); x=Q[a][:,0]; arch=np.sqrt(np.clip(1-(x/CORNER)**2,0,1)); V=[];Co=[];Wb=[]; head_=np.zeros(W.shape[1]); head_[index['head']]=1
    for up in (1,-1):
        for t,dp in zip(T,deep):
            y=line*(1-t)+(-35)*t+(4.6 if up>0 else -5.4)*dp*arch; d=Q[a][:,2]*(1-t)+19*t; V.append(np.c_[x*(1-.30*t),y,d]); s=smooth(t/.25)
            wide=ell+(.5*(ell*2)**.35-ell)*s; k=mid-wide if up>0 else (mid+wide)*(1-.75*smooth((t-.5)/.5)); k=k if up<0 else k*(1-.75*smooth((t-.5)/.5)); Wb.append(ride(np.tile(head_,(n,1)),k)); c=np.array([.050,.020,.020])*(1-smooth(t/.6))+np.array([.010,.0045,.0045])*smooth(t/.6)
            if up>0: c=c*1.3
            Co.append(np.tile(np.r_[c if t>0 else (.022,.012,.012),.55],(n,1)))
    g=np.arange(2*len(T)*n).reshape(2,len(T),n); fs=[]
    grid=lambda A,flip:(lambda f:f[:,::-1] if flip else f)(np.stack([A[:-1,:-1],A[1:,:-1],A[1:,1:],A[:-1,1:]],-1).reshape(-1,4))
    fs=[grid(g[0],False),grid(g[1],True),grid(np.stack([g[0,-1],g[1,-1]]),False)]; out.append((to_cat(np.concatenate(V)),np.concatenate(fs),np.concatenate(Co),np.concatenate(Wb)))
    # Tongue: broad, flat, with a rounded tip and a shallow groove; its root stays with the jaw.
    m,k=26,20; s=np.linspace(0,1,m); th=np.linspace(0,2*np.pi,k,endpoint=False); half=np.interp(s,[0,.5,.8,1],[6.4,6.3,5.6,5.0])*np.sqrt(np.clip(1-np.clip((s-.80)/.2,0,1)**2,.0009,1)); thick=np.interp(s,[0,.5,.85,1],[2.3,2.0,1.25,.8])*np.sqrt(np.clip(1-np.clip((s-.93)/.07,0,1)**2,.02,1))
    X=half[:,None]*np.cos(th); Y=thick[:,None]*np.sin(th); Y=Y-.45*np.exp(-(X/1.3)**2)*(np.sin(th)>0)*(1-s[:,None]**3)*smooth(s[:,None]/.35)+.05*(X/6)**2; V=np.stack([X,Y-36.5+(1.3*s**3)[:,None],np.broadcast_to((21+(27.6+.9*SNOUT)*s)[:,None],X.shape)],-1).reshape(-1,3)
    A=np.arange(m*k).reshape(m,k); A=np.c_[A,A[:,0]]; col=np.array([.43,.170,.165])*(1-.22*np.exp(-(X/1.2)**2)*(np.sin(th)>0))[...,None]*np.interp(s,[0,.4,1],[.35,.8,1])[:,None,None]
    wt=np.repeat(smooth((s-.08)/.42),k); tip=np.repeat(smooth((s-.48)/.42),k); We=np.tile(np.zeros(W.shape[1]),(m*k,1)); We[:,index['jaw']]=1-wt; We[:,index['tongue']]=wt*(1-tip); We[:,index['lick']]=wt*tip; f=grid(A,True); ends=[[int(i) for i in A[0,:-1]],[int(i) for i in A[-1,:-1][::-1]]]; out.append((to_cat(V),[*f.tolist(),*ends],np.c_[col.reshape(-1,3),np.full(m*k,.6)],We))
    # Teeth: four fangs and a row of tiny incisors above and below, all hidden while his mouth is shut.
    lip=lambda x_:Q[a][np.argmin(abs(Q[a][:,0]-x_)),2]
    def tooth(base,tip,r,name):
        base,tip=np.array(base,float),np.array(tip,float); u=tip-base; e=np.array([1.,0,0]); e-=u*(e@u)/(u@u); e/=np.linalg.norm(e); h=np.cross(u/np.linalg.norm(u),e); t=np.linspace(0,1,7); ph=np.linspace(0,2*np.pi,10,endpoint=False)
        P=base+u*t[:,None,None]+(r*(1-t**1.7)[:,None]+.12)[...,None]*(np.cos(ph)[None,:,None]*e+np.sin(ph)[None,:,None]*h)+np.array([0,0,-1.])*(np.sin(t*np.pi/2)**2)[:,None,None]*np.linalg.norm(u)*.12; A=np.arange(70).reshape(7,10); A=np.c_[A,A[:,0]]
        Wt=np.zeros((70,W.shape[1])); Wt[:,index[name]]=1; out.append((to_cat(P.reshape(-1,3)),[*grid(A,False).tolist(),[int(i) for i in A[-1,:-1]]],np.tile([.74,.66,.54,.55],(70,1)),Wt))
    for g_ in (1,-1):
        tooth((g_*7.0,lip_line(7.)+3.6,lip(7*g_)-5.6),(g_*7.3,lip_line(7.)-3.6,lip(7*g_)-5.0),1.25,'head'); tooth((g_*5.4,lip_line(5.4)-4.2,lip(5*g_)-4.6),(g_*5.9,lip_line(5.4)+2.2,lip(5*g_)-4.0),1.1,'jaw')
        for i in range(3): x_=g_*(.8+1.45*i); tooth((x_,lip_line(x_)+2.6,lip(x_)-4.2),(x_,lip_line(x_)+.6,lip(x_)-3.9),.62,'head'); tooth((x_,lip_line(x_)-3.4,lip(x_)-4.0),(x_,lip_line(x_)-1.5,lip(x_)-3.8),.5,'jaw')
    return out


def skin_normals(v,f):
    """Smooth normals as Unreal computes them on import: the faces round each point, weighted by their angle there."""
    out=np.zeros((len(v),3)); u=lambda a:a/np.maximum(np.linalg.norm(a,axis=1),1e-12)[:,None]; t=v[f]; n=u(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    for i in range(3): a=np.arccos(np.clip((u(t[:,(i+1)%3]-t[:,i])*u(t[:,(i+2)%3]-t[:,i])).sum(1),-1,1)); np.add.at(out,f[:,i],n*a[:,None])
    return u(out)


def hair_frame(t,n):
    """The frame Unreal carries a hair in (HairStrandsBindingCommon.ush): the normals of its triangle's points, which turn with his bones and not with the skin itself, and one edge. t: triangles (n,3,3), n: their normal at the root."""
    u=lambda a:a/np.maximum(np.linalg.norm(a,axis=1),1e-12)[:,None]; n=u(n); a=u(np.cross(n,t[:,2]-t[:,0])); return np.stack([a,np.cross(a,n),n],-1)


def lid_fur(P,W,index,roots,count=30000):
    """Short hairs for the skin that lies folded over his open eye, where the coat has none. -> (paths of 4 points, index of the hair of his coat each one copies)."""
    from scipy.spatial import cKDTree; from coat import aperture,normal,flow
    p,f,_,w=P; q=to_head(p); r=np.random.default_rng(12); up=w[:,[index[a+b] for a in ('shut1_','shut2_','shut3_') for b in 'lr']].sum(1); shut=posed(p,w,index,moves(lids=1.)); c=q[f].mean(1); g=aperture(c)
    size=lambda t:np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; tri=shut[f]; grown=size(tri)/np.maximum(size(q[f]),1e-6); eye=np.where(c[:,:1]>0,1,-1)*EYE*[1,0,0]+EYE*[0,1,1]
    ok=(up[f].max(1)>.05)&(g>-.35)&((g<1.3)|(grown>1.3))&(np.linalg.norm(tri.mean(1)-eye,axis=1)>11.85)&(tri[:,:,2].min(1)>26); A=size(tri[ok])*np.where(g[ok]<1.3,1,np.clip(grown[ok]-1,0,1)); print('CAT lid fur over',A.sum().round(),'mm2'); j=np.where(ok)[0][r.choice(ok.sum(),count,p=A/A.sum())]
    b=r.dirichlet((1,1,1),count); v=(q[f[j]]*b[...,None]).sum(1); n=normal(v); d=flow(v,n); L=r.uniform(1.0,2.1,count); fold=np.clip((grown[j]-1.15)/.5,0,1); L=L*(1-fold)+fold*np.clip(1.9+.42*np.maximum(aperture(v),0),1.9,4.4)*r.uniform(.8,1.1,count); t=np.linspace(0,1,4)[None,:,None]; path=v[:,None]+d[:,None]*L[:,None,None]*t+n[:,None]*L[:,None,None]*(.42*t-.22*t*t)
    # A fold that opens turns and widens its triangles, and each hair turns stiffly with its own. So where the skin is folded they are laid out on the shut lid, then carried back, and stand clear of it: in Unreal the unfolded skin rises over hairs laid closer.
    vn=np.zeros_like(shut); k=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); [np.add.at(vn,f[:,i],k) for i in range(3)]; vn/=np.maximum(np.linalg.norm(vn,axis=1),1e-9)[:,None]; bn=(vn[f[j]]*b[...,None]).sum(1); bn/=np.linalg.norm(bn,axis=1)[:,None]
    M=moves(lids=1.); N0=skin_normals(q,f); N1=N0*(1-sum(w[:,index[k]] for k in M))[:,None]+sum(w[:,index[k]][:,None]*(N0@R_.T) for k,(R_,_) in M.items()); at=lambda N:(N[f[j]]*b[...,None]).sum(1)
    lay=np.stack([np.sign(v[:,0])*.95,np.full(count,.08),np.zeros(count)],-1)+r.normal(0,.13,(count,3)); lay-=bn*(lay*bn).sum(1,keepdims=True); lay/=np.linalg.norm(lay,axis=1)[:,None]; root=(tri[j]*b[...,None]).sum(1); front=shut[(shut[:,2]>20)&(abs(shut[:,0])<36)&(np.linalg.norm(shut*np.where(shut[:,:1]>0,[1,1,1],[-1,1,1])-EYE,axis=1)<18)]; near=cKDTree(front).query_ball_point(root,2.6); high=np.zeros(count)
    for i,k in enumerate(near):      # how far other skin stands over each root, once shut
        D=front[k]-root[i]; u=D@bn[i]; u=u[np.linalg.norm(D-np.outer(u,bn[i]),axis=1)<1.1]; high[i]=max(0,np.percentile(u,95)) if len(u) else 0
    print('CAT lid skin over his lid hairs mm',np.percentile(high,[10,50,90,99]).round(2))
    off=lay[:,None]*L[:,None,None]*t+bn[:,None]*((.12+np.minimum(high,.5))[:,None,None]*np.minimum(3*t,1)+L[:,None,None]*(.30*t-.18*t*t)); back=np.einsum('nij,nlj->nli',hair_frame(q[f[j]],at(N0)),np.einsum('nji,nlj->nli',hair_frame(tri[j],at(N1)),off))
    folded=(grown[j]>1.3)&((bn*(root-eye[j])).sum(1)>0);      # Unreal ties a hair to the skin nearest its first point, so that point lies on its own triangle: lifted clear, it caught the next layer of the fold and stayed under the lid
    path=np.where(folded[:,None,None],v[:,None]+back,path)
    keep=(aperture(path.reshape(-1,3)).reshape(count,4)[:,1:]>-.1).all(1)&(lid_line(v)[0]<.15); path=path[keep]; like=cKDTree(roots).query(to_cat(v[keep]+np.stack([np.sign(v[keep][:,0])*6.,np.full(keep.sum(),5.),np.zeros(keep.sum())],-1)),workers=-1)[1]      # the dye of his brow, a little up and out
    line=lash_line(q,f,r); return to_cat(np.concatenate([path,line])),np.r_[like,np.full(len(line),-1)]


def lash_line(q,f,r,count=5200):
    """Fine near-black hairs that lie along the margin of his lids, so that no brow hair hides it."""
    from coat import normal
    c=q[f].mean(1); w=lid_line(c)[0]; ok=(w>.35)&(tear(c[:,0],c[:,1])<.4); t=q[f][ok]; A=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)*w[ok]; j=r.choice(len(t),count,p=A/A.sum()); v=(t[j]*r.dirichlet((1,1,1),count)[...,None]).sum(1); n=normal(v); g=np.sign(v[:,0]); x=abs(v[:,0])
    high=v[:,1]-lid(SEAM,x)>0; slope=np.where(x>OUT-.1,.57,np.where(x<IN,2.2,np.where(high,(lid(UP,x+.4)-lid(UP,x-.4))/.8,(lid(LO,x+.4)-lid(LO,x-.4))/.8))); d=np.stack([g,np.clip(slope,-2.5,2.5)+r.normal(0,.12,count),np.zeros(count)],-1); d-=n*(d*n).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1,keepdims=True); L=r.uniform(.8,1.5,count)*np.interp(x,[10.3,13.3,16.3,26.7,29.6],[.4,.6,1,1,.8]); s=np.linspace(0,1,4)[None,:,None]
    return v[:,None]+d[:,None]*L[:,None,None]*s+n[:,None]*(.10+.45*s-.35*s*s)


def lid_fur_outside(P,index,roots):
    """lid_fur in the project's own Python: Blender's has no scipy."""
    import subprocess,tempfile
    with tempfile.TemporaryDirectory() as d:
        a,b=Path(d)/'in.npz',Path(d)/'out.npz'; bones=sorted(index,key=index.get); np.savez(a,p=P[0],f=np.asarray(P[1]),w=P[3],roots=roots,bones=bones)
        subprocess.run([str(ROOT/'.venv/bin/python'),str(Path(__file__).resolve()),'--hairs',str(a),str(b)],check=True); o=np.load(b); return o['paths'],o['like']


def leans(shut): return -FROWN*np.sin(np.pi*np.clip(shut,0,1))


def tilts(shut): return TILT*smooth((np.clip(shut,0,1)-.25)/.7)


def gape(deg): return deg if deg<22 else 22+16*(1-np.exp(-(deg-22)/16))      # past 22 degrees it opens less and less: at a full yawn's 54 his chin comes to rest on his throat, not in it


def moves(lids=0.,jaw=0.,pitch=0.,slide=0.):
    """What each bone does to a point of the head, for the picture and the checks: (matrix, offset) in head axes."""
    def turn(deg,c,shift=(0,0,0)): a=np.radians(deg); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); return R,np.asarray(c)-R@np.asarray(c)+np.asarray(shift)      # positive tips the front down
    jaw=gape(jaw); J=turn(jaw,JAW); slide=min(slide,max(jaw,0)*1.3); far=smooth(slide/7.); t=turn(.25*pitch,TONGUE,(0,CLEAR*far,slide)); e=turn(1.1*pitch+24*far,TIP); on=lambda A,B:(A[0]@B[0],A[0]@B[1]+A[1])
    out={'jaw':J,'tongue':on(J,t),'lick':on(J,on(t,e))}
    for s,g in (('l',1),('r',-1)):
        E=EYE*[g,1,1]
        def roll(deg): b=np.radians(deg)*g; m=np.array([[np.cos(b),np.sin(b),0],[-np.sin(b),np.cos(b),0],[0,0,1]]); return m,E-m@E
        all_=roll(tilts(lids)); lean=roll(tilts(lids)+leans(lids)); out['lid_'+s]=all_
        for i in(1,2,3): out[f'shut{i}_{s}']=on(lean,turn(lids**LEAD[i-1]*UPPER*i/3,E,LIFT*[g,1,1]*lids))
        out['under_'+s]=on(all_,turn(-lids**LEAD[3]*LOWER,E))
    return out


def posed(P,W,index,M):
    q=to_head(P); out=q*(1-sum(W[:,index[n]] for n in M))[:,None]
    for n,(R,o) in M.items(): out+=W[:,index[n]][:,None]*(q@R.T+o)
    return out


if __name__=='__main__' and sys.argv[1]=='--hairs':
    a=np.load(sys.argv[2]); o=lid_fur((a['p'],a['f'],None,a['w']),a['w'],{str(n):i for i,n in enumerate(a['bones'])},a['roots']); np.savez(sys.argv[3],paths=o[0],like=o[1]); print('CAT lid hairs',len(o[0]),flush=True)
elif __name__=='__main__':
    from PIL import Image
    z=np.load(ROOT/'build/motion/cat.npz'); names=list(z['names'])+list(BONES); index={n:i for i,n in enumerate(names)}
    P=parts(z['head'],z['head_faces'],z['head_tone'],z['head_wet'],np.c_[z['head_weights'],np.zeros((len(z['head']),len(BONES)))],index); print([len(p[0]) for p in P][:3],len(P),'parts')
    gx,gy=np.meshgrid(np.linspace(-1,1,90),np.linspace(-1,1,90)); G=[]
    for g in (1,-1): m=gx**2+gy**2<.98; c=np.c_[gx[m],gy[m],np.sqrt(1-gx[m]**2-gy[m]**2)]*11.67; G.append(c+EYE*[g,1,1])
    G=np.concatenate(G)
    def picture(yaw,kw,n=560,S=5.,mid=(0,-14,40)):
        M=moves(**kw); X=[];Co=[];N=[]
        for p,f,c,w in P:
            v=posed(p,w,index,M); tri=np.array([[t[0],t[i],t[i+1]] for t in np.asarray(f,object).tolist() for i in range(1,len(t)-1)] if not isinstance(f,np.ndarray) or f.shape[1]!=3 else f); c3=v[tri]; nn=np.cross(c3[:,1]-c3[:,0],c3[:,2]-c3[:,0]); A=np.linalg.norm(nn,axis=1); nn/=np.maximum(A,1e-9)[:,None]
            ok=(c3[:,:,2].max(1)>8); k=np.clip((A*110).astype(int)+4,4,400); i=np.repeat(np.where(ok)[0],k[ok]); b=np.random.default_rng(1).dirichlet((1,1,1),len(i)); X.append((c3[i]*b[...,None]).sum(1)); Co.append((c[tri[i],:3]*b[...,None]).sum(1)); N.append(nn[i])
        X.append(G); d=np.hypot(G[:,0]-np.sign(G[:,0])*EYE[0],G[:,1]-1); Co.append(np.where((d<4)[:,None],(.01,.01,.01),np.where((d<9)[:,None],(.35,.30,.05),(.6,.55,.5)))); N.append(np.tile([0,0,1.],(len(G),1)))
        X=np.concatenate(X)-mid; Co=np.concatenate(Co); N=np.concatenate(N); a=np.radians(yaw); r=np.array([np.cos(a),0,-np.sin(a)]); f=np.array([np.sin(a),0,np.cos(a)]); x=(X@r*S+n/2).astype(int); y=(-X[:,1]*S+n/2).astype(int); dep=X@f; ok=(x>=0)&(x<n)&(y>=0)&(y<n); o=np.argsort(dep[ok]); I=np.ones((n,n,3))*.25; sh=.35+.65*abs(N@(f*.8+np.array([-.3,.5,0]))); I[y[ok][o],x[ok][o]]=(Co*sh[:,None])[ok][o]; return I
    rows=[[picture(yw,k) for k in (dict(),dict(lids=.3),dict(lids=1.),dict(jaw=13,slide=15.),dict(jaw=28.))] for yw in (0,45,75)]
    I=np.vstack([np.hstack(r) for r in rows]); Image.fromarray((np.clip(I,0,1)**(1/2.2)*255).astype('u1')).save(sys.argv[1])
    # The lids: does any skin sink into the ball, and is any of the ball still seen when they are shut?
    p,f,c,w=P[0]
    for L in (0,.25,.5,.75,1):
        v=posed(p,w,index,moves(lids=L))
        for g in (1,): e=(v*[g,1,1])-EYE; r=np.linalg.norm(e,axis=1); m=(e[:,2]>2)&(r<16)&(p[:,0]*g>0); tri=v[f][:,:,:2]; print('lids',L,'nearest skin to the middle of the eye',r[m].min().round(2),'5% of outer rim',np.percentile(r[m&(r>12)],1).round(2))
    v=posed(p,w,index,moves(lids=1)); t=v[f]; t=t[(t[:,:,2].min(1)>24)&(t[:,:,0].min(1)>8)&(t[:,:,0].max(1)<36)&(abs(t[:,:,1]).max(1)<14)]; bare=[]
    from form import eye_front
    for x_,y_ in [(a_,b_) for a_ in np.arange(13.6,30.2,.3) for b_ in np.arange(-6,8,.3)]:
        if y_>lid(UP,x_) or y_<lid(LO,x_): continue
        A,B,C_=t[:,0],t[:,1],t[:,2]; p0=np.array([x_,y_]); cr=lambda u,q_:u[:,0]*q_[:,1]-u[:,1]*q_[:,0]; k=np.stack([cr((C_-B)[:,:2],p0-B[:,:2]),cr((A-C_)[:,:2],p0-C_[:,:2]),cr((B-A)[:,:2],p0-A[:,:2])],1); inn=(k>=0).all(1)|(k<=0).all(1); k=k[inn]; D=(k*t[inn][:,:,2]).sum(1)/np.where(abs(k.sum(1))<1e-12,1,k.sum(1)); over=(D.max() if len(D) else 0)-eye_front(x_,y_)
        if over<=0: bare.append((round(x_,1),round(y_,1),round(float(over),2)))
    print('places where the shut eye still shows',len(bare),bare[:12])
