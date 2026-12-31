"""Stripes portrait sculpt. Millimetres, X to viewer right, Y up, D toward viewer."""
from pathlib import Path
import numpy as np
import eyes
import trimesh
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates

from numpy import exp, sin, cos, sqrt, pi, stack, maximum, minimum

OUT = Path(__file__).resolve().parents[2] / "build/ue"
OUT.mkdir(exist_ok=True, parents=True)
rng = np.random.default_rng(4307)


def fade(d, w=1):
    t = np.clip(.5+d/w, 0, 1)
    return t*t*(3-2*t)


def bell(x, w):
    return exp(-(x/w)**2)


def blend(a, b, t):
    return a+(np.asarray(b)-a)*t[..., None]


def union(a, b, k):
    return minimum(a, b)-maximum(k-abs(a-b), 0)**2/(4*k)


def orbital(x, y):
    # Horizontal eye plane curves away toward the temple.
    u,v = eyes.coordinates(x,y)
    r = sqrt(u*u+(v/np.where(v>0,eyes.upper(u),eyes.lower(u)))**2)
    return u, v, r


def ear_field(x,y,d):
    h = np.clip((y-14)/39,0,1)
    a = (x-30.5-22.2*h)/(21.7-15.3*h+4.85*sin(h*pi))
    b = (d-5+5.25*a+1.5*h)/(11.8-9.4*h)
    return a,b,h


def mouth_line(X):
    # Both corners descend from the philtrum. Keep the outer ends soft.
    x=abs(X)
    return -33.5-5.55*(1-exp(-x/9.6))-.052*x+.19*np.tanh(X/6)


def field(X,y,d):
    x = abs(X)
    def oval(cx,cy,cd,rx,ry,rd,tilt=0):
        return (sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((d-cd-tilt*(y-cy))/rd)**2)-1)*min(rx,ry,rd)
    skull = oval(0,-3.8,0,51.3,38.55,45.2,.03)
    # Cheekbones, fleshy jowls, brow ridges, chin and ruff.
    for shape,k in [
        ((23,-9.5,12,35.4,30.2,33.2,.03),11),
        ((16,-27,18,35.8,26,30.8,.08),12),
        ((eyes.CENTER-1,8,29.5,20.4,10.8,14.1,-.22),8.2), ((0,-33,29,37,23.4,24.5,.18),11),
        # A continuous cushion from the cheek pads into the white chest.
        ((0,-33,-5,48,35,46,.09),12),
        ((0,-55,-8,49,37,46,-.09),12),
        ((0,-45,20,37,25,25,.26),11),
        ((0,-8,38,11.9,25,13.65,-.46),6), ((0,-19,51.5,10.1,12,9.6,-.36),4),
        ((12,-24,40,22,15.7,17.5,.04),7), ((10,-26,49,15.2,11.25,11.7),4.2)]:
        skull = union(skull,oval(*shape),k)
    # A broad shallow fold where the weight of the cheeks rests on the bib.
    fold=y+54-.0068*x*x+.9*sin(.14*X)
    skull+=2.2*bell(fold,8.9)*fade(d-19,26)*fade(46-x,14)
    # Mouth cleft beneath the paired whisker pads.
    seam=y-mouth_line(X)
    skull = maximum(skull,minimum(.54-abs(seam),minimum(d-48+.002*x*x,13.6-x)))
    skull += 1.0*bell(x,1.25)*bell(y+30,6)*fade(d-51,6)
    u,v,r=orbital(x,y)
    sphere=sqrt((x-eyes.CENTER)**2+(y-.3)**2+(d-33)**2)-13.35
    skull=union(skull,sphere,4.2)
    # Intersect two lid arcs for a tapered inner and outer canthus.
    gap=maximum(v-eyes.upper(u)*(1-u*u),eyes.lower(u)*(1-u*u)-v)
    skull=-union(-skull,maximum(gap,32-d),1.2)
    a,b,h=ear_field(x,y,d)
    outer=(sqrt(a*a+b*b+(maximum(y-53,0)/6.0)**2+(minimum(y-14,0)/9)**2)-1)*(11.8-9.4*h)
    bowl=(sqrt(((a+.025)/.858)**2+((b-1)/1.48)**2+((h-.46)/.455)**4)-1)*6
    ear=-union(-outer,bowl,1.4)
    return union(skull,ear,6.3)


