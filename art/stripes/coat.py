"""Skin mesh, pigment and combed strands for Stripes' head -> build/face/head.npz

    .venv/bin/python art/stripes/coat.py [voxel mm] [thousand strands]
"""
import sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np,trimesh
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
import form
from form import step,bell,EYE,UP,LO,IN,OUT,lid
from markings import Markings

ROOT=Path(__file__).resolve().parents[2]; R=np.random.default_rng(9)
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-6)
LOW=np.array([-72,-92,-64.]); HIGH=(72,84,74)


def solid(h,LOW=LOW,HIGH=HIGH):
    xs,ys,ds=[np.arange(a,b,h,dtype='f') for a,b in zip(LOW,HIGH)]
    f=lambda i:form.whole(xs[:,None,None],ys[None,:,None],ds[None,None,i:i+8]).astype('f')
    with ThreadPoolExecutor(12) as ex: V=np.concatenate(list(ex.map(f,range(0,len(ds),8))),2)
    p,t,_,_=marching_cubes(V,0,spacing=(h,)*3,allow_degenerate=False); m=trimesh.Trimesh(p+LOW,t)
    if m.volume<0: m.invert()
    return max(m.split(only_watertight=False),key=lambda a:len(a.faces))


def field(p):
    f=lambda i:form.whole(p[i:i+40000,0],p[i:i+40000,1],p[i:i+40000,2])
    with ThreadPoolExecutor(12) as ex: return np.concatenate(list(ex.map(f,range(0,len(p),40000))))


def normal(p,e=.6):
    k=np.array([(1,-1,-1),(-1,-1,1),(-1,1,-1),(1,1,1)],float); return unit(sum(a*field(p+a*e)[:,None] for a in k))


def even(m,rounds=8):
    """Slide marching-cubes corners along the surface until no triangle is a sliver: hair bound to one spins."""
    V=np.asarray(m.vertices).copy(); e=m.edges_unique; rim=np.zeros(len(V),bool); s=np.sort(m.edges,1); u,c=np.unique(s,axis=0,return_counts=True); rim[u[c==1].ravel()]=True
    a=np.concatenate([e[:,0],e[:,1]]); b=np.concatenate([e[:,1],e[:,0]]); n=np.bincount(a,minlength=len(V))[:,None]
    for i in range(rounds):
        mean=np.stack([np.bincount(a,V[b,j],len(V)) for j in range(3)],1)/n; V=np.where(rim[:,None],V,V+.6*(mean-V))
        if i%2: q=normal(V,.3); V=np.where(rim[:,None],V,V-q*np.clip(field(V),-.5,.5)[:,None])
    return trimesh.Trimesh(V,m.faces,process=False)


def aperture(p):
    """Distance outside the lid opening in front view; negative over the eye."""
    x=abs(p[:,0]); y=p[:,1]
    return np.maximum(np.maximum(y-lid(UP,x),lid(LO,x)-y),np.maximum(IN-x,x-OUT))+100*(p[:,2]<20)


def rim(p):
    """Distance outside the bare dark skin round his eyes, in front view."""
    return form.leather(p[:,0],p[:,1])+100*(p[:,2]<14)


def near(p,path):
    """Distance to a line drawn on the side of his face, the same on both sides."""
    x,y=abs(p[:,0]),p[:,1]; d=np.full(len(p),99.)
    for a,b in zip(path[:-1],path[1:]): u=np.subtract(b,a); k=np.clip(((x-a[0])*u[0]+(y-a[1])*u[1])/(u@u),0,1); d=np.minimum(d,np.hypot(x-a[0]-k*u[0],y-a[1]-k*u[1]))
    return d


class Wave:
    """Smooth deterministic noise."""
    def __init__(self,scale,n=14,seed=1):
        r=np.random.default_rng(seed); self.k=r.normal(size=(n,3))/scale; self.a=r.uniform(0,6.28,n); self.n=n
    def __call__(self,p): return np.sin(p@self.k.T+self.a).sum(1)/np.sqrt(self.n/2)


NOSE=np.array([0,-20,62.])


def flow(p,n):
    """Hair lies away from the nose, parts round the eyes and falls on the cheeks."""
    v=unit(p-NOSE); x=abs(p[:,0]); y=p[:,1]
    v[:,1]-=.55*step(x-28,20)*step(-y+4,24); v[:,1]+=.35*step(y-6,14)*step(26-x,14)
    a=np.c_[np.sign(p[:,0])*(x-20.9),y-.4,np.zeros(len(p))]; g=aperture(p)
    v+=1.5*unit(a)*np.exp(-(np.maximum(g,0)/5)**2)[:,None]
    v+=np.c_[W1(p),W2(p),W1(p[:,[2,0,1]])]*.09
    return unit(v-(v*n).sum(1,keepdims=True)*n)


W1,W2,W3,W4=Wave(9,seed=2),Wave(7,seed=3),Wave(4,seed=4),Wave(16,seed=5)


def dome(p):
    """The middle of his crown, where longer, more upright fur rounds the flat skull between his ears (portrait 48)."""
    return np.exp(-(p[:,0]/28)**4)*step(p[:,1]-27,10)*step(p[:,2]+44,20)*step(16-p[:,2],14)


