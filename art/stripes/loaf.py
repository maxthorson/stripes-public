"""Resting body in mm. X crosses the chest, Y is up, L goes toward the rump."""
import numpy as np
from numpy import maximum, minimum, sin, cos, pi, stack, sqrt
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
import trimesh
from skimage.measure import marching_cubes
from sculpt import OUT, fade, bell, blend, union, unit

rng=np.random.default_rng(3560)
noise=rng.normal(size=(96,96,96))
floor=-138
yaw=np.deg2rad(48)
# local -> head space, with nose facing the viewer
basis=np.array([[cos(yaw),0,sin(yaw)],[0,1,0],[sin(yaw),0,-cos(yaw)]])
def mottling(p,size):
    return map_coordinates(noise,(p/size).T,order=1,mode='grid-wrap')


def shape(x,y,l):
    def oval(a,b,c,w,h,z,slant=0):
        return (sqrt(((x-a-slant*(l-c))/w)**2+((y-b)/h)**2+((l-c)/z)**2)-1)*min(w,h,z)
    # The soft flank spreads sideways under load, with a continuous
    # arch from the shoulders to the fullest point behind the ribs.
    body=oval(-1,-60,176,104,95,149)
    for part,k in [
        ((-6,-61,219,99,94,105),28), # rump arch
        ((-2,-85,168,110,68,128),21),
        ((0,-68,75,82,80,91),26),
        ((-5,-77,23,67,66,65),20),
        ((56,-78,226,48,66,81,.08),21),
        ((-59,-76,232,48,66,78),18),
        ((77,-117,202,29,23,52),8),
        ((77,-124,160,23,16,26),5),
        ((54,-86,64,36,49,51),14),
        ((62,-110,39,28,31,43,-.07),11),
        ((63,-117,-7,21,22,65,-.065),8),
        ((66,-122,-65,23,17,27),5),
        ((-47,-85,53,30,52,51),15),
        ((-42,-117,21,28,24,46),8),
        ((-31,-119,-10,24,21,34,-.27),5)]:
        body=union(body,oval(*part),k)
    for j in range(4):
        a=j-1.5
        body=union(body,oval(65+10*a,-125,-85+3*a*a,6.9,12,13),2.0)
        body=union(body,oval(-29+9*a,-125,-36+2*a*a,6.8,11,11),2.2)
    # Smooth compression at the contact plane.
    return -union(-body,y-floor,4)


def torso():
    step=1.8
    start=np.array([-132,-148,-110])
    x,y,l=[np.arange(a,b,step,dtype='f') for a,b in zip(start,[132,56,350])]
    volume=np.empty((len(x),len(y),len(l)),dtype='f')
    for i in range(0,len(l),16):
        volume[:,:,i:i+16]=shape(x[:,None,None],y[None,:,None],l[None,None,i:i+16])
    pts,faces,_,_=marching_cubes(volume,0,spacing=(step,)*3,allow_degenerate=False)
    m=trimesh.Trimesh(pts+start,faces)
    if m.volume<0: m.invert()
    trimesh.smoothing.filter_taubin(m,iterations=5)
    assert m.is_watertight and m.body_count==1
    return m


# The tail leaves the pelvis, rests around the near hock and ends by the white paw.
path=np.array([[-17,-69,292],[5,-87,322],[55,-106,314],[96,-115,285],
               [117,-117,247],[119,-119,205],[114,-117,177],[98,-113,157],[82,-109,150]])
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
curve=CubicSpline(arc,path)
dist=np.linspace(0,arc[-1],200)
centers=curve(dist)
tangents=unit(curve(dist,1))
tail_tree=cKDTree(centers)


def tail():
    side=unit(np.cross(tangents,[0,1,0]))
    up=np.cross(tangents,side)
    theta=np.arange(36)*2*pi/36
    ring=side[:,None,:]*cos(theta)[None,:,None]+up[:,None,:]*sin(theta)[None,:,None]
    radius=(16-4*dist/dist[-1])*sqrt(1-np.clip((dist-dist[-1]+13)/13,0,1)**2)
    vertices=centers[:,None,:]+ring*radius[:,None,None]
    faces=[]
    for j in range(len(dist)-1):
        for i in range(36):
            a,b=36*j+i,36*j+(i+1)%36
            faces.extend([(a,b,a+36),(b,b+36,a+36)])
    m=trimesh.Trimesh(vertices.reshape(-1,3),faces)
    m.update_faces(m.nondegenerate_faces())
    if np.mean((m.triangles_center-centers[tail_tree.query(m.triangles_center)[1]])*m.face_normals)<0:
        m.invert()
    return m