def pigments(points, noise):
    X,y,d=points.T
    x=abs(X)
    a,b,h=ear_field(x,y,d)
    u,v,r=orbital(x,y)
    q=noise
    gold=fade(27-y,43)*fade(d+2,38)
    base=blend(np.array([39,34,37]),[100,90,85],gold)
    phase=x*.37+.68*sin(y*.15+X*.08)+.32*sin(x*.61)+.20*q
    stripe=fade(.60-abs(sin(phase)),.26)*fade(y-10+.23*x,9)
    sweep=y+6-.31*(x-34)+.22*(d-25)+q
    stripe=maximum(stripe,(bell(sweep,2.1)+bell(sweep+9,2.8))*fade(x-30,7))
    base=blend(base,[26,22,24],stripe*(.56+.39*fade(y-11,13)))
    base=blend(base,[152,132,116],bell(r-1.39,.50)*fade(d-30,7)*.52)
    # Interrupted white blaze with fingers of dark tabby at the crown.
    # Asymmetric forked blaze and the two different tabby cheek boundaries.
    # Knots are in head space, measured across portraits 38, 44 and 48.
    edge=15.1-.067*y+.65*sin(.34*y+.11*X)+.83*q
    peak=np.interp(X,[-19,-15,-12,-10,-7,-5,-3,-1,2,4,7,9,12,16,19],
                      [2,5,10,14,12,16,15,19,16,19,15,16,12,8,2])
    blaze=fade(edge-x,2.7)*fade(peak-y+.98*q,2.7)*fade(d-29,8)
    cheek_edge=np.interp(X,[-60,-53,-47,-40,-34,-26,-20,-14,0,13,21,29,34,39,46,55,60],
                            [-20,-21,-19,-13,-9,-7,-7,-9,-8,-7,-9,-11,-16,-23,-26,-23,-22])
    cheeks=fade(cheek_edge-y+1.7*q+.86*sin(.32*X),4.9)*fade(d+3,20)
    bib=fade(-y-34+.16*d+1.7*q,11)*fade(d+18,30)
    white=maximum(maximum(blaze,cheeks),bib)
    base=blend(base,[245,239,236],white)
    # Dense dark fur follows the lower rim and breaks at the tear duct.
    base=blend(base,[49,38,38],fade(1.115-r,.29)*fade(d-34,7)*.97)
    points=0.
    for center,end,width in [(-15,6,2.15),(-10.2,12,1.87),(-6.4,13,1.14),(-2.3,16,1.05),(2.5,15,1.24),(5.3,14,1.18),(11.5,9,2.35),(15,7,1.13)]:
        stem=X-center+.082*(y-end)*np.sign(center)+.42*q
        points=maximum(points,bell(stem,width)*fade(y-end+q,3.5))
    points*=fade(d-22,9)*fade(33-y,7)
    base=blend(base,[23,18,23],points*.92)
    base=blend(base,[205,144,163],bell(x,10.5)*bell(y+17,14)*fade(d-44,6))
    def oval(cx,cy,rx,ry,depth):
        return fade(1-((X-cx)/rx)**2-((y-cy)/ry)**2+.23*q,.65)*fade(d-depth,3)
    # His anatomical right is the viewer's left.
    base=blend(base,[152,118,95],oval(-14.9,-28.4,6.65,5.6,51)*np.clip(.75+q*.38,.24,1))
    base=blend(base,[64,43,29],maximum(oval(-15.8,-24.5,1.62,1.28,51),oval(-18,-27.8,1.35,1.07,51)))
    base=blend(base,[106,95,91],bell(X+.74,11.4)*bell(y+39.45,6.1)*fade(d-43,5)*.99)
    base=blend(base,[92,77,68],oval(-.94,-13.9,1.1,1.35,53))
    # Fine follicle rows fan out across each whisker pad.
    for row in range(3):
        line=y+25+2.25*row-.139*(x-12)+.18*q
        pore=bell(line,.42)*fade(cos(2.23*x+.86*row+.28*q)-.26,.8)
        base=blend(base,[108,88,76],pore*fade(d-49,5)*fade(x-9,4)*fade(23-x,5)*.35)
    line=bell(X+2.52+.54*(y+25),.97)*fade(-y-22)*fade(y+31)*fade(d-54)
    base=blend(base,[44,32,28],line)
    base=blend(base,[71,53,58],bell(y-mouth_line(X),1.5)*fade(d-46)*fade(13.2-x,8.8))
    ear=fade(y-23,9)*fade(x-21,7)
    bowl=ear*fade(b+.40, .34)*fade(.85-abs(a),.28)*fade(.91-h,.22)
    base=blend(base,[53,44,38],ear)
    base=blend(base,[144,111,113],bowl*.89)
    base=blend(base,[201,175,173],bowl*fade(abs(a)-.4,.24)*fade(.82-h,.22)*.54)

    return np.clip(base+q[:,None]*6,5,255)/255