def cheek(p):
    """Where his dark mask runs out into the white of his cheeks and ruff."""
    return step(-p[:,1]+8,14)*step(abs(p[:,0])-20,12)


def length(p):
    r=np.linalg.norm(p-NOSE,axis=1); x=abs(p[:,0]); y=p[:,1]
    L=np.interp(r,[7,12,20,32,50,75,105],[1.0,1.9,4.0,7.4,11.5,16,22])
    top=step(y-8,16); L=L*(1-top)+np.minimum(L,6.8+(1.6+2.8*np.exp(-(p[:,0]/15)**2))*dome(p)+11*step(-p[:,2]-38,18))*top       # fuller in the middle of his crown; toward the nape it grows into his body coat
    L*=1+.35*step(x-30,16)*step(-y+2,16)
    chin=step(chin_fan(p)+1.2,2.4); L=L*(1-chin)+(1.5+5.5*step(form.mouth_line(p[:,0])-y-9,7))*chin       # velvet short under his lip, longer below
    above=y-form.mouth_line(p[:,0]); L=np.where((above>0)&(x<14)&(p[:,2]>38),np.minimum(L,.5+.55*above+3.5*step(x-10.2,3.4)),L)      # no hair of his upper lip hangs over the dark of his mouth
    side_=np.exp(-(above/5)**4)*step(x-13,5)*step(25-x,8)*(p[:,2]>18); L=L*(1-side_)+np.minimum(L,2.2)*side_      # nor over the line it leaves along his muzzle
    over,fore=form.ear_mouth(x,y,p[:,2]); open_=step(over+3,7)*step(x-16,5)*step(57-x,6)*step(fore+16,6); L=L*(1-open_)+np.minimum(L,3.0+.35*np.maximum(fore,0))*open_      # short before the ear's opening, which stands clear of the brow
    L=L+8*step(-y-36,12)*step(28-p[:,2],18)*step(p[:,2]+40,30)      # soft hair hangs from his jaw into his ruff, so no edge shows
    return np.minimum(np.minimum(L,1.5+1.3*np.maximum(aperture(p),0)),.8+1.35*np.maximum(rim(p),0))


def comb(p,n,t,L,lift,k=8):
    """Grow each hair through the head's own distance field, so it hugs the form."""
    out=np.empty((len(p),k,3),'f'); out[:,0]=p; q=p.copy(); ds=L/(k-1)
    for i in range(1,k):
        a=lift*(1.05-.85*(i-1)/(k-2)); q=q+(t*np.cos(a)[:,None]+n*np.sin(a)[:,None])*ds[:,None]; out[:,i]=q
        if i in(2,4,6):
            n=normal(q); t=unit(t-(t*n).sum(1,keepdims=True)*n)
    return out


def clump(c,L,size,power):
    """Tips gather toward neighbours, the way soft fur breaks into locks."""
    tip=c[:,-1]; pick=R.choice(len(tip),max(1,int(len(tip)/size)),replace=False); d,j=cKDTree(tip[pick]).query(tip,workers=-1)
    s=np.linspace(0,1,c.shape[1])[None,:,None]; near=np.exp(-(d/(.22*L+.3))**2)[:,None,None]
    return c+(c[pick[j]]-c)*s**1.6*near*power


SWELL=[Wave(5.6,18,seed=61),Wave(2.4,18,seed=62)]
def ripple(p,d):
    """Soft waves in the lie of his coat, 15 to 30 mm apart. -> (how steeply the coat rises along its lie, how high it stands), each about -1 to 1."""
    h=lambda q:.72*SWELL[0](q*[1,1,.8])+.42*SWELL[1](q); return np.clip((h(p+d*2)-h(p-d*2))*1.1,-1.6,1.6),np.clip(h(p)*.7,-1.3,1.3)


def locks(g,L,size,power):
    """His hairs gather into flat overlapping locks, `size` mm wide. -> (the hairs, how near the rim of its lock each one is, a number the lock shares)"""
    root=g[:,0].astype(float); cell=np.floor((root+R.uniform(0,size,3))/size).astype(int); order=R.permutation(len(root)); _,first=np.unique(cell[order],axis=0,return_index=True); c=order[first]
    far,j=cKDTree(root[c]).query(root,workers=-1); s=np.linspace(0,1,g.shape[1])[None,:,None]; near=np.exp(-(far/(1.1*size))**4)*power*np.interp(L,[4,11],[.15,1])
    return g+(g[c[j]]-g)*s**1.5*near[:,None,None],np.clip(far/(.75*size),0,1)**2,R.normal(size=len(c))[j]


def shade(col,white,plush,rim_a,rim_b,slope,high):
    """No light in the game falls between his locks, so the hairs carry it: darker toward the rims and in the hollows of the ripples, lighter on the crests."""
    s=np.linspace(.35,1,col.shape[1])[None]; dim=1-(plush*(.26*rim_a+.20*rim_b))[:,None]*s+(plush*(.13*high-.17*slope)*np.where(white,1.5,1))[:,None]*s; return col*np.where(white[:,None],1-(1-dim)*.8,dim)[...,None]


