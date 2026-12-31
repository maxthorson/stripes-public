"""Stripes' whole coat and skin in the standing rest -> build/motion/cat.npz

    .venv/bin/python art/motion/pelt.py [head voxel] [head thousands] [body thousands]

The head keeps the pipeline fitted to his portraits. The body's white and
tabby follow IMG_4299 for his right side and photos 53, 57 and 59 for the
rest; his two sides are not mirror images.
"""
import os,struct,sys,time
from pathlib import Path
import numpy as np
from matplotlib.path import Path as Outline
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(ROOT/'art/stripes'),str(ROOT/'art/motion')]
import body,rig,form,coat,face as skin
from form import step
from skeleton import *
R=np.random.default_rng(12); unit=coat.unit
swap=lambda n:n[...,[0,2,1]]
to_head=lambda p:np.stack([p[...,0],p[...,2]-HEAD[2],p[...,1]-HEAD[1]],-1)
to_cat=lambda q:np.stack([q[...,0],q[...,2]+HEAD[1],q[...,1]+HEAD[2]],-1)


def whole(x,y,d):
    x,y,d=np.broadcast_arrays(x,y,d); return body.whole(to_cat(np.stack([x,y,d],-1).astype(float)))


form.whole=whole
PALE=np.array([(.075,.066,.055),(.092,.081,.066),(.138,.121,.097),(.222,.195,.154),(.292,.257,.204),(.280,.246,.195),(.212,.186,.147),(.112,.098,.077)])*1.38       # between his stripes a warm grey-brown, a sixth to a tenth as bright as his white in daylight (second toy film, photo 8)
FLECK=coat.Wave(2.2,18,seed=71)      # small uneven patches in his ticking
W1,W2,W3=coat.Wave(34,seed=31),coat.Wave(13,seed=32),coat.Wave(5,seed=33)


def stroke(p,pts,w):
    """Signed distance inside a stroke of varying half width, seen from the side."""
    pts=np.array(pts,float); best=np.full(len(p),-99.)
    for a,b,wa,wb in zip(pts[:-1],pts[1:],w[:-1],w[1:]):
        u=b-a; t=np.clip((p-a)@u/(u@u),0,1); best=np.maximum(best,wa+(wb-wa)*t-np.linalg.norm(p-a-t[:,None]*u,axis=1))
    return best


def patch(p,poly):
    a=np.array(poly,float); d=np.full(len(p),1e9)
    for u,v in zip(a,np.roll(a,-1,0)):
        e=v-u; t=np.clip((p-u)@e/(e@e),0,1); d=np.minimum(d,np.linalg.norm(p-u-t[:,None]*e,axis=1))
    return np.where(Outline(a).contains_points(p),d,-d)


# White along the front of his left thigh, from two thirds down his flank into the groin, where it joins his belly. It
# lies lower than it once did here: standing side on, the flank above it is dark (third toy film, photos 15, 28, 33, 53).
LEFT_FLANK=[(8,146),(-6,172),(-28,193),(-56,211),(-90,230),(-111,237),(-99,217),(-87,197),(-74,179),(-56,161),(-36,142),(-8,136)]


def tail_place(p):
    """Distance along his tail in mm, and whether a point is on it."""
    s=np.full(len(p),-1.); d=np.full(len(p),1e9)
    for i,(a,b) in enumerate(zip(rig.TAIL[:-1],rig.TAIL[1:])):
        u=b-a; t=np.clip((p-a)@u/(u@u),0,1); q=np.linalg.norm(p-a-t[:,None]*u,axis=1); on=q<d; d[on]=q[on]; s[on]=(i+t[on])*TAIL_LENGTH
    return s,(s>4)&(d<34)&(p[:,1]<-190)


def legs(p):
    x,f,z=p.T; return (z<158)&(f>66)&(f<205),(z<150)&(f<-50)


