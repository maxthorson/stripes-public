"""Stripes' skull: the bone his face has to sit on. Same axes as form.py: X viewer's right, Y up, D forward.

    .venv/bin/python art/stripes/skull.py [cell mm]      # -> build/skull/skull.npz

It is modelled here, not scanned. Sizes come from CT studies of ordinary cats, scaled by K to the size his head is modelled at
(his eyeball here is 23.4 mm across, a real one 20). Its place comes from him: the orbits sit round his eyes and its front follows the
midline solved from his photos, less the skin over bone. What no photo can show (the back, the base, the teeth) is a cat's, not his.

    skull length 94.5 (sd 4.5) mm, male shorthairs; cranium 42.8 wide, 33.5 high    Ramos 2021, Requicha 2025
    across the cheekbones 65.5 (4.1), up to 73.6; skin over the brow 1.3, over the cheekbone 2.4, under the jaw 2.6     Lamb 2014
    orbit 26.5 across and 32 deep, eyeball 20                                       Yuwatanakorn 2021
"""
import sys; from pathlib import Path
import numpy as np
from numpy import maximum,minimum
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'art/stripes'))
from form import EYE,union,cut,ellipsoid
K=1.17
SKIN=dict(brow=1.3*K,cheek=2.4*K,jaw=2.6*K)
# Front of the bone on the midline: height, reach. Nasal bones end at -11; below them the nose is gristle.
MID=np.array([[-30,54.0],[-22,55.0],[-14,54.0],[-11,54.0],[-7,50.0],[-3,46.6],[1,44.4],[6,42.6],[11,40.4],[16,37.4],[21,33.2],[26,27.0],[30,19.0],[33,8.0]])


def tube(x,y,d,P,R,flat=1.,axis=0):
    """A bent bar through the points P. R: radius at each. flat: how much thinner it is along `axis`."""
    w=np.ones(3); w[axis]=1/flat; P=np.asarray(P,float)*w; R=np.broadcast_to(np.asarray(R,float),len(P)); q=[x*w[0],y*w[1],d*w[2]]; s=np.full(np.broadcast(x,y,d).shape,1e3)
    for a,b,ra,rb in zip(P[:-1],P[1:],R[:-1],R[1:]):
        u=b-a; t=np.clip(sum((q[i]-a[i])*u[i] for i in range(3))/(u@u),0,1)
        s=minimum(s,np.sqrt(sum((q[i]-a[i]-t*u[i])**2 for i in range(3)))-(ra+(rb-ra)*t))
    return s*flat if flat<1 else s


def curve(P,n=14):
    """Extra points, so that a bar bends smoothly."""
    from scipy.interpolate import PchipInterpolator
    P=np.asarray(P,float); return PchipInterpolator(np.arange(len(P)),P,axis=0)(np.linspace(0,len(P)-1,n))