def regions(p):
    x,y,l=p.T
    leg=fade(65-l,30)*fade(-y-88,27)*fade(x-36,25)
    bib=fade(47-l-.17*x+.16*y+6*sin(y*.058)+2*mottling(p,6),13)
    belly=fade(-y-99+.06*l+26*bell(l-235,43)+7*sin(.048*l+.5)+3*mottling(p,9),14)
    belly*=fade(l-63,35)*fade(285-l,50)
    white=maximum(bib,belly)
    white=white*(1-leg)+fade(7-l-.18*(x-60)+2*mottling(p,3),5)*leg
    white=maximum(white,fade(-y-94,18)*fade(40-l,37)*fade(-x,22))
    white=maximum(white,fade(203-l,30)*fade(l-136,36)*fade(-y-106,20))
    return leg,white


def coat(p,is_tail):
    x,y,l=p.T
    q=mottling(p,4)
    if is_tail:
        s=dist[tail_tree.query(p)[1]]
        ink=maximum(fade(s-arc[-1]+39,10),fade(sin(.147*s+.23*q)-.02,.57))
        return blend(np.array([78,70,65]),[13,12,14],ink)/255
    leg,white=regions(p)
    # Vary the sweep of the bands across the two flanks. Interrupt
    # shorter branches towards the belly and soften them at the hip.
    phase=.237*l+1.1*sin(l*.053)+.025*y+.00044*y*y+.7*sin(.076*y+.04*l)
    phase+=.86*sin(.051*l-.065*y+.025*x)+.37*mottling(p,17)
    phase+=.42*sin(x*.103+y*.07)+.27*mottling(p,13)
    phase+=.2*q+.35*np.sign(x)
    phase=phase*(1-leg)+leg*(.35*l+.037*x+.17*q)
    stripe=fade(sin(phase)-.24+.21*mottling(p,9),.74)*(.8+.16*sin(.12*l+.052*x))
    branch=fade(sin(phase*1.9+.47*q)-.51,.9)*fade(mottling(p,23)+.09,.8)
    stripe=maximum(stripe*(.88+.16*mottling(p,22)),branch*.6)
    ink=maximum(stripe,bell(x+5*sin(.023*l),29)*fade(y+45,56))
    base=blend(np.array([79,69,59]),[20,18,18],ink)
    base+=q[:,None]*6
    # A thin white nape patch interrupts the dark saddle behind the head.
    white=maximum(white,fade(48-l-.26*x+4*q,12)*fade(y+9,26))
    col=blend(base,[241,237,228],white)
    shade=1-.22*fade(floor+18-y,32)-.26*bell(l,56)*fade(61-x,28)
    return np.clip(col*shade[:,None]/255,0,1)


def groom(m,n,is_tail):
    p,idx=trimesh.sample.sample_surface(m,n,seed=15 if is_tail else 18)
    bary=trimesh.triangles.points_to_barycentric(m.triangles[idx],p)
    normal=unit((m.vertex_normals[m.faces[idx]]*bary[:,:,None]).sum(axis=1))
    x,y,l=p.T
    if is_tail:
        flow=tangents[tail_tree.query(p)[1]]
        length=9.4
    else:
        leg,white=regions(p)
        flow=stack([.48*np.tanh(.04*x),-.62+0*y,.88+0*y],1)
        flow=blend(flow,stack([.08+0*x,-.44+0*y,-1+0*x],1),leg)
        flow=blend(flow,stack([.54*np.sign(x),-1+0*y,.05+0*l],1),fade(43-l,35)*(1-leg))
        length=(9.1+2*white+1.6*bell(l-71,40))*(1-.52*leg)*(1-.55*fade(-l-48,35))
    flow+=rng.normal(0,.17,p.shape)+.14*stack([mottling(p+i,5) for i in (0,12,25)],1)
    tangent=unit(flow-normal*(flow*normal).sum(1,keepdims=True))
    guard=rng.random(n)<.09
    length=length*rng.uniform(.75,1.19,n)*(1+.26*guard)
    lift=rng.uniform(.47,.81,n)
    bend=unit(np.cross(normal,tangent))*rng.normal(0,.095,(n,1))
    strands=stack([p+t*length[:,None]*(tangent+normal*(lift*(1.46-.78*t))[:,None]+bend*t*t)-normal*.22 for t in (0,.33,.67,1)],1)
    strands[:,:,1]=maximum(strands[:,:,1],floor-.25)
    color=coat(p,is_tail)+rng.normal(0,.032,(n,1))
    keep=y>floor+.6
    return strands[keep],color[keep].clip(.015,1),rng.uniform(.038,.068,n)[keep]


if __name__=='__main__':
    m=torso()
    t=tail()
    a=groom(m,784000,False)
    b=groom(t,64000,True)
    points=np.vstack([m.vertices,t.vertices])
    faces=np.vstack([m.faces,t.faces+len(m.vertices)])
    tint=np.vstack([coat(m.vertices,False),coat(t.vertices,True)])
    strands,colors,radii=[np.concatenate(pair) for pair in zip(a,b)]
    print(len(points),'vertices',len(strands),'strands',points.min(0),points.max(0))
    np.savez(OUT/'loaf.npz',basis=basis,torso=len(m.vertices),coat=len(a[0]),points=points@basis,faces=faces[:,::-1],tint=tint,
             strands=(strands@basis).astype('f'),colors=colors,radii=radii)