def white_body(p):
    x,f,z=p.T; right=x<0; n=5*W1(p)+4*W2(p); front,hind=legs(p)
    # A broad dark band joins his back to his crown, as wide as his head between the ears. White lies only below it:
    # on his left a long tongue that runs up and back from the cheek to a point by the shoulder blade, on his right a
    # lower, rounder patch ahead of the shoulder (his toy films from above and photo 28).
    edge=np.where(right,np.interp(z,[40,120,165,207,242,270,300],[40,76,98,105,115,130,150]),np.interp(z,[90,175,215,255,290,310,330],[158,166,166,156,139,120,104]))
    top=np.where(right,np.interp(f,[110,140,160,185,215,250,285],[262,284,292,293,293,298,306]),np.interp(f,[112,130,150,172,195,215,250,285],[336,335,330,321,311,305,306,310])); w=np.minimum(f-edge,top-z)*.8; w=np.minimum(w,(abs(x)-np.where(right,34,26+.5*np.clip(168-f,0,60)))+3*np.maximum(top-4-z,0))
    # Underneath he is white from chin to groin without a break, as wide as shows when he rolls over (second toy film at
    # 5.3 to 6.5 s, photos 4193, 4303 and 3468). It ends where his side turns upward, so standing he shows only a sliver.
    half=np.interp(f,[-125,-100,-75,-45,-15,25,50,75,100],[22,31,46,60,66,63,55,48,44])-np.where(right,5.,0.)*step(-f-30,20); w=np.maximum(w,np.minimum(np.minimum(half-abs(x),(212-z)*.8),np.minimum(f+112,118-f)))
    sock=np.where(right,118.,np.interp(f,[90,170],[70,82]))-z
    w=np.where(front,np.maximum(np.where(right|(abs(x)<14),w,np.minimum(97-z,(f-84)*.8)),sock),w)
    # The inside of each foreleg is white up into the armpit, but for a small dark mark behind the elbow. Its outside keeps its rings.
    inner=np.interp(z,[40,140,175,215],[31,40,42,38])+.35*np.clip(f-np.interp(z,[42,138,228],[133,111,149]),-6,18)-abs(x); inner=np.minimum(inner,np.minimum(212-z,np.minimum(f-62,190-f))); inner=np.where(abs(x)>24,np.minimum(inner,np.hypot(f-95,(z-146)*.8)-16),inner); w=np.maximum(w,inner)
    elbow=patch(p[:,1:],[(60,222),(66,169),(100,140),(110,172),(98,204)]); w=np.where(right&(x<-42),np.minimum(w,-elbow),w)
    w=np.where(hind,np.maximum(np.where(right,80.,60.)-z,np.minimum(w,np.minimum(20.,z-132-.6*np.clip(-f-78,0,40)*step(abs(x)-30,8)))),w)      # no island of belly white on his inner shin
    w=np.where(right&hind,np.maximum(w,np.minimum(12-abs(z-141+.1*(f+110)),-f-84)),w)
    s=p[:,1:]; flank=np.where(right&(x<-25),stroke(s,[(-120,320),(-100,284),(-80,243),(-64,206),(-52,180),(-46,164)],[-4,-1.2,.6,1.8,1.2,-3]),-30)
    flank=np.where(~right&(x>25),patch(s,LEFT_FLANK)+2.6*W3(p*[.5,.3,1.1])+2.*W2(p),flank)
    w=np.maximum(w,flank); return np.where(tail_place(p)[1],-25,w)+n*np.where(hind|front,.6,.8)


def dark_body(p,n):
    """Mackerel bars over the ribs, a dark spine, barred legs and a ringed tail."""
    x,f,z=p.T; warp=f+.14*(z-238)*np.sign(f+20)+7*W1(p); a=2*np.pi*warp/17.5+.9*W2(p); side=np.clip(1-abs(n[:,2]),0,1)
    bars=step(np.sin(a)+.34*np.sin(a/2+1)-.14-.22*step(x-20,20)*step(-f-60,40)-.18*step(-x-20,20)*step(f-10,40)+.30*W1(p[:,[1,2,0]])+.12*W3(p*[.6,1.6,.6]),.55)*np.clip(side*2.4,.55,1)      # narrow and near black, every second one stronger, some of them broken
    saddle=np.exp(-(x/np.interp(f,[-196,-120,-50,30,100,135,165,200],[18,27,33,37,34,25,16,14]))**4)*(n[:,2]>.2)
    d=.03+.92*bars+.05*W2(p)+.10*W3(p*[1.5,.7,.7]); d=np.maximum(d,saddle*(.96+.10*W3(p*[1.5,.4,.7]))); k=step(f-140,26)*step(z-286,16); d=d*(1-k)+nape_dark(p)*k
    fore=.25+.85*step(np.sin(2*np.pi*(z-99.5+.10*f-13+1.6*W2(p))/16)+.25,.5); d=np.where(legs(p)[0],fore,np.where(legs(p)[1],.25+.80*step(np.sin(2*np.pi*(z+.35*f+3*W2(p))/21)-.05,.5),d))      # three close rings above the white of his foreleg
    s,on=tail_place(p); ring=.08+.98*step(np.sin(2*np.pi*(s+2*W2(p))/33)+.12,.45); ring=np.maximum(ring,.80*step(n[:,2]-.45,.3)*step(90-s,50)); return np.where(on,np.where(s>TAIL_LENGTH*TAIL_BONES-62,1.15,ring),d)


def nape_dark(p):
    """Dark lines run from his crown back over the nape and gather into the dark of his spine."""
    x,f,z=p.T; u=x*(1+.0035*np.clip(f-190,-60,60))+2.6*W1(p*[.35,.8,.35])+1.2*W2(p*[.3,1,.3]); line=step(np.cos(2*np.pi*u/15.5)-.02+.25*W1(p[:,[2,0,1]]),.8)
    return np.clip(.20+.80*line*step(34-abs(x),24)+.30*np.exp(-(x/20)**4)+.10*W3(p*[1.5,.4,.7]),0,1.1)


coat.NAPE=lambda q:nape_dark(to_cat(q))
coat.BODY_WHITE=lambda q:white_body(to_cat(q))


def haunch(p): x,f,z=p.T; return step(-f-12,34)*step(f+140,40)*step(z-132,36)*step(-z+235,40)*step(abs(x)-24,18)


