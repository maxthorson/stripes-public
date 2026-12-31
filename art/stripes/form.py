"""Stripes' head as a measured solid. Millimetres: X viewer's right, Y up, D forward.

Every size below comes from cameras solved over thirteen photos
(art/likeness). The midline agrees between two opposite profiles, the lid
arcs between seven front views. No photo pixels enter the model.
"""
import numpy as np
from numpy import exp,sqrt,maximum,minimum

# Globe centre and radius. The cornea stands at d=37 in both profiles.
EYE=np.array([21.4,1.0,25.6]); GLOBE=11.7
# Lid margins in front view. The inner corner hooks down beside the nose.
# The mean outline of both eyes on photos 2, 4, 44, 47 and 48, a little more open: an almond that rises
# toward the outer corner and is highest over its outer half.
UP=np.array([(12.7,-4.6),(13.2,-2.2),(14.0,.2),(15.1,2.1),(16.6,3.6),(18.4,4.8),(20.4,5.7),(22.4,6.3),(24.2,6.5),(25.8,6.3),(27.2,5.6),(28.2,4.6),(28.9,3.4)])
LO=np.array([(12.7,-4.6),(13.6,-5.1),(15,-5.35),(16.8,-5.4),(18.8,-5.2),(20.8,-4.75),(22.8,-4.0),(24.6,-3.0),(26.4,-1.6),(27.8,.5),(28.9,3.4)])
SEAM=np.array([(12.7,-4.6),(15.2,-4.5),(18,-3.9),(21,-2.8),(24,-1.1),(26.8,1.2),(28.9,3.4)])
# Beside photo 48 at equal eye spacing his eyes are about a fifth taller and a little wider than that mean, and rounder.
def wider(c): x,y=np.asarray(c,float).T; return np.c_[20.8+(x-20.8)*np.where(x>20.8,1.09,1.02),y*np.where(y>0,1.30,1.13)]
UP,LO,SEAM=wider(UP),wider(LO),wider(SEAM)
IN,OUT=UP[0,0],UP[-1,0]


def step(v,w=1.):
    t=np.clip(.5+v/w,0,1); return t*t*(3-2*t)


def bell(v,w): return exp(-(v/w)**2)


def union(a,b,k): return minimum(a,b)-maximum(k-abs(a-b),0)**2/(4*k)


def cut(a,b,k): return -union(-a,b,k)


def lid(curve,x): return np.interp(x,curve[:,0],curve[:,1])