def upper(x,y,d):
    E=lambda c,r,t=0.: ellipsoid(x,y,d,c,r,t); T=lambda P,R,f=1.,a=0: tube(x,y,d,P,R,f,a)
    s=E((0,10.5,-22),(25,21.5,30))                                       # braincase
    s=union(s,E((0,5,-40),(20,17,14)),8)                                 # back of the head
    s=union(s,E((0,12,8),(16.5,16.5,24),-.2),9)                          # frontal bone, narrow behind the eyes
    s=union(s,E((0,9,24),(17,12,15),-.5),7)                              # and broad between them
    s=union(s,T([(0,4,33),(0,-9,43)],[9.5,7.5]),6)                       # nasal bones
    s=union(s,T([(8.6,-14.6,39),(15.6,-19,23)],[8.4,6.6]),7)                       # upper jaw
    s=union(s,T([(0,-20,46),(4,-21,40),(5,-19,22)],[7.5,8,7]),6)         # palate and the bed of his front teeth
    s=union(s,E((0,-23.5,47),(9.5,4.6,6.5)),4); s=union(s,T([(10,-23,45.5),(11.5,-10,38)],[5.6,4.2]),4); s=union(s,T(curve([(11,-22,43),(16,-21.5,34),(20,-20.5,24),(20,-19.5,17)],8),[4.6]*8,.62,0),4)                   # root of the canine
    s=union(s,T([(0,-11,16),(0,-9,-10),(0,-6,-42)],[8,7,7]),6)           # base
    front=d-np.interp(y,*MID.T)+np.interp(y,[-20,-12],[.018,.038])*x*x; s=cut(s,-front,2.)        # what his photos show: nothing of the bone passes his own midline
    ball=np.sqrt((x-EYE[0])**2+(y-EYE[1])**2+(d-EYE[2])**2)
    s=cut(s,ball-14.8,1.6); s=cut(s,T([EYE,(13,-2,2)],[14.2,6]),2.5)      # orbit, a cone that runs in and back
    s=cut(s,E((0,-19.5,55),(6.2,7.0,12)),1.2)                            # opening of his nose
    s=union(s,T(curve([(17,-14,33),(25,-15.5,28),(33,-14.5,18),(38.3,-11,5),(38.8,-7.5,-7),(34,-5.5,-17),(23,-5,-22)],24),np.interp(np.linspace(0,1,24),[0,.2,.45,.62,.8,1],[6.5,6.6,6.2,5.0,4.2,5.4]),.42,0),4.)   # cheekbone
    s=union(s,T(curve([(35.5,-10,12),(35.8,-3,11.5),(34.2,3.5,11.),(33.0,6.0,11.1)],8),[6.5,5.6,4.6,3.8,3.1,2.5,1.9,1.3],.5,0),4.)        # its horn behind his eye
    s=union(s,T(curve([(12,14.5,20),(21,16.4,16.5),(27.5,14.2,13.2),(29.6,12.2,12.6)],10),[7,6.4,5.6,4.8,4.0,3.3,2.7,2.2,1.7,1.2],.5,1),5.)               # and the one that comes down to it from his brow
    s=union(s,T(curve([(9.5,4,36),(11,11,34),(16,15.2,28),(22,16.2,20)],10),[2.,2.1,2.2,2.3,2.3,2.3,2.2,2.1,2.0,2.0]),5.)    # upper rim of the orbit
    s=cut(s,ball-13.9,1.)
    s=cut(s,E((14.8,-5.5,40),(5.2,6.5,7.5)),2.5)                         # hollow his tears drain through, at the inner corner of the eye
    s=union(s,E((12.5,-13,-26),(7.4,7.6,11.5)),2.)                       # ear drum
    s=cut(s,E((20.5,-6.5,-25),(4,3,3)),1.)                               # ear hole
    s=union(s,T([(0,31.2,-26),(0,27,-42),(0,19,-52)],[1.2,1.7,2.4]),2.5) # crest
    s=union(s,T(curve([(0,19,-52),(12,16,-49.5),(20.5,6,-41),(22,-4,-32)],8),[2.2]*8),3)      # and the ridge his neck pulls on
    s=cut(s,E((0,-1,-55),(7.6,6.2,9)),1.5); s=union(s,E((7.5,-6.5,-50),(4,5,4.5)),1.5)        # where his spine enters
    s=cut(s,E((0,-31,33),(9,7,19)),2.5)                                  # hollow of the palate
    s=cut(s,T([(16.2,-14.5,36),(17.5,-13,26)],[1.9,1.9]),.6)              # hole for the nerve of his whiskers
    return s


def lower(x,y,d):
    E=lambda c,r,t=0.: ellipsoid(x,y,d,c,r,t); T=lambda P,R,f=1.,a=0: tube(x,y,d,P,R,f,a)
    s=T(curve([(4,-40,46),(8.8,-41,40),(14.2,-41,28.5),(21,-39,13),(25.5,-34.5,-2),(27.5,-30,-12)],20),np.interp(np.linspace(0,1,20),[0,.3,.7,1],[5.6,6.4,6.6,4.4]),.55,0)
    s=union(s,E((0,-40.5,45.6),(7.8,6.4,5.8),.35),4)                   # his chin
    s=union(s,T(curve([(26,-34,0),(28,-20,1),(29,-6,-2),(29.3,1.5,-6)],8),[8.5,8.5,8,7.2,6.2,5.2,3.8,2.2],.24,0),2.5)    # the blade the jaw muscle holds
    s=union(s,T([(27,-24,-6),(27.8,-17.5,-14)],[5,3.4],.6),2)
    s=union(s,T([(22,-16.5,-15.5),(33.5,-16.5,-15.5)],[2.9,2.6]),1.5)    # hinge
    return union(s,T([(26.5,-32,-8),(27,-30.5,-17.5)],[3.6,2.2],.7),2)   # heel of the jaw