def flow(p,n):
    """Hair runs back from his face, down his sides and legs and along his tail."""
    x,f,z=p.T; v=np.zeros_like(p); low=step(-z+200,60); v[:,1]=-1+.72*low; v[:,2]=-.55*np.clip(1-n[:,2],0,1)-1.3*low
    chest=step(f-150,26)*step(-z+305,40); v+=chest[:,None]*np.array([0,.9,-1.5]); v[:,0]+=np.sign(x)*.35*step(f-130,30)*(n[:,2]>-.2)
    v=v*(1-(k:=haunch(p)[:,None]))+k*np.array([0,-1.,-.32])      # over the fold of his flank it runs back, so a raised thigh never shows it end on
    for a,b in zip(rig.TAIL[:-1],rig.TAIL[1:]):
        near=(np.exp(-(np.linalg.norm(p-(a+b)/2,axis=1)/26)**4)*(f<-194))[:,None]; v=v*(1-near)+near*unit(b-a)*2
    paw=step(-z+32,14)[:,None]; v=v*(1-paw)+paw*np.array([0,1.1,-.35]); v+=np.c_[W2(p),W2(p[:,[1,2,0]]),W2(p[:,[2,0,1]])]*.06
    return unit(v-(v*n).sum(1,keepdims=True)*n)


def length(p,n):
    x,f,z=p.T; L=np.interp(z,[0,18,34,52,90,145,190,262],[3.3,4.4,5.8,8.6,14,23,28,24]); L=np.where((n[:,2]<-.3)&(z>95),24,L); L+=7*step(-f-150,26)*step(z-120,40); L+=8*step(f-150,30)*step(z-172,30); nape=step(z-300,16)*step(f-116,26); L*=1-.52*nape; L*=1-.62*step(f-206,30)*step(z-222,24)*step(-z+275,20)*(.25+.75*step(26-abs(x),18))      # belly, breeches behind his thighs, chest
    rim=(x>25)&(abs(f+50)<85)&(z>150); L[rim]*=1-.5*np.exp(-(patch(p[rim][:,1:],LEFT_FLANK)/11)**4)      # short along the edge of his flank patch, which folds when he loafs
    s,on=tail_place(p); return np.where(on,np.interp(s,[0,40,230,285],[27,25,22,16]),L)


POSES=(('walk',8),('run',3),('loaf_idle',1),('loaf_down',4),('sit_idle',1),('lie_idle',1),('crouch_idle',1),('side_idle',1),('wash_paw_l',2),('wash_paw_r',2))
PLAY=(('toy_play',12),('toy_hook',4),('toy_down',3))      # bent low over his toy, the skin of his neck and shoulders spreads up to half as wide again
def poses(clips=POSES):
    """Bone matrices of the poses his coat must survive: every kind he holds, or his walk alone when no clip is baked."""
    out=[]; gait=ROOT/'build/motion/walk.npz'
    for name,n in clips:
        f=ROOT/f'unreal/MeowAstra/Content/Motion/{name}.bin'
        if not f.exists(): continue
        r=f.read_bytes(); b,k,_,_=struct.unpack_from('<iiff',r); names=[r[16+24*i:40+24*i].rstrip(b'\0').decode() for i in range(b)]
        A=np.frombuffer(r,'<f4',offset=16+24*b).reshape(k,b,3,4)[np.arange(n)*k//n+(k//(2*n) if n>1 else 0)][:,[names.index(x) for x in rig.NAMES]].astype(float); A[...,3]*=10
        out.append(np.concatenate([A,np.broadcast_to([[[[0,0,0,1.]]]],(n,len(rig.NAMES),1,4))],2))
    if out: return np.concatenate(out)
    return np.load(gait)['matrices'][::6] if gait.exists() else np.zeros((0,len(rig.NAMES),4,4))


def opened(V,F,W):
    """How far each patch of skin spreads at most in any pose; it needs that much more hair."""
    area=lambda P:np.linalg.norm(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]),axis=1); most=np.ones(len(F)); a=area(V)
    for m in poses(clips=POSES+PLAY+(('wash_paw_l',5),('wash_paw_r',5))): B=(W@m.reshape(len(m),16)).reshape(-1,4,4); most=np.maximum(most,area(np.einsum('nij,nj->ni',B[:,:3,:3],V)+B[:,:3,3])/np.maximum(a,1e-4))
    return np.clip(most,1,3)


# Coats for the owner to choose from (COAT=name pelt.py). long: mm on his trunk; up: extra degrees it stands; stray: how unevenly it leans;
# big, small: how strongly it gathers into 12 and 4 mm tufts; wave: ripples; edge: shading round the tufts; blur: mm his markings bleed; fine: hair thickness; curl: crimp.
COATS=dict(
    plush=dict(long=9,up=38,stray=.10,big=.05,small=.15,wave=.5,edge=.5,blur=2.2,fine=.85,curl=1,more=1.3),
    teddy=dict(long=14,up=34,stray=.20,big=.20,small=.30,wave=1.,edge=.9,blur=3.2,fine=.85,curl=2,more=1.25),
    tufts=dict(long=17,up=22,stray=.10,big=.62,small=.60,wave=1.3,edge=1.8,blur=2.8,fine=.9,curl=1,more=1.15),
    cloud=dict(long=19,up=36,stray=.42,big=.10,small=.18,wave=.8,edge=.6,blur=4.5,fine=.72,curl=5,more=1.35),
    silk=dict(long=24,up=8,stray=.07,big=.45,small=.35,wave=1.5,edge=1.2,blur=3.0,fine=.75,curl=1.5,more=1.2))
STYLE=COATS.get(os.environ.get('COAT',''))