def unit(a):
    return a/maximum(1.e-7,np.linalg.norm(a,axis=1,keepdims=True))


def groom(mesh,grid):
    roots,idx=trimesh.sample.sample_surface(mesh,593000,seed=814)
    # Short lid hairs need extra coverage as the skin unfolds in a blink.
    cx,cy,cd=mesh.triangles_center.T
    _,_,radius=orbital(abs(cx),cy)
    band=(cd>35)&(radius<1.8)&(radius>.93)
    extra,indices=trimesh.sample.sample_surface(mesh,36000,face_weight=mesh.area_faces*band,seed=411)
    roots=np.vstack([roots,extra])
    idx=np.concatenate([idx,indices])
    X,y,d=roots.T
    x=abs(X)
    n=mesh.vertex_normals[mesh.faces[idx]]
    bary=trimesh.triangles.points_to_barycentric(mesh.triangles[idx],roots)
    normal=unit((n*bary[:,:,None]).sum(axis=1))
    u,v,r=orbital(x,y)
    a,b,h=ear_field(x,y,d)
    ear=fade(y-25,9)*fade(x-18,6)
    inner=ear*fade(b+.31,.38)*fade(.81-abs(a),.22)*fade(.84-h,.17)
    muzzle=fade(d-40,16)*fade(-y-7,10)
    face=fade(d-12,32)*fade(y+40,25)
    flow=stack([X*.012,-1+0*y,-.3+0*d],1)
    fan=stack([np.tanh(X*.12)*1.13,np.tanh((y+3)*.13)*1.08,-.55+0*d],1)
    flow=blend(flow,fan,face)
    flow=blend(flow,stack([np.sign(X)*.48,1+0*y,.17+0*d],1),ear)
    guide=map_coordinates(grid,(roots/3.2).T,order=1,mode='grid-wrap')
    # Coherent wisps break up the previously parallel ruff.
    down=fade(-y-22,22)*fade(d+12,34)
    flow[:,1]+=.16*guide+.16*np.sin(.33*y+.23*d)*down
    flow[:,0]+=.19*map_coordinates(grid,(roots/6.0).T,order=1,mode='grid-wrap')
    flow[:,2]+=.18*guide*down
    # Allow the cheek hair to fan across the white bib in short waves.
    bib=fade(-y-38,17)*fade(d-5,15)
    flow[:,0]+=(.85*np.tanh(X*.15)+.37*sin(.29*y+.075*X)+.23*guide)*bib
    flow[:,1]+=.24*guide*bib
    flow+=rng.normal(0,.24,flow.shape)
    flow[:,0]+=.85*np.sign(X)*bell(y+18,21)*fade(x-11,21)
    # The guard hairs break outward at temple height, then curl under.
    flow[:,1]+=.84*bell(y+8,10)*fade(x-37,12)
    flow[:,1]-=.52*bell(y+27,11)*fade(x-36,13)
    # Comb hairs out from the lid margin. Avoid a bare patch when closed.
    lids=fade(1.65-r,.65)*fade(d-34,5)
    flow=blend(flow,stack([np.sign(X)*(.54+.82*u),np.tanh(v/2.6),.08+0*d],1),lids*.8)
    tangent=unit(flow-normal*(flow*normal).sum(1,keepdims=True))
    lift=rng.uniform(.48,.84,len(x))
    # Soft double coat. Longer loose guards over an outward-swept ruff.
    sideburn=bell(y+9,11)*fade(x-33,11)*fade(d+7,22)
    ruff=bell(y+52,25)*fade(d+22,40)
    length=(6.85-3.6*face+4.2*sideburn+1.6*ruff)*(1-.68*ear)*(1-.69*muzzle)
    lift+=.39*sideburn+.13*ruff+.09*guide
    length*=1-.47*fade(-y-72,26)
    length*=1-.54*bell(y-23,14)*fade(23-x,15)*fade(d-24,9)
    length*=1-.65*fade(1.58-r,.68)*fade(d-31,7)
    length*=1-.49*bell(y-mouth_line(X),2.35)*fade(18-x,6)*fade(d-48,6)
    length+=.71*lids
    length+=inner*rng.uniform(0,3,len(x))
    guard=rng.random(len(x))<.09
    length*=rng.uniform(.77,1.19,len(x))*(1+.26*guard)
    keep=~((d>34)&(r<1.012))&~((d>54)&(x<7.2)&(y<-18)&(y>-26))
    strand=roots[:,None,:]+np.array([t*(length[:,None]*(tangent+normal*(lift*(1.42-.84*t))[:,None]))-normal*.16 for t in (0,.33,.67,1)]).transpose(1,0,2)
    # Gentle bends at the ends break up comb-like clumps.
    bend=unit(np.cross(normal,tangent))*rng.normal(0,.071,(len(x),1))*length[:,None]
    wave=unit(np.cross(normal,tangent))*length[:,None]*(guide*.045)[:,None]
    strand[:,1,:]+=.65*wave
    strand[:,2,:]+=.18*bend+wave
    strand[:,3,:]+=bend
    tint=pigments(roots,map_coordinates(grid,(roots/1.7).T,order=1,mode='grid-wrap'))
    tint+=rng.normal(0,.037,(len(x),1))*(1-.55*(tint[:,:1]>.8))
    tint+=guard[:,None]*rng.uniform(-.06,.095,(len(x),1))
    return strand[keep],tint[keep].clip(.02,1),rng.uniform(.029,.047,len(x))[keep]