def along(f,c,at=(1,4,7)):
    """A field at a few places along every hair, joined up smoothly from root to tip."""
    return np.stack([f(c[:,i]) for i in at],1)@np.array([np.interp(np.arange(c.shape[1]),at,row) for row in np.eye(len(at))])


AGOUTI=np.array([(.042,.036,.032),(.043,.036,.030),(.058,.046,.036),(.118,.089,.061),(.212,.164,.115),(.175,.133,.092),(.096,.074,.055),(.050,.039,.030)])
AGOUTI*=1.22
DARK=np.array([(.014,.012,.011),(.012,.010,.009),(.010,.008,.007),(.009,.007,.006),(.009,.007,.006),(.007,.0055,.005),(.005,.004,.0035),(.004,.003,.003)])
WHITE=np.array([.74,.70,.65])


def dye(q,n,M,lock,fade,k=8):
    N=len(q); u=lambda w=1.:R.normal(size=N)*w; s=lambda d,w=.8:R.random(N)<np.clip(.5+(d+u(.35))/w,0,1)
    x,y=q[:,0],q[:,1]
    # Locks, not a wash: neighbouring hairs share a tone, a few stay pale.
    dark=.55+.10*step(y-20,22)+.35*step(-q[:,2]-60,30)+.22*W4(q)+.20*W3(q*[1.8,.4,.4])+lock*.27
    dark=np.maximum(dark,np.clip(.5+(M.get('dark_stripe')+.35)/1.4,0,1)*1.05); dark=np.where(R.random(N)<.10,dark-.3,dark)
    # The top of his head is ticked grey-brown like his cheeks. The lines of his brow run back over it between the ears, and only behind the ears do they close to a dark middle (photos 8, 9, 13 and 59).
    a=streaks(q)[0]; on=step(.54-a-.12*step(y-30,20)+.06*W3(q*[.5,.9,.9]+11),.26); here=step(y-9,9)*step(38-abs(x),12); far=step(-q[:,2]+2,26)*step(24-abs(x),14)
    dark=dark*(1-here)+here*((.38+.10*W4(q)+.12*W3(q*[1.8,.6,.6])+lock*.20)*(1-on)+1.12*on+.42*far)
    # His crown is a near-black cap, a soft-edged one: 28 mm wide between the ears, from the top of his blaze back to his nape (photos 2, 7, 44, 48 and 55).
    cap=.90*step(23+.10*np.maximum(y-20,0)-abs(x)+4.5*W3(q*[1.3,.25,.25])+2.2*W4(q*1.7)+lock*2,26)*step(y-23+4.0*W3(q*[1.2,.3,.3])+lock*1.5,14)*step(26-q[:,2]+y-20+5*W3(q*[1.2,.3,.3])+lock*2,20); dark=dark*(1-cap)+cap*(.95+.07*W4(q)+.07*W3(q*[1.6,.5,.5])+lock*.10)
    bar=np.exp(-(((abs(x)-16.6-.12*(y-13)+.5*W3(q*.5))/2.5)**2+((y-13.5)/6.2)**2)**2)*step(q[:,2],10); dark=dark*(1-bar)+1.06*bar      # a dark bar beside the blaze over each inner corner
    over,fore=form.ear_mouth(x,y,q[:,2]); foot_=step(over+5,8)*step(x-19,6)*step(56-x,5)*step(5-fore,8)*step(fore+18,6); dark=dark*(1-foot_)+(.42+.12*lock)*foot_
    # A thin dark rim, then the pale fur above and outside each eye.
    g=aperture(q); dark=dark+.6*np.exp(-(g/1.5)**2)-.55*np.exp(-((g-5)/3.2)**2)*step(y-1+.3*(x-22),6)
    # From the outer corner a dark line runs back over his cheek, with a fainter one below it, and under the outer half of the eye lies tabby fur (photos 4, 44 and 48).
    up_,low_=near(q,((30.3,4.9),(37,5.6),(43,3.8),(48,-1.5),(51,-7.5))),near(q,((29,-2.4),(36,-4.2),(42,-8),(46,-12.5))); seen=step(q[:,2]+6,16); line=np.maximum(np.exp(-(up_/2.1)**4),.8*np.exp(-(low_/1.8)**4))*seen; dark=dark*(1-line)+1.05*line; below=np.exp(-(near(q,((33,1.2),(39,.6),(44,-3)))/2.4)**2)*seen*(1-line); dark=dark-.22*below
    back=step(-q[:,2]-26,22)*step(y+34,16)*step(40-abs(x)+.4*np.maximum(y-10,0),12); dark=dark*(1-back)+(NAPE(q)+lock*.08)*back      # behind his ears the lines of his crown run on down the nape
    dark=np.maximum(dark,cap*(1-back)+back*(.9*step(cap,.6))); dark=np.clip(dark+u(.09)*(1-.8*cap),0,1)[:,None,None]
    top=(step(y-10,18)*step(38-abs(x),16)*step(q[:,2]+45,40)*(1-back))[:,None,None]; c=AGOUTI[None]*(1-dark)*(1-.74*top)+DARK[None]*(1-.35*top)*dark; c=c*np.exp(u(.08))[:,None,None]; face_=(step(q[:,2]+20,24)*(1-cap))[:,None,None]; c=c*(1+face_*(np.array((1.03,.95,.83))*(1-.24*step(y-6,10)*step(abs(x)-22,10))[:,None,None]-1)); c=c*(1-.38*cap**2*step(q[:,2]+60,50))[:,None,None]      # warm brown, deeper on his temples; light lifts black fur, so his cap is dyed darker than it looks
    warm=(.55*np.exp(-((abs(x)-47)/14)**2-((y+1)/14)**2-((q[:,2]+31)/14)**2))[:,None,None]; c=c*(1-warm)+np.array([.25,.35,.55,.85,1,.95,.8,.6])[None,:,None]*np.array((.150,.094,.046))*np.exp(u(.12))[:,None,None]*warm      # warm ochre below and behind each ear
    e=cheek(q); h=np.clip(.5+(fade+e[:,None]*1.0*W3(q*[.7,1.6,.7])[:,None]-(1.2*step(y-4,14)*step(q[:,2],20)-lock*(.35+.35*e)-u(1.)*(.7+.9*e))[:,None])/(3.2+4.2*e)[:,None],0,1); h=(h*h*(3-2*h))[...,None]; soft=step(-q[:,2]-2,30); c=c*(1-h)+WHITE*np.exp(u(.04)+soft*lock*.11)[:,None,None]*(1-.50*soft[:,None]*np.exp(-np.arange(k)/1.6))[...,None]*h; white=h[:,4,0]>.5      # on his cheeks dark and white hairs overlap over several millimetres
    # The patch on his lip is ochre with near-black flecks, thickest at its rim and beside the nostril.
    p_=lip_patch(M.get('patch'),q); k_=.97*np.clip(.5+(p_+.5+u(.6)+.6*W3(q*2.3+3))/2.8,0,1); k_=(k_*k_*(3-2*k_))[:,None,None]; fleck=np.clip(.5+(W3(q*1.5)-1.35+1.5*step((abs(x)-14)*.8+(y+27.5)*.6-1.5,6)+u(.2))/1.1,0,1)[:,None]
    c=c*(1-k_)+((np.array((.50,.235,.078))*(1-fleck)+np.array((.040,.026,.018))*fleck)*np.exp(u(.18))[:,None])[:,None]*k_
    k_=s(np.where((y>-40)&(q[:,2]>30),M.get('patch_dark'),-9)+.4,.8); c[k_]=np.array((.022,.015,.011))*np.exp(u(.2))[k_,None,None]
    # Under his lip the dark is a soft smudge (photos 36, 48 and 54): every hair takes some of it, none stands out as a spike.
    k_=.97*np.clip(.5+(chin_fan(q)+u(.25)+.35*W3(q))/3.0,0,1); k_=k_[:,None,None]; c=c*(1-k_)+(np.array((.088,.070,.066))*(1+1.1*step(-y-38.5,6))[:,None])[:,None]*np.exp(u(.10))[:,None,None]*k_
    k_=.85*np.clip(.5+(M.get('bridge_pink')+u(.6))/4,0,1)[:,None,None]; c=c*(1-k_)+np.array((.52,.345,.31))*np.exp(u(.05))[:,None,None]*k_      # the hairs on his pink bridge are so fine that the skin shines through
    k_=(.88*whisker_dots(q)*np.clip(1-.5*(p_>0),0,1))[:,None,None]; c=c*(1-k_)+np.array((.23,.165,.125))*k_
    k_=(.40*lip_side(q))[:,None,None]; c=c*(1-k_)+np.array((.15,.105,.095))*k_
    f=s(M.get('freckle'),.8)&(R.random(N)<.75); c[f]=(.09,.07,.065)
    return c,white