def body_coat(V,F,W,thousand):
    tri=V[F]; A=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2; c=tri.mean(1); w=A*np.interp(c[:,2],[0,36,60,110,160],[4.2,4.2,2.6,1.6,1.])
    side=step(abs(c[:,0])-34,10); throat=step(-c[:,2]+262+26*side,22)*step(-c[:,1]+246,14)*step(c[:,1]-150,30)*step(60+12*side-abs(c[:,0]),14); w*=np.maximum(np.clip((HEAD[1]-28-c[:,1])/30,0,1),throat)*(1+1.9*throat);      # the head's own hair thins out under his chin, so his breast fills it
    w[(c[:,2]<9)&(coat.normal(to_head(c))[:,1]<-.3)&(body.pads(c)[0]>-.6)]=0; more=opened(V,F,W); w*=more**1.5*(1+.8*haunch(c))*(1+1.1*step(c[:,2]-270,24)*step(c[:,1]-40,40)*step(-c[:,1]+235,14)); N=int(thousand*1000*(STYLE['more'] if STYLE else 1)); i=R.choice(len(F),N,p=w/w.sum()); b=R.dirichlet((1,1,1),N)
    q=to_head((tri[i]*b[...,None]).sum(1)); n=coat.normal(q); q=q-n*coat.field(q)[:,None]; p=to_cat(q); nc=swap(n)
    # Seen along its lie a hair covers nothing. His underfur stands every which way beneath the long hairs, so no view goes through to his skin.
    kind=R.choice(3,N,p=(.42,.55,.03)); L=length(p,nc); on_tail=tail_place(p)[1]; L=np.where(L>7.5,7.5+(L-7.5)*np.where(on_tail,.72,.40),L)*np.array([.74,1,1.05])[kind]*R.uniform(.90,1.05,N)      # short and dense like plush: long hairs read as straw
    # On his tabby back and sides only short tips show, each leaning its own way, so the coat looks finely flecked, never combed (photos of 26 December).
    mantle=~on_tail*step(p[:,2]-110,50)*step(-p[:,1]+176,24)*step(-white_body(p)+1,5); L=L-np.clip(L-4.6,0,None)*.74*mantle
    puff=(step(p[:,2]-105,60)*step(-p[:,1]+250,30)*~on_tail if STYLE else np.zeros(N))
    if STYLE: L=L*(1-puff)+puff*STYLE['long']*np.clip(length(p,nc)/23,.45,1.25)*np.array([.72,1,1.06])[kind]*R.uniform(.88,1.06,N); mantle=mantle*(1-puff)+.55*puff*mantle; stray=STYLE['stray']*puff
    else: stray=0.
    # Seen from the front the eye looks in between his hairs, and bars on tall fur melt together: on his body it lies flatter, and the bars are wide enough to hold.
    under=kind==0; d=unit(flow(p,nc)+R.normal(size=(N,3))*np.where(under,.16,.035+.235*mantle+stray)[:,None]); d=unit(d-(d*nc).sum(1,keepdims=True)*nc); slope,high=coat.ripple(p,d); lift=np.radians(np.array([34,27,30])[kind]+15*mantle*(1-puff)+puff*(STYLE['up'] if STYLE else 0)+R.normal(size=N)*np.where(under,9,2.5+7.5*mantle)+9*slope*(1+puff*((STYLE['wave'] if STYLE else 1)-1)))*np.interp(L,[4,10],[.7,1])*(1-.3*step(-p[:,1]+115,30)*step(p[:,2]-120,40)*step(-p[:,2]+290,30)*~tail_place(p)[1])*(1-.75*step(p[:,2]-300,16)*step(p[:,1]-116,26))      # flat over the nape, or it stands up behind his head as a tuft
    g=coat.comb(q,n,swap(d),L,lift); g,rim_a,lock_a=coat.locks(g,L,12. if STYLE else 9.,.34*(1-puff)+puff*(STYLE['big'] if STYLE else 0)); g,rim_b,lock=coat.locks(g,L,4.2 if STYLE else 3.6,.50*(1-puff)+puff*(STYLE['small'] if STYLE else 0)); s=np.linspace(0,1,8)[None,:,None]
    wob=np.stack([coat.Wave(1.4,8,40+j)(q+R.normal(size=(N,3))*.8) for j in range(3)],1)[:,None]; g=g+wob*np.sin(s*5+R.random((N,1,1))*6)*s*(L*.012*(1+puff*((STYLE['curl'] if STYLE else 1)-1)))[:,None,None]
    lock=.7*lock+.7*lock_a; m=to_cat(g[:,3])
    # Stripes are narrower than his hair is long, so tone follows each point along the hair.
    bleed=(R.normal(size=(N,3))*puff[:,None]*STYLE['blur']).astype('f') if STYLE else 0.
    dk=np.stack([dark_body(to_cat(g[:,0]*.6+g[:,i]*.4+bleed if STYLE else g[:,i]),nc) for i in range(8)],1)
    dk=dk+(lock*.05)[:,None]; dk=np.clip(dk+R.normal(size=(N,1))*.05,0,1)[...,None]
    grey=.20*step(-p[:,1]-5,80)[:,None,None]*~tail_place(p)[1][:,None,None]; pale=PALE[None]*(1-grey)+PALE[None].mean(-1,keepdims=True)*np.array((1.02,1.,.95))*grey
    # Beside his own white in the same picture his back is 4 to 10 % as bright (photos 19, 50, 59 and 60 and most others): a dark chocolate brown, its
    # stripes quiet. Only full sun turns it grey (photo 8). His leg bands and the rings of his tail stand out more.
    # The pale band sits at its own height on every hair, and hairs differ in tone: that is what flecks his back.
    band=np.clip(np.arange(8)[None]+(R.normal(size=N)*.8*mantle)[:,None],0,7); lo=np.minimum(band.astype(int),6); grade=np.take_along_axis(pale,lo[...,None],1) if len(pale)==N else pale[0][lo]; up=np.take_along_axis(pale,lo[...,None]+1,1) if len(pale)==N else pale[0][lo+1]; pale=grade+(up-grade)*(band-lo)[...,None]
    fleck=np.exp(mantle*(R.normal(size=N)*.16+.36*FLECK(q)+.17))[:,None,None]; pale=pale*fleck
    limb=np.maximum(tail_place(p)[1]*1.,step(110-p[:,2],40)); pale=pale*(.31+.24*limb)[:,None,None]
    low=.22*step(262-p[:,2],60)*step(p[:,2]-120,40)*~tail_place(p)[1]; pale=pale*(1+low)[:,None,None]      # his sides are paler than his back, and lie in the shade of the room
    warm=step(p[:,1]-20,70)*step(p[:,2]-150,40); pale=pale*(1+warm[:,None]*np.array((.10,-.01,-.13)))[:,None]      # browner over his shoulders, greyer toward his haunches (photo 8)
    col=(pale*(1-dk)+.5*coat.DARK[None]*np.array((1.1,.98,.85))*dk)*np.exp(R.normal(size=N)*.05)[:,None,None]
    # White fades in along each hair, so no long hair draws a hard spike over the border.
    shank=.75*step(-p[:,2]+150,30)*np.logical_or(*legs(p)); rag=haunch(p)*step(p[:,2]-160,16); arm=step(p[:,1]-96,26); own=np.maximum(.15+.85*(1-np.maximum(haunch(p),shank)),R.random(N)*.6*rag)[:,None,None]; hw=coat.along(lambda q_:white_body(to_cat(q_)),g[:,:1]+(g-g[:,:1])*own);      # in the fold of his flank a hair keeps its root's colour: loafed, it lies the other way; on his legs that lets the dark coat fall softly over his socks
    hw=np.clip(.5+(hw+(lock*(.35-.22*arm)+R.normal(size=N)*(.95+1.7*rag+.5*arm))[:,None])/(4.4+1.6*rag+3.6*arm)[:,None],0,1); hw=(hw*hw*(3-2*hw))[...,None]; wh=hw[:,4,0]>.5
    # Fill light casts no shadow between his hairs, so in shade a white belly turned to a smooth sheet: roots, underfur and locks carry a little of that shadow themselves.
    nape=step(p[:,1]-160,24); deep=(1-(.38+.14*nape[:,None])*np.exp(-np.arange(8)/1.6)[None])[...,None]*(np.where(kind==0,.82,1)*np.exp(lock*(.05+.06*nape)))[:,None,None]
    col=col*(1-hw)*np.exp(lock*np.where(tail_place(p)[1],.10,.05))[:,None,None]+coat.WHITE*np.exp(R.normal(size=N)*.05)[:,None,None]*deep*hw
    col=coat.shade(col,wh,np.interp(length(p,nc),[5,12],[.25,1])*(1+puff*((STYLE['edge'] if STYLE else 1)-1)),rim_a,rim_b,slope,high)
    under=(kind==0)&~wh; col[under]=col[under]*(.75+.17*mantle[under])[:,None,None]+np.array((.045,.035,.028))*.18*(1-.85*dk[under])
    rad=np.array([.0300,.0190,.022])[kind]*1.12*np.sqrt(max(1,1.5e6/390e3))*np.interp(L,[2,5,14],[.75,.9,1.05])*R.uniform(.8,1.2,N)*(1-.20*mantle)*(1+puff*((STYLE['fine'] if STYLE else 1)-1))*more[i]**.7*np.where(wh,1+.35*step(p[:,1]-90,40),1)      # finer than a pixel, the white hairs of his ruff broke into specks where shadow meets light
    return to_cat(g).astype('f'),col.astype('f'),rad.astype('f')