if __name__=='__main__':
    step=.78
    origin=np.array([-67,-95,-76])
    xs,ys,ds=[np.arange(i,j,step,dtype='f') for i,j in zip(origin,[67,72,69])]
    volume=np.empty((len(xs),len(ys),len(ds)),dtype='f')
    for i in range(0,len(ds),16):
        volume[:,:,i:i+16]=field(xs[:,None,None],ys[None,:,None],ds[None,None,i:i+16])
    pts,faces,_,_=marching_cubes(volume,0,spacing=(step,)*3,allow_degenerate=False)
    model=trimesh.Trimesh(pts+origin,faces)
    if model.volume<0:
        model.invert()
    assert model.is_watertight and model.body_count==1
    trimesh.smoothing.filter_taubin(model,iterations=4)
    grid=rng.normal(size=(72,72,72))
    tint=pigments(model.vertices,map_coordinates(grid,(model.vertices/1.7).T,order=1,mode='grid-wrap'))
    strands,colors,radii=groom(model,grid)
    from muzzle import fit
    model.vertices=fit(model.vertices)
    strands=fit(strands)
    print(len(model.vertices),'vertices',len(strands),'strands')
    np.savez(OUT/'study.npz',points=model.vertices,faces=model.faces,tint=tint,strands=strands,colors=colors,radii=radii)