NAPE=lambda p:.9+0*p[:,0]
BODY_WHITE=lambda p:p[:,2]+84+10*W4(p)+.25*(p[:,1]+60)


def chin_fan(p):
    """The dark under his lip, in mm, positive on it: as wide as his mouth at its corners, then a fan that narrows to a round tongue (photos 4, 38, 44, 47 and 48)."""
    x=abs(p[:,0]); lip=form.mouth_line(p[:,0])-p[:,1]; foot=-36.4-6.0*np.sqrt(np.clip(1-(x/10.6)**1.7,0,1))
    return np.where((p[:,2]>30)&(p[:,1]<-30),np.minimum(np.minimum((10.8-x)*.55,lip+.8),(p[:,1]-foot)*.42),-9)


def lip_side(p):
    """Along the side of his muzzle the line of his mouth runs on back under the pad (photos 36, 54 and 60). From the front it stays out of sight, so his mouth stays small."""
    x=abs(p[:,0]); line=p[:,1]-form.mouth_line(p[:,0])
    return np.exp(-((line+.3)/.9)**2)*step(x-14,6)*step(25-x,8)*(p[:,2]>18)


def lip_patch(d,p):
    """The brown patch as traced, but it ends where his lip turns to the side: 14 mm long from the nostril (photo 6)."""
    return np.minimum(d,(p[:,0]+20.5)*.9)