def settled(strands,W,V,F,WV):
    """Hairs that keep their lie while he walks. In deep creases the skin triangle a hair is
    bound to can twist away from its neighbours, which leaves a stiff stick across his coat.
    Also says whether a whole fold twists with it and how much of its length it may keep."""
    M=poses(); tri=V[F]; ok=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-4; F=F[ok]
    unit=coat.unit
    N0=skin.skin_normals(V,F); frame=lambda v,n:skin.hair_frame(v[F],n[F].sum(1))      # as Unreal carries them
    near=cKDTree(strands[:,0]).query(strands[:,0],k=16,workers=-1)[1]; at=cKDTree(V[F].mean(1)).query(strands[:,0],workers=-1)[1]; rest=frame(V,N0)[at]; v=unit((strands[:,-1]-strands[:,0]).astype(float)); same=(np.einsum('nki,ni->nk',rest[near][...,2],rest[...,2])>.4)[...,None]      # the belly may touch his thigh; only the same side of the skin counts
    fan=lambda a:(a*unit((a[near]*same).sum(1)+1e-6*a)).sum(1); lie=np.arccos(np.clip(fan(v),-1,1)); worst=np.zeros(len(v)); turned=worst.copy()
    for k,m in enumerate(M):
        on=1. if k<len(M)-4 else step(strands[:,0,2]-125,30)      # a raised paw turns far in a wash; its short hair must not pay for that
        B=(WV@m.reshape(len(m),16)).reshape(-1,4,4); P=np.einsum('nij,nj->ni',B[:,:3,:3],V)+B[:,:3,3]; now=frame(P,np.einsum('nij,nj->ni',B[:,:3,:3],N0))[at]
        a=np.einsum('nij,nj->ni',now,np.einsum('nji,nj->ni',rest,v)); worst=np.maximum(worst,on*(np.arccos(np.clip(fan(a),-1,1))-lie))
        A=np.einsum('nij,nj->ni',(W@m[:,:3,:3].reshape(len(m),9)).reshape(-1,3,3),v); turned=np.maximum(turned,on*np.arccos(np.clip((a*unit(A)).sum(1),-1,1)))
    bad=(worst>np.radians(24))|(turned>np.radians(38)); fold=bad[near].mean(1)>.45; calm=(~bad|(fold&(worst<np.radians(34))))[near].sum(1); wild=fold&(worst>np.radians(34))&(calm>=5)      # a rod across the lie of his bib, with settled hair enough around it
    return bad,fold&~wild,np.interp(np.degrees(np.maximum(worst,turned-.25)),[24,65],[.78,.30])


