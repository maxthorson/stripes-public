"""blender -b -P art/stripes/toy.py -- [strands] : Stripes' shaggy sage green toy.

Writes build/ue/Toy.fbx (a limp stuffed core with bones all over its surface) and
build/ue/Toy.raw (its shag, for write-groom). Everything here is worked out by rule;
nothing is taken from a picture. In cm, as the game sees it: long axis y, up z, the
middle of its waist at 0. Sizes were measured against his head and the floorboards.
"""
import bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'build/ue'; OUT.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; COUNT=int(args[0]) if args else 15000
ROOT_,TIP_,WIDE=[41,58,51],[107,125,114],.115       # sage below, paler tips (sRGB); a yarn in cm
HALF,CAP,FLOOR=11.2,2.3,-2.55          # half the core, its rounded ends, and the floor it was last lying on
RINGS=[-9.8,-5.,0.,5.,9.8]; ROUND=8     # bones: five rings of eight, each on the surface
G=np.random.default_rng(11)

def radius(y):
    a=np.abs(y); end=np.sqrt(np.clip(1-(np.clip(a-(HALF-CAP),0,None)/CAP)**2,0,1))
    return (2.65-.65*np.exp(-(y/1.8)**2)+.1*np.sin(y*1.1+.6))*end
def surface(y,a): r=radius(y); return np.stack([r*np.cos(a),y,.68*r*np.sin(a)],-1)
def normal(y,a):
    e=1e-3; u=surface(np.clip(y+e,-HALF,HALF),a)-surface(np.clip(y-e,-HALF,HALF),a); v=surface(y,a+e)-surface(y,a-e)
    n=np.cross(v,u); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-12; o=np.stack([np.cos(a),0*y,np.sin(a)],-1); f=np.sign((n*o).sum(-1,keepdims=True)); n=n*np.where(f==0,1,f)
    pole=np.clip((np.abs(y)-(HALF-.05))/.05,0,1)[...,None]; return n*(1-pole)+pole*np.stack([0*y,np.sign(y),0*y],-1)
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)

# The core.
Y=HALF*np.sin(np.linspace(-np.pi/2,np.pi/2,33)); A=np.linspace(0,2*np.pi,25)[:-1]
V=np.concatenate([surface(np.full(24,y),A) for y in Y]); F=[(i*24+j,i*24+(j+1)%24,(i+1)*24+(j+1)%24,(i+1)*24+j) for i in range(32) for j in range(24)]
names=[f'r{i}_{j}' for i in range(5) for j in range(ROUND)]
at=np.array([surface(np.array(y),np.array(2*np.pi*j/ROUND)) for y in RINGS for j in range(ROUND)])
W=np.zeros((len(V),len(names)))
for k,v in enumerate(V):
    a=(np.arctan2(v[2]/.68,v[0])/(2*np.pi)*ROUND)%ROUND; j=int(a)%ROUND; s=a-int(a); y=np.clip(v[1],RINGS[0],RINGS[-1]); i=min(int(np.searchsorted(RINGS,y,'right'))-1,3); t=(y-RINGS[i])/(RINGS[i+1]-RINGS[i]); t=t*t*(3-2*t)
    for ii,wi in ((i,1-t),(i+1,t)):
        for jj,wj in ((j,1-s),((j+1)%ROUND,s)): W[k,ii*ROUND+jj]+=wi*wj

# The shag: soft blunt yarns. Neighbours lie the same way, in swirls that change slowly along it. They rise a little at
# the root, droop over one another down to the floor, and between them one sees the darker sage below.
FIBRE=3.0; K=8; T=np.linspace(0,1,K)
waves=[(G.normal(0,1/w,2),G.integers(1,3),G.uniform(0,2*np.pi),m) for w,m in ((4.5,1.),(4.5,1.),(3.,.8),(2.,.55),(1.3,.35))]
def swirl(y,a):                         # radians by which the yarns there lie off their fall, the same all the way round
    return .62*sum(m*np.sin(k[0]*y*2+n*a+f+k[1]) for k,n,f,m in waves)/1.3