def leather(x,y):
    """The bare near-black skin round his eye, as a distance in mm in front view: negative on it. A millimetre at the lids, drawn
    out to a point that hooks down beside his nose and to a shorter one behind the outer corner (rims traced on photos 2, 4, 34, 38, 44 and 48)."""
    x=np.abs(np.asarray(x,float)); y=np.asarray(y,float); out=np.full(x.shape,50.); near=(x>4)&(x<40)&(abs(y)<20); a,b=x[near],y[near]; d=np.full(a.shape,50.)
    loop=np.concatenate([UP,LO[::-1]]); t=np.linspace(0,1,6)[:-1]; line=np.concatenate([p+(q-p)*t[:,None] for p,q in zip(loop[:-1],loop[1:])])
    for p in line: d=np.minimum(d,np.hypot(a-p[0],b-p[1]))
    d=np.where((a>IN)&(a<OUT)&(b<lid(UP,a))&(b>lid(LO,a)),-d,d)-1.-.6*step(a-22,8)*step(-b+2.6,2)      # broadest under the outer half of the eye (photos 7 and 16)
    for (x0,y0,r0),(x1,y1,r1) in (((13.4,-5.2,1.2),(12.4,-7.2,.3)),((28.5,4.1,1.4),(32.5,6.8,.3))):
        k=np.clip(((a-x0)*(x1-x0)+(b-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2),0,1); d=np.minimum(d,np.hypot(a-x0-k*(x1-x0),b-y0-k*(y1-y0))-r0-k*(r1-r0))
    out[near]=d; return out


def tear(x,y):
    """1 in the inner corner of his eye, where the bare skin turns from black to pink (owner's photos of 26 December, from above and from the front)."""
    return step(14.6-abs(np.asarray(x,float)),1.6)*step(-3.4-np.asarray(y,float),1.8)


TEAR=lambda y:np.array((.12,.066,.060))+np.array((.30,.20,.18))*step(-6.3-np.asarray(y,float),2.2)[:,None]      # dusky by the eye, paler where it runs out into his white


def on_globe(x,y,lift=0.):
    r=GLOBE+lift; return EYE[2]+sqrt(maximum(r*r-(x-EYE[0])**2-(y-EYE[1])**2,.5))


def basin(x,y):
    """How far a point of the lids lies outside the eye's own oval, in front view."""
    a=(x-20.9)*.93+(y-.6)*.367; b=(y-.6)*.93-(x-20.9)*.367
    return maximum(sqrt((a/9.7)**2+(b/7.4)**2)-1,0)*sqrt(a*a+b*b+1)/sqrt((a/9.7)**2+(b/7.4)**2+.02)


def eye_front(x,y):
    """Front of the finished eyeball: head.py's white and the clear dome that breaks out of it."""
    q=(x-EYE[0])**2+(y-EYE[1])**2; white=sqrt(maximum(11.3**2-q,0)); clear=sqrt(maximum(10.85**2-q,0))-sqrt(10.85**2-9.2**2)+sqrt(11.3**2-9.2**2)
    return EYE[2]+np.where(q<9.2**2,clear,white)


RECESS=True      # off while a mesh is laid out, so that receding never changes its points
def recess(x,y):
    """Outer corner and temple set back, in depth only: from the side a cat's lid corner lies behind his
    cornea (photo 36). The eyeball limits it: the lid keeps about half a mm in front of it, the temple beside it goes on."""
    want=3.*step(x-27,8)*step(18-abs(y-1.5),18)*step(47-x,20)
    q=sqrt((x-EYE[0])**2+(y-EYE[1])**2); r=GLOBE+1.15+.085*basin(x,y)**1.7; room=EYE[2]+sqrt(maximum(r*r-q*q,0))-eye_front(x,y)-.55
    room=np.where(q<11.3,room,9.); return maximum(union(want,union(room,1.65+.40*(q-9),.4),.8),0)      # and it slopes away, without a step where the ball falls off


def recede(p):
    """Move skin points laid out without the recess to where it puts them."""
    s=recess(abs(p[:,0]),p[:,1]); d=p[:,2].copy()
    for _ in range(40): d=p[:,2]-s*step(d-21,12)
    return np.c_[p[:,:2],d]


def mouth_line(X):
    """Front view: a wide shallow peak that keeps falling to both corners."""
    x=abs(X); return -32.5-5.2*(1-exp(-(x/7.3)**1.25))-.09*x      # five mm under his nose and 0.6 of his eye spacing wide (photos 44, 48, 38 and 4)


LIPS=([0.0, 1.0, 2.0, 3.0, 4.01, 5.02, 6.03, 7.04, 8.05, 9.06, 10.07, 11.08, 12.08, 13.09, 14.09, 15.09, 16.09, 17.09, 18.08, 19.07, 20.06, 21.05, 22.04],
      [-32.52, -33.06, -33.72, -34.39, -35.03, -35.63, -36.19, -36.72, -37.27, -37.82, -38.35, -38.86, -39.36, -39.83, -40.3, -40.75, -41.19, -41.59, -41.96, -42.27, -42.51, -42.67, -42.67])
def lip_line(X):
    """mouth_line where snout() leaves it on the finished head. His lips are cut along this one."""
    return np.interp(abs(np.asarray(X,float)),*LIPS)


def ellipsoid(x,y,d,c,r,tilt=0.):
    q=d-c[2]-tilt*(y-c[1])
    k=sqrt(((x-c[0])/r[0])**2+((y-c[1])/r[1])**2+(q/r[2])**2)
    g=sqrt(((x-c[0])/r[0]**2)**2+((y-c[1])/r[1]**2)**2+(q/r[2]**2)**2)
    return k*(k-1)/maximum(g,1e-4)


def capsule(x,y,d,a,b,ra,rb,flat=1.):
    a,b=np.array(a,float),np.array(b,float); u=b-a
    t=np.clip(((x-a[0])*u[0]+(y-a[1])*u[1]+(d-a[2])*u[2])/(u@u),0,1)
    return sqrt(((x-a[0]-t*u[0])/flat)**2+(y-a[1]-t*u[1])**2+(d-a[2]-t*u[2])**2)-(ra+(rb-ra)*t)


# Visible pinna, inner then outer margin, root to tip. Photo 54 puts the outer
# root 25 mm above eye level: below that the ear is buried in fur.
EAR_IN=np.array([(17.5,34.5,10),(20.5,42.5,9.5),(28.2,51,8),(36.4,59.6,6),(41.6,65.4,3),(44.6,68.9,1),(48.2,71.0,-1.2),(51.9,71.8,-3.0)],float)
EAR_OUT=np.array([(52.5,18,2),(56,27,0),(58,37.5,-3),(60,48.5,-6),(61.5,60.0,-5.4),(60.3,66.0,-4.6),(57.2,70.2,-4.0),(53.1,71.8,-3.3)],float)
EAR_DEPTH=np.array([17,16,13,10,6.5,3.6,1.5,.3])


def spline(k,t):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(np.linspace(0,1,len(k)),k,axis=0)(t)


def ear_sheet(n=150,m=90):
    """One ear on +X: inner face, outer face, stitched at the margin."""
    t=np.linspace(0,1,n)**.8; s=np.linspace(-1,1,m)
    I,O=spline(EAR_IN,t),spline(EAR_OUT,t); D=spline(EAR_DEPTH,t)
    along=np.gradient(I+O,axis=0); across=O-I; face=np.cross(across,along); face*=np.sign(face[:,2:3]); face/=np.linalg.norm(face,axis=1,keepdims=True)
    # A deep funnel near the front edge, flatter toward the temple.
    bowl=(1-s*s)**.62*(1+.22*s)
    P=I[:,None]+across[:,None]*(.5+.5*s)[None,:,None]-face[:,None]*(D[:,None]*bowl)[...,None]
    # The skin pocket low on the outer margin: a rounded lobe with a dark notch over it (photos 44, 48 and 49).
    P=P+face[:,None]*((4.2*bell(t-.13,.075)-1.3*bell(t-.255,.031))[:,None]*bell(s-.80,.17))[...,None]
    N=np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0)); N/=maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-6); N*=np.sign((N*face[:,None]).sum(2,keepdims=True)+1e-9)
    th=(1.7-1.0*t)[:,None]*np.clip((1-s*s)*7,0,1)**.5*np.clip((1-t)*14,0,1)[:,None]**.5
    B=P-N*(th+.25)[...,None]
    # Its root goes on down into the head, closing a little, so that no edge of it ever stands free of his fur.
    r=np.linspace(1,0,13)[:-1,None,None]; run=P[0]-P[8]; run=run/np.linalg.norm(run,axis=1,keepdims=True); mid=P[0].mean(0)
    root=lambda E: E[0]+(run*11+(mid-P[0])*.22)*r; P,B=np.concatenate([root(P),P]),np.concatenate([root(B),B]); t=np.r_[np.zeros(12),t]; n+=12
    pts=np.concatenate([P.reshape(-1,3),B.reshape(-1,3)]); g=np.arange(n*m).reshape(n,m); f=[]
    q=np.stack([g[:-1,:-1],g[1:,:-1],g[1:,1:],g[:-1,1:]],-1).reshape(-1,4); f.append(q); f.append(q[:,::-1]+n*m)
    e=n*m
    for c,rev in ((g[:,0],1),(g[:,-1],0),(g[-1],1)):
        w=np.stack([c[:-1],c[1:],c[1:]+e,c[:-1]+e],1); f.append(w[:,::-1] if rev else w)
    T,S=np.meshgrid(t,s,indexing='ij')
    return pts,np.concatenate(f),np.concatenate([S.ravel()]*2),np.concatenate([T.ravel()]*2),np.r_[np.ones(e),np.zeros(e)]