def cleared(strands,V,F,WV,most=9.):
    """Lift the hairs that his skin swallows as a fold opens in his stride."""
    M=poses(POSES+PLAY); tri=V[F]; F=F[np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-3]
    def frame(v): a=unit(v[F[:,1]]-v[F[:,0]]); n=unit(np.cross(a,v[F[:,2]]-v[F[:,0]])); return np.stack([a,np.cross(n,a),n],-1)
    k=np.where(strands[:,0,1]<HEAD[1]-30)[0]; c0=V[F].mean(1); at=cKDTree(c0).query(strands[k,0],workers=-1)[1]; N0=skin.skin_normals(V,F); carry=lambda v,n:skin.hair_frame(v[F[at]],n[F[at]].sum(1)); R0=carry(V,N0); J=(2,4,7); own=np.einsum('nji,nkj->nki',R0,strands[k][:,J]-c0[at][:,None]); low=np.zeros((len(k),3))
    for m in M:
        B=(WV@m.reshape(len(m),16)).reshape(-1,4,4); P=np.einsum('nij,nj->ni',B[:,:3,:3],V)+B[:,:3,3]; T=frame(P); c=P[F].mean(1); S=np.einsum('nij,nkj->nki',carry(P,np.einsum('nij,nj->ni',B[:,:3,:3],N0)),own)+c[at][:,None]; t=cKDTree(c)
        for j in range(3):
            i=t.query(S[:,j],workers=-1)[1]; up=((S[:,j]-c[i])*T[i][:,:,2]).sum(1); low[:,j]=np.maximum(low[:,j],np.where((T[i][:,:,2]*T[at][:,:,2]).sum(1)>0,(.8,1.8,2.6)[j]-up,0))
    crease=((strands[k,0,1]<-70)&(strands[k,0,2]>98)&(strands[k,0,2]<158))|((strands[k,0,1]>105)&(abs(strands[k,0,0])<55)&(strands[k,0,2]<250)&(strands[k,0,2]>135)); low=np.minimum(np.clip(np.maximum.accumulate(low,1),0,np.where(crease,16.,most)[:,None]),np.where(crease,.9,.35)[:,None]*np.linalg.norm(strands[k,-1]-strands[k,0],axis=1)[:,None]); low[low[:,2]<1]=0; rise=np.stack([np.interp(np.arange(8),(0,*J),(0,1,0,0)),np.interp(np.arange(8),(0,*J),(0,0,1,0)),np.interp(np.arange(8),(0,*J),(0,0,0,1))])
    out=strands.copy(); out[k]+=((low@rise)[...,None]*R0[:,None,:,2]).astype(out.dtype); print('lifted',(low[:,2]>0).sum(),'hairs out of folds'); return out


def fuller(g,dye):
    """Longer, looser hair on his throat, so it runs into his ruff instead of ending in a smooth grey edge."""
    x,f,z=g[:,0].T; a=step(-z+294,16)*step(-f+274,18)*step(f-190,20)*(dye[:,0].mean(-1)>.45); n=swap(coat.normal(to_head(g[:,0]))); t=np.linspace(0,1,g.shape[1])[None,:,None]; L=np.linalg.norm(g[:,-1]-g[:,0],axis=1); more=np.clip(17-L,0,9)*a*(1-.55*step(f-246,14)); out=a*step(-f+248,14)*step(f-196,16)*1.5
    return (g[:,:1]+(g-g[:,:1])*(1+more/np.maximum(L,3))[:,None,None]+n[:,None]*(more*.32+out)[:,None,None]*np.sin(t*np.pi*.6)).astype(g.dtype)