def teeth(x,y,d):
    T=lambda P,R,f=1.,a=0: tube(x,y,d,P,R,f,a)
    s=T(curve([(10.0,-23,46.8),(10.8,-32,49.2),(10.6,-40,48.0)],6),[3.2,3.1,2.7,2.1,1.4,.35])
    s=minimum(s,T(curve([(7.0,-38,48.0),(7.6,-32,52.4),(7.9,-27.5,53.2)],6),[2.7,2.6,2.2,1.7,1.1,.35]))
    for i,a in enumerate((1.25,3.7,6.2)): s=minimum(s,T([(a,-26,53.6-.09*a*a),(a,-30.4-.4*i,54-.09*a*a)],[1.3,.75])); s=minimum(s,T([(a*.85,-36,51.0-.09*a*a),(a*.85,-31.6,51.5-.09*a*a)],[1.1,.6]))
    for P,r in (([(15.3,-25,38),(15.8,-32.2,38)],(3.4,.5)),([(17.6,-25,32),(18.2,-30.5,33)],(3.2,.6)),([(18.8,-25,27.5),(19.8,-33.6,28)],(3.8,.5)),([(20.2,-25,22.5),(20.8,-31,22)],(3.4,.6))): s=minimum(s,T(P,r,.62))
    for P,r in (([(11.2,-37.5,36.5),(11.8,-30.8,36)],(3.2,.5)),([(13.7,-37,30),(14.6,-29.6,29.5)],(3.5,.5)),([(16.3,-37,23.5),(16.9,-28.8,24.5)],(3.6,.5)),([(18.3,-36.5,18.5),(18.7,-28.8,17.5)],(3.4,.5))): s=minimum(s,T(P,r,.55))
    return s


def mesh(f,h,lo=(0,-50,-60),hi=(48,37,62)):
    import trimesh; from skimage.measure import marching_cubes
    ax=[np.arange(-hi[0] if i==0 else lo[i],hi[i]+h,h).astype('f') for i in range(3)]; g=np.meshgrid(ax[0],ax[1],ax[2],indexing='ij',sparse=True)
    v,q,_,_=marching_cubes(f(np.abs(g[0]),g[1],g[2]).astype('f'),0,spacing=(h,)*3); v+=[a[0] for a in ax]; m=trimesh.Trimesh(v,q,process=False)
    keep=max(m.split(only_watertight=False),key=lambda p:len(p.faces)) if f is not teeth else m; return keep


def main(h=.6):
    P=[];F=[];C=[];part=[];n=0
    for i,f in enumerate((upper,lower,teeth)):
        m=mesh(f,h); 
        if m.volume<0: m.invert()
        v=np.asarray(m.vertices); P.append(v); F.append(m.faces+n); n+=len(v); part.append(np.full(len(v),i)); C.append(np.tile([(.86,.79,.66),(.84,.77,.64),(.95,.92,.84)][i],(len(v),1)))
    (ROOT/'build/skull').mkdir(exist_ok=True,parents=True); P,F,C,part=map(np.concatenate,(P,F,C,part)); np.savez(ROOT/'build/skull/skull.npz',points=P,faces=F,color=C,part=part)
    u=P[part==0]; print('skull length %.1f, across the cheekbones %.1f, braincase %.1f, jaw %.1f (life size mm)'%tuple(t/K for t in (np.ptp(P[:,2]),np.ptp(u[:,0]),np.ptp(u[(u[:,1]>6)&(u[:,2]<-10)][:,0]),np.ptp(P[part==1][:,2]))))


if __name__=='__main__': main(*[float(a) for a in sys.argv[1:]])