def ear_mouth(x,y,d):
    """Where his ear opens. -> (how far a point lies over the lower edge of the opening, how far in front of the ear's rim), in mm.
    Seen from the front that edge falls from 34 mm above his eyes at the inner foot to 16 mm at the outer one (photos 38, 44, 47 and 48)."""
    x=np.abs(x); return y-np.interp(x,[10,15,18,25,32,39,46,53,60],[60,42,34,28.5,23,17.5,13,9.5,6]),d-np.interp(x,[17.5,52.5],[10,2])


SNOUT=1.2; STOP=1.1      # mm his nose, whisker pads and chin stand forward, and mm the bridge dips in below his eyes
# Both of his true profiles (photos 36 and 53) laid over the game on eye and nose tip: from brow to nose tip his front is one line that
# leans steadily forward. A brow that swelled out over a notch, as here before, read as a bump from the side. Up, and mm added to the sculpted head.
BRIDGE=np.array([[-24,0],[-20,-.5],[-16,-2.0],[-12,-4.2],[-9,-4.8],[-6,-3.4],[-3,-1.7],[0,-.6],[3,.6],[6,1.6],[9,2.1],[12,1.6],[15,.9],[18,.5],[21,.2],[26,0]],float)
ROUND=np.array([[0,2.5,5,7,9,11,13,15,18,24,32,60],[0,.4,1.4,2.7,4.1,5.4,6.8,8.0,9.2,9.6,9.4,9.4]],float)      # mm from the middle, mm back
RIDGE=np.array([[-16,0],[-10,2.2],[-5,3.0],[0,3.2],[6,2.8],[12,2.4],[20,2.6],[28,2.6],[36,1.5],[44,0]],float)      # height, mm further back 8 mm to each side
BROW=np.array([[-16,0],[-12,.2],[-8,1.4],[-4,4.0],[0,5.9],[4,6.9],[8,7.4],[12,7.2],[16,6.5],[20,5.9],[24,5.4],[29,4.2],[35,2.3],[43,0]],float)      # height, mm back
KNOB=4.6      # mm
FLAT=.10      # share of its reach in front of his eyes that his muzzle gives up
CHIN=3.6      # mm his lower lip and chin draw back under the nose, as in both profiles
# mm his skin comes forward to lie over the bone (art/stripes/skull.py), by height and distance from the middle: the flanks of his nose bridge and the corners of his lower lip had sunk into it.
OVER=(np.array([16, 12, 8, 4, 0, -4, -8, -12, -16, -20, -24, -36, -40, -44, -48, -52, -56],float),np.array([0, 4, 8, 12, 16, 20, 24],float),np.array([[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.1, 0.4, 1.0, 0.3, 0.0, 0.0], [0.0, 0.3, 0.8, 1.8, 0.5, 0.0, 0.0], [0.0, 0.6, 1.0, 2.4, 0.4, 0.0, 0.0], [0.0, 0.6, 1.0, 1.8, 0.1, 0.0, 0.0], [0.0, 0.5, 0.8, 1.9, 0.6, 0.2, 0.0], [0.0, 0.2, 0.3, 1.8, 2.6, 1.5, 0.0], [0.0, 0.0, 0.0, 0.4, 1.9, 1.3, 0.0], [0.0, 0.0, 0.0, 0.3, 0.7, 0.2, 0.0], [0.0, 0.0, 0.0, 0.3, 0.4, 0.1, 0.0], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.5, 0.7, 0.2, 0.0, 0.0], [0.0, 0.1, 1.1, 2.1, 1.1, 0.1, 0.0], [0.0, 0.1, 0.7, 1.6, 0.9, 0.1, 0.0], [0.0, 0.0, 0.1, 0.2, 0.1, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]],float))
def over(x,y):
    from scipy.interpolate import RegularGridInterpolator as G
    ys,xs,t=OVER; return np.maximum(G((ys[::-1],xs),t[::-1],bounds_error=False,fill_value=0,method='pchip')(np.stack([np.clip(y,ys[-1],ys[0]),np.clip(x,xs[0],xs[-1])],-1)),0)