def quiet(g,dye):
    """White hairs that lie over his dark crown and cheeks read as scratches from a step away: tone them to the fur they cross."""
    tree=cKDTree(g[:,0]); out=dye.copy(); m=dye[:,:2].mean((1,2)); near=tree.query(g[:,0],k=24,workers=-1)[1]; ground=np.median(m[near],1); base=dye[:,2][near].mean(1)
    for i in range(g.shape[1]):
        j=tree.query(g[:,i],workers=-1)[1]; a=.8*step(.30-ground[j],.12)*step(out[:,i].mean(1)-.42,.08)*(1-.35*step(-(g[:,0,2]-HEAD[2])+8,14)*step(g[:,0,1]-HEAD[1]+18,14)); out[:,i]=out[:,i]*(1-a)[:,None]+base[j]*a[:,None]      # but at his cheeks white and dark overlap
    print('quietened',int((abs(out-dye).max((1,2))>.05).sum()),'head hairs'); return out


def beneath(S,D,*skins):
    """Whatever lies under white tips is pale too. Dark hair or skin showing between them cut black slits into his white."""
    tips=cKDTree(S[:,7]); white=step(D[:,5:].mean((1,2))-.36,.16); cover=lambda q,k=14:(white[tips.query(q,k=k,workers=-1)[1]]).mean(1); out=D.copy(); soft=coat.WHITE*np.array((.66,.64,.62)); low=np.where(D[:,2:].mean((1,2))<.40)[0]; low=low[S[low,0,1]<HEAD[1]-20]; near=low[white[tips.query(S[low,4],k=24,workers=-1)[1]].max(1)>.2]
    a=np.stack([cover(S[near,i]) for i in (0,2,4,6,7)],1)@np.array([np.interp(np.arange(8),(0,2,4,6,7),e) for e in np.eye(5)]); a=.95*step(a-.52,.34)[...,None]; out[near]=D[near]*(1-a)+soft*a; print('paled',int((a[:,4]>.5).sum()),'hairs under white tips')
    for q,c in skins: a=.95*step(cover(q,20)-.5,.34)[:,None]; c[:]=np.where(c.mean(1,keepdims=True)<.40,c*(1-a)+soft*a,c)
    return out


def under_throat(P):
    """1 on the underside of his throat, fading out toward the sides of his neck and up to his cheeks."""
    x,f,z=P[...,0],P[...,1],P[...,2]; line=np.interp(f,(186,210,234,258,272),(197,241,250,272,277)); return step(-abs(x)+34,15)*step(line+26-z,18)


def throat_weights(V,W):
    """His throat follows his head little by little. Moving all of it with the head swung it out under his chin as a lump."""
    W=W.astype(float).copy(); i=[rig.NAMES.index(n) for n in ('head','neck2','neck1')]; f=V[:,1]; a=under_throat(V)*step(f-198,14)*step(-f+282,12); share=np.clip((f-206)/68,0,1); share=share*share*(3-2*share)
    extra=np.clip(W[:,i[0]]-share,0,None)*a; W[:,i[0]]-=extra; near=np.clip((f-206)/50,0,1); W[:,i[1]]+=extra*near; W[:,i[2]]+=extra*(1-near); return W


def throat_line(P):
    """One line from his chin down to his chest: the hollow behind the throat is filled, its lowest point drawn in."""
    P=P.copy(); P[...,2]-=np.interp(P[...,1],(186,194,202,210,218,226,234,242,250,258,268),(0,4,9,13,12,9,4,-3,-4,-2,0))*under_throat(P); return P


def rust(S,D,seed=31):
    """A rusty orange patch behind the foot of each ear, from its back down to the white of his neck (owner's photos of 26 December, both sides)."""
    q=to_head(S[:,3].astype(float)); r=np.random.default_rng(seed); x,y,d=abs(q[:,0]),q[:,1],q[:,2]; e=1-np.sqrt(((y-5)/28)**2+((d+35)/20)**2)
    a=np.clip(.5+(e+.16*W3(q*.6)+r.normal(0,.10,len(q)))/.42,0,1)*step(x-27,12)*(1-step(D[:,3:6].mean((1,2))-.30,.12)); a=(a*a*(3-2*a))[:,None,None]
    c=np.array((.150,.054,.017))*np.interp(np.linspace(0,1,D.shape[1]),[0,.3,.7,1],[.32,.65,1,.92])[None,:,None]*np.exp(r.normal(0,.16,len(q))+.16*W3(q*[1.6,.6,.6]+5))[:,None,None]
    print('rusty',int((a>.5).sum()),'hairs'); return (D*(1-.92*a)+c*.92*a).astype(D.dtype)


def muzzle(made,out='build/motion/cat.npz'):
    """His muzzle, chin and cheeks are shaped last (form.snout), with all that grows on them. `pelt.py muzzle` redoes only this."""
    made=dict(made)
    for k in ('head','strands','whiskers'): made[k]=to_cat(form.snout(to_head(np.asarray(made[k],float)))).astype('f')
    np.savez(ROOT/out,**made)