def whisker_dots(p):
    """The brownish dots his whiskers grow from: four curved rows that run back over each pad (photos 6, 36, 47 and 54)."""
    x,y,d=abs(p[:,0]),p[:,1],p[:,2]; back=np.hypot(np.maximum(x-7,0),np.maximum(60-d,0)); r=(-23.5-.10*back-y)/2.5; row=np.round(r); a=back/3.5+.5*(row%2)
    dot=np.exp(-((r-row)/.34)**2-((a-np.round(a))/.30)**2); return dot*(row>=0)*(row<=3)*step(x-8.5,2)*step(23-back,6)*(d>30)


def streaks(p):
    """Near-black lines that run down his forehead into the top of the blaze, white wisps between them (photos 8, 44, 46, 57 and 59).
    -> (0 in the middle of a line to 1 between two, how far down that line reaches in mm, where on his face this happens)"""
    x,y=p[:,0],p[:,1]; calm=1-.75*step(y-27,14); u=x/(1+.010*np.clip(y-14,-10,40))+1.5*W3(p*[.30,.45,.30])*calm+.5*W3(p*[.8,.5,.8]+9)*calm+1.1*W4(p*[.5,.5,.5]+3)*(1-calm); i=u/5.4+.32; n=np.floor(i); a=abs(i-n-.5)*2+(.30*calm+.06)*W3(p*[1.2,.35,.8]+4)      # 0 in the middle of a line, 1 between two
    return a,7.2+2.9*np.sin(n*2.4+.7)+2.1*np.sin(n*5.1),step(y-9,9)*step(p[:,2]-4,14)*step(33-abs(x),9)


def blaze(M,p):
    """His white: traced on the face, then the bib, socks and belly line."""
    w=M.white(); body=BODY_WHITE(p); a,deep,here=streaks(p); deep=.62*deep; w=w-20*step(p[:,1]-26,5)*(p[:,2]>-10); t=np.clip(.90-np.maximum(w,-6)/np.maximum(deep,1.5)*.9,0,1.25); w=np.where(w>-6,w*(1-here)+here*np.minimum(w+3,2.4*(a-t)+.10*w+2*np.maximum(w-deep,0)),w)      # every line tapers downward, every white wisp upward
    # White hairs lie outward and cover their border, so it is drawn inside the traced one: narrowest at his brow, and off the outer half of the lower lid.
    x,y=p[:,0],p[:,1]; front=step(p[:,2]-8,12); brow=np.where(x>0,np.interp(y,[4,7,10,15,20,24],[16.5,14.8,13.4,12.2,11.,8.]),np.interp(y,[4,7,10,15,20,24],[16,14.2,13.,11.8,10.6,7.6]))+.7*W3(p); w=np.where(y>2,w+front*step(y-4,4)*(np.minimum(w,1.6*(brow-abs(x)))-w),w)
    under=np.minimum(abs(x)-21,y+9.5+.32*(abs(x)-21))+.8*W3(p*1.3); w=np.where(y<6,w+front*(np.minimum(w,-1.6*under)-w),w)
    w=w+5.5*step(-x-33,10)*step(-y-1,8)*step(p[:,2]+22,20)      # shaping his jaw drew the edge of his dark cheek down with it; on this side it lies higher (photo 6). Only where his cheek faces sideways
    w=np.maximum(w,14*step(-p[:,1]-43,4)-7)          # no photo shows under his chin; it is white
    w=np.minimum(w,body+60*step(p[:,2]+13,16))       # behind his cheek the dark of his nape comes down to the ruff
    low=(p[:,1]<-18)&(p[:,2]<-12); w=np.where(low,np.maximum(w,np.minimum(body,20)-4),w); t=np.maximum(step(-p[:,2]-52,22),step(-p[:,1]-58,18)*step(abs(p[:,0])-0,1)); return w*(1-t)+body*t


def rest_body(m):
    big=solid(3.,np.array([-112,-152,-300.]),(112,60,50)); q=big.triangles_center
    big.update_faces(~((q>LOW+1.5)&(q<np.array(HIGH)-1.5)).all(1)); big.remove_unreferenced_vertices(); return trimesh.util.concatenate([m,big])