def snout(q):
    """Bring his muzzle forward of the finished head (head axes: x, up, forward). It blends out before his eyes and
    cheeks, so neither moves and no jawline appears. Paint, hair and whiskers go with the skin they sit on."""
    q=np.array(q,float); x,y,d=abs(q[...,0]),q[...,1],q[...,2]; s=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1))
    deep=s((d-22)/26); out=s((-1-y)/20)*s((64+y)/24)*s((40-x)/30)
    dip=np.exp(-((y+4.5)/6.5)**2-(x/9)**2)
    # From the side (photos 36, 53 and 6) his whisker pads are full and round, his chin is a small block under them, and the
    # line of his mouth is pressed in between the two all the way back to its corner.
    # The line shows for 12 mm to each side, as in photo 48; his lips part 14.6 mm (CORNER in face.py), and fur covers the rest while he keeps them shut.
    line=y-mouth_line(q[...,0]); front=s((d-30)/14)
    pad=np.exp(-((x-12)/8.5)**2-((y+27.5)/5.5)**2); chin=np.exp(-(x/12)**4-((y+42)/5.5)**2); press=np.exp(-(line/2.2)**2)*(.25*s((25-x)/8)+.75*s((14-x)/5))
    side=np.exp(-((x-17)/7)**2-((y+26)/7)**2)*front; q[...,0]*=1+2.6*side/maximum(x,6)
    # Beside photos 44 and 48 at equal eye spacing his nose was a fifth too wide: it draws in about its own middle, all paint with it.
    w=np.exp(-(x/13)**4-((y+22)/8)**4)*deep; q[...,0]*=1-.16*w; q[...,1]=y-.08*w*(y+22)-1.2*chin*front
    q[...,2]=d+deep*(SNOUT*out-STOP*dip)+front*(3.6*pad+4.6*chin-2.0*press)
    # Laid over photo 36 his nose sat right but his jaw was too shallow, which made him pointed: chin and under-jaw hang 6 mm deeper,
    # the lip line keeps falling as it runs back under full pads, and his cheeks come out and forward to meet them (photos 38, 54 and 60).
    low=s((d+30)/32); hang=s((-3-line)/12)*s((95+y)/35); lip=s((x-6)/15)*s((-23-y)/9)*s((-58-y)/-14)*front; q[...,1]-=(6.0*hang+3.2*lip*(1-hang))*low
    full=np.exp(-((y+27)/17)**2)*s((x-13)/14)*s((d+22)/22)*s((44-d)/16); q[...,0]*=1+.12*full; q[...,2]+=5*full
    wide=np.interp(y,[-18,-8,-1,7,12,20],[17,14,11.5,11.5,16,21]); q[...,2]+=s((d-8)/14)*.85*np.interp(y,*BRIDGE.T)*s((wide-x)/(wide-2))      # it ends short of his eyes
    q[...,2]-=CHIN*s((-34-y)/11)*s((d-18)/26)*s((34-x)/20)*s((78+y)/18)
    # In front view his face is an oval (photo 48): the cheeks stay wide right down to the chin, no wider in the middle, under a round crown.
    # Before this it ran from a wide middle straight to a narrow chin and a flat crown, like a diamond.
    x,y,d=abs(q[...,0]),q[...,1].copy(),q[...,2]
    jowl=np.exp(-((y+50)/14)**2)*s((x-10)/16)*s((d+32)/26)*s((54-d)/20); mid=np.exp(-((y+12)/13)**2)*s((x-36)/16)*s((d+36)/22)
    q[...,0]*=1+.28*jowl-.10*mid; q[...,1]+=7.6*np.exp(-(x/21)**2)*s((y-20)/30)*s((d+50)/22)*s((24-d)/26)-4.5*jowl
    # Laid over photo 6, half from the side, his muzzle is round, not a flat plate. In depth only: the owner approved the front view's shape. Its sides fall back
    # from the nose, the wings 3 mm and the corners of his mouth about 9, so the line of his mouth runs along his cheek. The midline stays.
    x,y,d=abs(q[...,0]),q[...,1],q[...,2]; q[...,2]=d-np.interp(x,*ROUND)*s((-7-y)/14)*s((70+y)/20)*s((d+16)/50)
    # The game's camera put where photo 6 was taken, and the two laid over each other: his white brow stood 4 to 6 mm too far forward and
    # dipped under it, like a beluga's. It goes back into one slope from his forehead to his nose. In depth only, and it ends short of his eyes.
    # The owner then traced his outline there by hand. It fits him seen 63 degrees from the front, where his far eye just shows past the bridge: a gently round forehead, a
    # shallow dip between the eyes, then the nose. RIDGE rounds the bridge and brow across, which were flat and hid the dip from that side.
    y,d=q[...,1],q[...,2]; reach=np.interp(y,[-18,-8,0,5,9,13,18,24,32],[13,11.6,11.4,12.2,16,22,27,31,34]); near=np.interp(y,[-8,0,5,9,13,18],[5,4.5,4.5,5.5,8,9])
    push=(np.interp(y,*BROW.T)*s((reach-x)/(reach-near))+np.interp(y,*RIDGE.T)*s(x/8)*s((reach-x)/(reach-8)))*s((d-12)/18)
    q[...,2]=d-push
    # Over the inner corner of each eye a ridge of brow stood 1 to 4 mm farther forward than the middle of his face, and from the exact side it was the bump.
    along,off=(x-11.9)*.707+(y-7.2)*.707,(y-7.2)*.707-(x-11.9)*.707; clear=maximum(maximum(y-lid(UP,x),lid(LO,x)-y),maximum(IN-x,x-OUT))
    q[...,2]=q[...,2]-KNOB*np.exp(-(off/3.3)**2-(np.abs(along)/7.6)**4)*s((clear-.6)/2.6)*s((q[...,2]-20)/14)
    # The owner's photos of 26 December, from above and the side, show a blunter, shorter muzzle: all of it draws back by one share of its depth, in depth only, short of his eyes.
    x,y,d=abs(q[...,0]),q[...,1],q[...,2]; q[...,2]=d-FLAT*np.maximum(d-30,0)*np.maximum(s((-5-y)/10),s((reach-x)/(reach-near)))
    # His skin lies on his skull: 1.5 mm over the sides of the nose bridge and 2 mm over the jaw. In depth only, and his lids stay where they are.
    x,y,d=abs(q[...,0]),q[...,1],q[...,2]; clear=maximum(maximum(y-lid(UP,x),lid(LO,x)-y),maximum(IN-x,x-OUT)); q[...,2]=d+over(x,y)*s((clear-.4)/2.8)*s((d-14)/14)
    # The hair over his forehead stood 2 to 3 mm above his outline in photo 36.
    q[...,1]-=2.4*s((y-19)/13)*s((d-4)/18)*s((46-x)/22); return q