def main(h=.8,face=230,trunk=690,out='build/motion/cat.npz'):
    t=time.time(); STYLE or coat.main(h,face,loaf=False,save='build/motion/head.npz'); H=dict(np.load(ROOT/'build/motion/head.npz')); B=dict(np.load(ROOT/'build/motion/body.npz'))
    V=B['points'].astype(float); B['weights']=throat_weights(V,B['weights']); g,c,r=body_coat(V,B['faces'],B['weights'],trunk); print('body hair',len(g),round(time.time()-t,1))
    # The body mesh runs a little way under the finer head mesh.
    Q=B['quads']; Q=Q[V[Q][:,:,1].max(1)<HEAD[1]-12]; used=np.unique(Q); re=np.full(len(V),-1); re[used]=np.arange(len(used)); U=V[used]
    tree=cKDTree(V); W=B['weights']; n=swap(coat.normal(to_head(U)))
    def wt(p): d,j=tree.query(p,k=6,workers=-1); a=1/(d+.3)**2; return ((a/a.sum(1,keepdims=True))[...,None]*W[j]).sum(1).astype('f')
    # His skin shows between the hairs along his back, so it carries the same dark pattern as the coat above it.
    U=U-n*(3.5*step(U[:,1]-HEAD[1]+52,14))[:,None]; s=np.clip((white_body(U)-7)/5,0,1)[:,None]; dk=np.clip(dark_body(U,n),0,1)[:,None]; tone=(np.array((.046,.038,.029))*(1-dk)+np.array((.0050,.0040,.0033))*dk)*(1-s)+np.array((.74,.65,.58))*s; rim=(np.exp(-(patch(U[:,1:],LEFT_FLANK)/16)**4)*step(U[:,0]-25,10))[:,None]*s; tone=tone+(np.array((.40,.375,.345))-tone)*rim; at,main_=body.pads(U); tone=tone+(np.where(main_[:,None],(.045,.036,.036),(.50,.24,.22))-tone)*(step(at+.8,1.6)*(U[:,2]<8)*(n[:,2]<-.2))[:,None]      # pink toe pads, a dark main pad
    hs=to_cat(H['strands']); root=hs[:,0,1]; keep=root>HEAD[1]-28-30*R.random(len(root)); hs=fuller(hs[keep],H['dye'][keep]); hp=to_cat(H['points'])
    S=np.concatenate([hs,g]); D=np.concatenate([quiet(hs,H['dye'][keep]),c]); r=np.concatenate([H['radius'][keep]*(1+.35*step(H['dye'][keep][:,2:5].mean((1,2))-.42,.1)*step(-(hs[:,0,2]-HEAD[2])-4,12)*step(-(hs[:,0,1]-HEAD[1])+44,14)),r]); SW=np.concatenate([wt(hs[:,0]),wt(g[:,0])]); q=re[Q]; hw=wt(hp)
    bad,fold,keep_=settled(S,SW,np.concatenate([U,hp]),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]],H['faces']+len(U)]),np.concatenate([B['weights'][used],hw]))
    # Where a whole fold twists, short hairs keep the skin covered; a lone stray goes.
    neck=step(S[:,0,1]-168,24)*step(-S[:,0,1]+246,14)*step(abs(S[:,0,0])-16,14)*step(S[:,0,2]-215,24)*step(-S[:,0,2]+292,16); keep_=np.maximum(keep_,.70*neck)      # the side of his neck lies open when he turns his head: cut short there it looked bare
    lie=~bad|fold; short=bad&fold; S[short]=S[short][:,:1]+(S[short]-S[short][:,:1])*keep_[short,None,None]; print('dropped',(~lie).sum(),'and shortened',short.sum(),'twisted hairs',round(time.time()-t,1))
    S=cleared(S,U,np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]),B['weights'][used])
    for q_,c_ in ((U,tone),(hp,H['skin'])): c_[:]=np.clip(c_*(1+.4*under_throat(q_)*step(q_[:,1]-192,12)*step(-q_[:,1]+262,10)*step(c_.mean(1)-.45,.08))[:,None],0,.86)      # skin between white hairs, as light as the hairs
    near_=hp[:,1]<HEAD[1]-22; neck_=H['skin'][near_]; D=beneath(S,D,(U,tone),(hp[near_],neck_)); H['skin'][near_]=neck_; D=rust(S,D); U,hp,S=throat_line(U),throat_line(hp),throat_line(S)
    feel=to_cat(H['whiskers']); made=dict(body=U.astype('f'),body_quads=q,body_normal=n,body_tone=tone,body_weights=B['weights'][used],
        head=hp.astype('f'),head_faces=H['faces'],head_normal=swap(H['normals']),head_tone=H['skin'],head_wet=H['wet'],head_weights=hw,
        ears=np.array([to_cat(e) for e in H['ears']]),ear_faces=H['ear_faces'],ear_tone=H['ear_color'],strands=S[lie].astype('f'),dye=D[lie],
        radius=r[lie],strand_weights=SW[lie],whiskers=feel,whisker_radius=H['whisker_radius'],names=np.array(rig.NAMES))
    np.savez(ROOT/(out.replace('cat','cat0') if STYLE else 'build/motion/cat0.npz'),**made); muzzle(made,out); print('cat',lie.sum(),'strands',round(time.time()-t,1),'s')


if __name__=='__main__': muzzle(np.load(ROOT/'build/motion/cat0.npz')) if sys.argv[1:]==['muzzle'] else main(*[float(a) for a in sys.argv[1:4]],**(dict(out=f"build/motion/cat_{os.environ['COAT']}.npz") if STYLE else {}))