y=G.uniform(-HALF,HALF,COUNT*4); y=y[G.uniform(0,2.8,COUNT*4)<radius(y)+.9][:COUNT]; a=G.uniform(0,2*np.pi,COUNT)
lock=np.round(np.stack([y/.55,a/.24],-1)+G.uniform(-.35,.35,(COUNT,2))).astype(int); lock=(lock[:,0]*131+lock[:,1]*17)%4099     # a few that lie together
own=lambda much:G.normal(0,much,4099)[lock]
turn=swirl(y,a)+own(.20)+G.normal(0,.12,COUNT); long=FIBRE*(1+own(.10)+G.normal(0,.07,COUNT)); lift=np.clip(.95+own(.22)+G.normal(0,.16,COUNT),.3,1.6); curl=own(.55)+G.normal(0,.35,COUNT)
over=np.sign(np.cos(a)+.42+.34*np.sin(y*.55+1)+own(.30)+G.normal(0,.22,COUNT))      # combed mostly to one side, the parting wanders
p=surface(y,a)-.12*normal(y,a); P=[p]; step=(long/(K-1))[:,None]
for i in range(1,K):
    t=i/(K-1); q=P[-1]; b=np.arctan2(q[:,2]/.68,q[:,0]); n=normal(np.clip(q[:,1],-HALF+.05,HALF-.05),b)
    fall=np.stack([over*np.maximum(np.abs(np.sin(b)),.35),0*y,-np.clip(np.abs(np.cos(b)),.1,1)*1.],-1)
    ends=np.clip((np.abs(q[:,1])-(HALF-3.2))/3.2,0,1); fall=fall+np.stack([0*y,np.sign(q[:,1])*1.5*ends,0*y],-1)
    fall=unit(fall-n*(fall*n).sum(-1,keepdims=True)); side=np.cross(n,fall); w=turn+curl*(t-.35)
    d=fall*np.cos(w)[:,None]+side*np.sin(w)[:,None]
    d=unit(d+n*(lift*(1-1.05*t))[:,None]+np.array([0,0,-.16*t])+np.stack([np.sign(q[:,0])*np.clip(np.abs(q[:,0])/2.2,0,1)**2*.85,0*y,0*y],-1)); q=q+d*step
    low=np.clip(FLOOR+.10+.10*t-q[:,2],0,None); out=unit(q*[1,.25,0]); q[:,2]+=low; q=q+out*(low*.9)[:,None]; P.append(q)
P=np.stack(P,1)
lin=lambda c:np.where(np.array(c)/255.<=.04045,np.array(c)/255./12.92,((np.array(c)/255.+.055)/1.055)**2.4)
q=P.reshape(-1,3); b=np.arctan2(q[:,2]/.68,q[:,0]); high=np.linalg.norm(q-surface(np.clip(q[:,1],-HALF,HALF),b),axis=1).reshape(COUNT,K)
# Light falls in between the yarns only from above: the deeper one lies, the darker the sage.
root,tip=lin(ROOT_),lin(TIP_); mix=(np.clip((high-.25)/1.5,0,1)*np.clip(.45+.8*T,0,1))[...,None]
C=root*(1-mix)+tip*mix; C=C*np.exp(own(.12)+G.normal(0,.20,COUNT))[:,None,None]
D=np.full((COUNT,K),WIDE)*G.normal(1,.14,COUNT)[:,None]*np.where(T<.85,1,.72)[None]
with open(OUT/'Toy.raw','wb') as f: np.array([COUNT,K],'i').tofile(f); P.astype('f').tofile(f); D.astype('f').tofile(f); np.clip(C,0,1).astype('f').tofile(f)
assert np.isfinite(P).all()

bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.unit_settings.scale_length=.01
fbx=lambda p:np.asarray(p,float)*[1,-1,1]
me=bpy.data.meshes.new('Toy'); me.from_pydata(fbx(V).tolist(),[],F); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.materials.append(bpy.data.materials.new('ToyCore'))
uv=me.uv_layers.new(name='UV'); li=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',li); uv.data.foreach_set('uv',np.c_[(li%24)/24,(li//24)/32].astype('f').ravel()); me.update()
ob=bpy.data.objects.new('Toy',me); S.collection.objects.link(ob)
for j,n in enumerate(names):
    g=ob.vertex_groups.new(name=n)
    for i in np.nonzero(W[:,j]>.001)[0]: g.add((int(i),),float(W[i,j]),'REPLACE')
arm=bpy.data.armatures.new('ToyBones'); ao=bpy.data.objects.new('Toy_Rig',arm); S.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
r=arm.edit_bones.new('root'); r.head=(0,0,0); r.tail=(0,-3,0)
for n,p in zip(names,at): b=arm.edit_bones.new(n); b.head=Vector(fbx(p)); b.tail=Vector(fbx(p+[0,1,0])); b.parent=r
bpy.ops.object.mode_set(mode='OBJECT'); ob.parent=ao; ob.modifiers.new('Skin','ARMATURE').object=ao
for o in (ob,ao): o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(OUT/'Toy.fbx'),use_selection=True,object_types={'MESH','ARMATURE'},bake_anim=False,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=False)
q=P.reshape(-1,3); print('TOY',COUNT,'yarns, long',np.ptp(q[:,1]).round(1),'wide',np.ptp(q[:,0]).round(1),'high',np.ptp(q[:,2]).round(1),'middle 98%',(np.percentile(q,99,axis=0)-np.percentile(q,1,axis=0)).round(1))