def nostril(x,y,d,side):
    """A round inner opening that sweeps out and up beneath the nasal wing."""
    pts=np.array([(2.55,-26.2,62.6),(3.5,-24.9,63.8),(5.1,-23.9,64.0),(6.8,-23.3,62.7),(8.2,-22.1,60.8)]); rad=[.9,1.25,.88,.52,.3]
    s=1e9
    for i in range(4): s=minimum(s,capsule(x,y,d,pts[i],pts[i+1],rad[i],rad[i+1]))
    return s


def skin(X,y,d,fine=False):
    x=abs(X); E=lambda c,r,t=0.: ellipsoid(x,y,d,c,r,t)
    if RECESS: d=d+recess(x,y)*step(d-21,12)
    s=E((0,-2,-8),(44,40.5,50))
    s=union(s,E((0,8.5,22),(30,21.5,25.5),-.15),12)                       # forehead
    s=union(s,E((20.5,-9,2),(26,25,30)),15)                              # cheeks
    s=union(s,E((18.5,-23,-9),(24,20,30)),18)                               # jowls
    s=union(s,E((0,-48,-24),(42,30,38)),15)                               # throat into the bib
    s=union(s,E((21,12.6,23.4),(14.5,8.4,11.2)),8)                      # brow
    s=union(s,E((32,13,-10),(20,21,22)),22)                                 # ear root
    # The skull steps back in front of each ear, so that the ear stands open down to its foot instead of behind a wall of brow.
    over,fore=ear_mouth(x,y,d); hollow=12.5*np.clip(1-((x-35)/17.5)**2,0,1)**.62+.5
    s=cut(s,maximum(-(over+.62*maximum(fore-1,0)-1.5)*.74,-fore-hollow),13)      # one soft slope from his brow up into the ear, no ledge
    s=union(s,capsule(x,y,d,(0,5,38.6),(0,-15,55.4),9.6,8.8,1.05),11)      # nose bridge
    s=union(s,E((17,-18,29),(17.5,15,19.5)),16)                               # cheek beside the nose
    s=union(s,E((0,-30.5,31.5),(27,15.8,23)),18)                              # muzzle mass under the pads
    s=union(s,E((0,-39.4,40),(12.0,7.6,14.4),.1),12)                     # chin
    s=union(s,E((8.4,-29.4,49.8),(12.0,8.0,11.6),-.06),10)                 # whisker pads
    nose=E((0,-21.3,58.8),(7.2,6.6,8.0),-.12)
    nose=union(nose,E((5.9,-21.2,58.9),(4.0,3.7,5.0),-.1),2.2)            # wings
    nose=union(nose,E((0,-26.6,60.3),(3.0,3.6,4.5)),1.8)                  # columella
    s=union(s,nose,2.2)
    # Lids drawn tight over the globe.
    ball=sqrt((x-EYE[0])**2+(y-EYE[1])**2+(d-EYE[2])**2)-GLOBE
    # Tear trough between the inner corner and the bridge.
    s=s+.5*exp(-((x-12.0)/3.0)**2-((y+7.)/5.2)**2)*step(d-32,8)
    gap=maximum(maximum(y-lid(UP,x),lid(LO,x)-y),maximum(IN-x,x-OUT))
    # The brow, cheek and bridge settle down to the lids, so the eye reads as
    # a dome in a basin from the side.
    out=basin(x,y)
    width=4.1-1.9*step(14.5-x,7)+.6*step(-y-4,6)
    near=exp(-(out/width)**2)*step(d-26,9)
    shell=ball-1.15-.085*out**1.7
    s=s+(shell-s)*near
    s=cut(s,maximum(gap,EYE[2]+2-d),.5)
    s=cut(s,ball-.06,.12)
    # Cleft under the nose and the closed line of the mouth.
    s=s+1.3*bell(x,1.05)*step(-y-28,3)*step(y+36,3)*step(d-50,8)
    line=y-mouth_line(X)
    # The lips part 1 mm deep; the line fades to a crease at each corner.
    s=s+(1.4*step(10.5-x,4)+.2*step(13-x,4))*bell(line,.62)*step(d-36,8)
    s=s+.7*bell(line+.8,2.4)*step(12.5-x,5)*step(d-40,8)
    s=s+.4*bell(y+21.5-.02*x,2.0)*bell(x-10.7,1.5)*step(d-50,6)           # crease round the wing
    return cut(s,nostril(x,y,d,0),.7)


def whole(X,y,d):
    """Head on a resting body: deep white chest, then a broad loaf."""
    x=abs(X); s=skin(X,y,d); far=(d<-8)|(y<-48)
    b=union(ellipsoid(x,y,d,(0,-84,-42),(60,48,52)),ellipsoid(x,y,d,(0,-56,-78),(56,46,44)),30)
    b=union(b,ellipsoid(x,y,d,(0,-70,-165),(92,76,120)),34); b=union(b,ellipsoid(x,y,d,(46,-96,-215),(56,46,70)),26)
    return np.where(far,union(s,b,26*maximum(step(-d+4,30),step(-y-46,26))+.01),minimum(s,b))