def main(h=.6,thousand=400,loaf=True,save='build/face/head.npz'):
    t0=time.time(); form.RECESS=False; m=even(solid(h)); form.RECESS=True; m=trimesh.Trimesh(form.recede(np.asarray(m.vertices)),m.faces,process=False)
    if loaf: m=rest_body(m)
    V=np.asarray(m.vertices); Nn=normal(V,.3); print('skin',len(V),round(time.time()-t0,1))
    M=Markings(V,Nn,V[::3]); s=lambda d,w=.8:np.clip(.5+d/w,0,1)[:,None]
    skin=np.full((len(V),3),(.060,.047,.038)); skin=skin*(1-.88*(step(V[:,1]-15,16)*step(34-abs(V[:,0]),16)*step(V[:,2]+45,40))[:,None]); mix=lambda c,d,col:c+(np.array(col)-c)*d
    k_=np.clip(NAPE(V),0,1)[:,None]; skin=mix(skin,step(-V[:,2]-26,22)[:,None],np.array((.025,.0195,.0145))*(1-k_)+np.array((.0050,.0040,.0033))*k_)
    white=blaze(M,V); skin=mix(skin,s(white,2),(.70,.57,.51)); pink=M.get('bridge_pink'); skin=mix(skin,s(pink,5),(.47,.32,.285))
    leather=M.get('nose'); black=M.get('noseblack'); front=V[:,2]>48
    skin=mix(skin,np.clip(.5+leather/(1+3*step(V[:,1]+17,4)),0,1)[:,None],(.43,.235,.235)); skin=mix(skin,s(black,.6),(.018,.012,.011)); skin=mix(skin,s(M.get('freckle'),.8)*.8,(.10,.07,.065))
    skin=mix(skin,.8*s(lip_patch(M.get('patch'),V)-1,4),(.42,.200,.075)); skin=mix(skin,.95*s(chin_fan(V)+.2,3),(.085,.066,.062)); lip_=form.mouth_line(V[:,0])-V[:,1]; skin=mix(skin,(np.exp(-((lip_-.4)/.8)**2)*step(13.6-abs(V[:,0]),3.6)*(V[:,2]>30))[:,None],(.016,.011,.011))
    groove=np.exp(-(V[:,0]/1.1)**4)*step(-V[:,1]-28.5,1)*step(V[:,1]+32.6,1)*(V[:,2]>45); skin=mix(skin,groove[:,None],(.36,.20,.20))
    gap=aperture(V); edge=np.clip(.5-rim(V)/.5,0,1); skin=mix(skin,edge[:,None],np.array((.012,.009,.008))+form.TEAR(V[:,1])*form.tear(V[:,0],V[:,1])[:,None])      # the skin in the inner corner of his eye is a dusky pink
    inner=np.clip(1-np.hypot((abs(V[:,0])-13.6)/1.4,(V[:,1]+3.8)/1.3),0,1)*(gap<50); skin=mix(skin,inner[:,None]*.2,(.30,.13,.12))
    hole=form.nostril(abs(V[:,0]),V[:,1],V[:,2],0); skin=mix(skin,np.clip(1-(hole+.05)/.35,0,1)[:,None],(.045,.017,.019))
    bare=np.maximum(np.maximum(leather,np.where(front,black,-9)),1.0-np.maximum(hole,0)); wet=np.maximum(edge*.7,np.clip(.5+bare,0,1)*.6)

    # Roots, evenly by area, thinner where the coat really is thin.
    A=m.area_faces; P3=V[m.faces]; w=A*np.interp(P3[:,0,2],[-120,-60,-30],[.55,.75,1.])*np.interp(P3[:,0,1],[-130,-75,-50],[.65,.85,1]); was=A*np.interp(P3[:,0,2],[-120,-60,-30],[.16,.35,1.])*np.interp(P3[:,0,1],[-130,-75,-50],[.35,.6,1]); count=int(thousand*1000*w.sum()/was.sum()); print('head hairs',count)      # `thousand` sets how dense his face is; the back of his head comes on top
    f=R.choice(len(A),count,p=w/w.sum()); a,b=R.random((2,count)); q=a+b>1; a[q],b[q]=1-a[q],1-b[q]
    p=P3[f,0]+(P3[f,1]-P3[f,0])*a[:,None]+(P3[f,2]-P3[f,0])*b[:,None]; vi=m.faces[f,0]
    keep=(bare[vi]<-.15)&(gap[vi]>.75)&(rim(p)>.1)&(R.random(count)<np.where(pink[vi]>0,.55,1)); keep&=(p[:,1]>-138)&(groove[vi]<.4)
    p=p[keep]; n=normal(p); L=length(p); N=len(p); e_,_,_,T_,_=form.ear_sheet(); foot=e_[T_<.10]; foot=np.concatenate([foot,foot*[-1,1,1]]); tuft=np.exp(-(cKDTree(foot).query(p,workers=-1)[0]/9)**2); L=L+8*tuft*np.clip(14-L,0,6)/6      # fur climbs round the foot of each ear, so that it grows out of his head from every side
    over,fore=form.ear_mouth(*p.T); tuft*=1-step(fore+7,5)*step(over+9,6); L=length(p)+8*tuft*np.clip(14-length(p),0,6)/6      # but not in front, where it would close the opening
    pad=(abs(p[:,0])<40)&(p[:,1]<-4)&(p[:,2]>25); on=np.zeros(N); on[pad]=np.clip(.5+(Markings(p[pad],n[pad],V[::3]).get('patch')+1)/3,0,1); kind=R.choice(3,N,p=(.56,.40,.04))
    back=step(-p[:,2]+2,34)*(1-np.exp(-(cKDTree(foot).query(p,workers=-1)[0]/11)**2)); L=np.where(L>8,L-(L-8)*.45*back,L); slope,high=ripple(p,flow(p,n)); slope,high=slope*back,high*back      # behind his face the coat is short, flat and dense, like that of his body
    L*=np.array([.66,1,1.22])[kind]*R.uniform(.9,1.06,N); d=unit(flow(p,n)+R.normal(size=(N,3))*.06); d=unit(d-(d*n).sum(1,keepdims=True)*n)
    lift=np.radians(np.array([46,38,34])[kind]+R.normal(size=N)*3)+.10*step(L-9,8)
    lift=lift*(1-.6*on)*(1-.35*dome(p))+np.radians((5+11*np.exp(-(p[:,0]/17)**2))*dome(p)+22*tuft*(1-.6*dome(p)))+np.radians(R.normal(size=N)*3)*cheek(p)
    lift=lift*(1-.22*back)+np.radians(9)*slope; c=comb(p,n,d,L,lift); c=clump(c,L,26,.10); c=clump(c,L,7,.07); c,rim_a,lock_a=locks(c,L,9.,.34*back); c,rim_b,lock_b=locks(c,L,3.6,.50*back)
    s_=np.linspace(0,1,8)[None,:,None]; wob=np.stack([Wave(1.1,8,20+i)(p+R.normal(size=(N,3))*.8) for i in range(3)],1)[:,None]; c+=wob*np.sin(s_*5+R.random((N,1,1))*6)*s_*(L*.012)[:,None,None]
    g=aperture(c.reshape(-1,3)).reshape(N,8); ok=(g>.1).all(1); c,n,L,kind=c[ok],n[ok],L[ok],kind[ok]; N=len(c); back,slope,high,rim_a,rim_b,lock_a,lock_b=(a[ok] for a in (back,slope,high,rim_a,rim_b,lock_a,lock_b))
    pick=c[R.choice(N,N//22),0]; lock=R.normal(size=len(pick))[cKDTree(pick).query(c[:,0],workers=-1)[1]]; lock=lock*(1-back)+(.7*lock_a+.7*lock_b)*back
    print('combed',N,round(time.time()-t0,1))
    col,wh=dye(c[:,4]*.6+c[:,3]*.4,n,Markings(c[:,4],n,V[::3]),lock,along(lambda q:blaze(Markings(q,n,V[::3]),q),c)); under=(kind==0)&~wh; col[under]=col[under]*.35+np.array((.085,.063,.046))*.5*np.clip((col[under].mean((1,2))-.012)/.05,.05,1)[:,None,None]      # the undercoat of his black fur is dark as well
    col=shade(col,wh,back,rim_a,rim_b,slope,high)
    k_=.75*along(lambda q:whisker_dots(q)*(abs(q[:,2])<70),c,(1,2,3,4,5,6,7))[...,None]; k_=k_.reshape(N,8,1); col=col*(1-k_)+np.array((.17,.115,.085))*k_      # the dots show through whichever hair lies over them
    fill=np.sqrt(np.maximum(1,2.4e6/(thousand*1000))); rad=np.array([.0125,.0135,.019])[kind]*fill*np.interp(L,[1,3,9],[.62,.8,1])*np.interp(c[:,0,2],[-120,-60,-30],[1.35,1.2,1.])*R.uniform(.8,1.2,N)

    # Ears: a thin sheet, dense fur behind, pale wisps across the hollow.
    e,ef,S,T,F=form.ear_sheet(); sides=[]; hc,hr,hk=[],[],[]
    tri=np.vstack([ef[:,[0,1,2]],ef[:,[0,2,3]]])
    for sign in(1,-1):
        v=e.copy()
        if sign<0: v=np.c_[-e[:,0]-3.6*T,e[:,1]-1.0*T,e[:,2]]
        tt=tri if sign>0 else tri[:,::-1]; em=trimesh.Trimesh(v,tt,process=False)
        ec=np.where(F[:,None]>0,(.275,.205,.180),np.array((.085,.046,.025))+(np.array((.020,.015,.012))-np.array((.085,.046,.025)))*step(T-.42,.55)[:,None]); edge=np.maximum(np.clip((abs(S)-.955)/.045,0,1),np.clip((T-.95)/.04,0,1))[:,None]; ec=ec+(np.array((.165,.095,.050))-ec)*edge*.9
        hollow_=np.exp(-((S+.62)/.36)**2)*(1-.55*T)*F; lobe=np.exp(-((S-.80)/.20)**4-((T-.13)/.095)**4)*F; notch=np.exp(-((S-.62)/.30)**2-((T-.235)/.045)**2)*F; ec=ec*np.maximum(1-.42*hollow_-.30*np.clip(1-T/.30,0,1)*F,.42)[:,None]; ec=ec+(np.array((.30,.215,.19))-ec)*(.8*lobe)[:,None]; ec=ec*(1-.7*notch)[:,None]; sides.append((v,tt,ec))      # darkest next to the front rim and low in the hollow
        a_=em.area_faces.copy(); ne=int(thousand*1000*.13); j=R.choice(len(a_),ne,p=a_/a_.sum()); b1=R.dirichlet((1,1,1),ne); tv=tt[j]
        r=(v[tv]*b1[...,None]).sum(1); nn=em.face_normals[j].copy(); sv=(S[tv]*b1).sum(1); tv_=(T[tv]*b1).sum(1); fr=(F[tv]*b1).sum(1)>.5; nn*=np.sign(nn[fr,2].mean())       # the steep front margin faces sideways, so trust the winding
        axis=unit(np.array([sign*31.,48,-15])); out=np.array([sign*1.,.0,-.12]); wis=fr&(R.random(ne)<1.5*np.interp(sv,[-.95,-.55,-.2,.35,.7,.95],[0.,.10,.28,.40,.22,.02])*np.interp(tv_,[.05,.2,.62,.85],[.25,1.,.7,0.]))      # muted skin, a sparse veil of fine pale hairs across the middle, none on the rim or tip (photos 44, 47 and 48)
        keep=~fr|wis|(abs(sv)>.965)
        dirn=np.where(fr[:,None],axis*1.0+out*np.clip(.55-sv*.5,0,1)[:,None],axis+np.outer(sv*.25,out)); dirn=unit(dirn+R.normal(size=(ne,3))*.10); dirn=unit(dirn-(dirn*nn).sum(1,keepdims=True)*nn)
        Le=np.where(fr,np.where(sv<.2,R.uniform(5,11,ne),R.uniform(3,6,ne)),R.uniform(3,5.5,ne)+5*np.clip(1-tv_/.4,0,1))*np.clip(1.25-.75*tv_,.4,1); Le=np.where(abs(sv)>.955,np.minimum(Le,1.3),Le)
        an=np.where(fr,.42,.30); st=np.linspace(0,1,8); path=r[:,None]+dirn[:,None]*(Le[:,None]*st)[...,None]+nn[:,None]*(Le[:,None]*(np.sin(an)[:,None]*(st-.62*st**2)))[...,None]
        path=path[keep]; fr,sv,tv_,Le=fr[keep],sv[keep],tv_[keep],Le[keep]; k=len(path)
        dk=np.clip(.80+.16*step(tv_-.3,.5)+R.normal(size=k)*.12,0,1)[:,None,None]; cc=AGOUTI[None]*(1-dk)+DARK[None]*dk; pale=fr&(abs(sv)<.955); warm_=((~fr)*step(.40-tv_,.5))[:,None,None]; cc=cc*(1-.75*warm_)+np.array([.3,.4,.6,.85,1,.95,.8,.6])[None,:,None]*(np.array((.105,.064,.036))+(np.array((.058,.043,.033))-np.array((.105,.064,.036)))*step(-.35-sv,.3)[:,None,None])*.75*warm_; cc[~fr]*=.28; cc[pale]=(np.array((.120,.093,.080))*np.linspace(.8,1.15,8)[:,None])[None]*np.exp(R.normal(size=k)*.15)[pale,None,None]; brim=fr&~pale; cc[brim]=np.array((.105,.060,.032))*np.exp(R.normal(size=k)*.12)[brim,None,None]      # one even colour round the rim, or its short hairs look like beads
        hc.append(path); hk.append(cc); hr.append(np.where(pale,.0055,.013)*fill*R.uniform(.7,1.1,k))
    c=np.concatenate([c,*hc]).astype('f'); col=np.concatenate([col,*hk]).astype('f'); rad=np.concatenate([rad,*hr]).astype('f')

    # Whiskers: four rows a side, the middle two longest, and brow bristles.
    W=[]; wr=[]
    for sign in(1,-1):
        for row in range(4):
            for i in range(4 if row in(1,2) else 3):
                a=np.array([sign*(11.5+3.0*i),-25.8-2.9*row-.35*i,58-3.6*i-1.1*row]); lx=(46+13*i)*(.72 if row in(0,3) else 1)*R.uniform(.62,1.15)
                v=unit(np.array([sign*1.,.30-.24*row+R.normal()*.13,.12-.13*i+R.normal()*.07])); t=np.linspace(0,1,24)[:,None]
                W.append(a+v*t*lx+np.array([sign*-.02,-.24-.05*row,-.30])*t**2*lx*R.uniform(.7,1.25)); wr.append(.036*R.uniform(.7,1.15))
        for i in range(3):       # few, uneven and dim, as in photos 44 and 48
            a=np.array([sign*(15.5+3.1*i+R.uniform(-1,1)),9.5+R.uniform(-.8,1.8),42-1.9*i]); lx=R.uniform(14,34); v=unit(np.array([sign*(.18+.2*i+R.uniform(-.12,.12)),.9+R.uniform(-.2,.1),.42])); t=np.linspace(0,1,24)[:,None]
            W.append(a+v*t*lx+np.array([sign*.34,-.10,-.42])*t**2*lx); wr.append(.015)
    np.savez(ROOT/save,points=V,faces=m.faces,normals=Nn,skin=skin,wet=wet,strands=c,dye=col,radius=rad,ears=np.array([s[0] for s in sides]),ear_faces=np.array([s[1] for s in sides]),ear_color=np.array([s[2] for s in sides]),whiskers=np.array(W,'f'),whisker_radius=np.array(wr,'f'))
    print(len(c),'strands',round(time.time()-t0,1),'s')


if __name__=='__main__': main(*[float(a) for a in sys.argv[1:]])
