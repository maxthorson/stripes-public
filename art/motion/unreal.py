"""blender -b -P art/motion/unreal.py -- [strands] : Stripes for Unreal.

Writes build/ue/Cat.fbx (skin, eyes, bones), CatFur.raw and CatWhiskers.raw
(for write-groom) and the walk as plain bone matrices in the game's Content.
Unreal's component space is x to his left, y forward, z up, in cm.
"""
import bpy,sys,struct
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(ROOT/'art/stripes'),str(ROOT/'art/motion')]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; COUNT=int(args[0]) if args else 1500000
from skeleton import HEAD; from form import EYE; import face
k=np.load(ROOT/'build/motion/walk.npz'); z=np.load(ROOT/'build/motion/cat.npz'); names=list(z['names']); OUT=ROOT/'build/ue'

# The eyes come from the portrait file, already built part by part.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'build/face/head.blend')); eyes=[]
for side,sg in (('Right',1),('Left',-1)):
    hub=bpy.data.objects['Eye'+side]
    for part in ('Sclera','Iris','Pupil','Cornea'):
        o=bpy.data.objects[part+side]; v=np.array([list(a.co) for a in o.data.vertices]); v=(v+np.array(hub.location))*[1000,-1000,1000]+HEAD
        if part=='Iris': q=v[:,[0,2]]-v[:,[0,2]].mean(0); r=np.linalg.norm(q,axis=1,keepdims=True); a=q/r; R0,R1=r.min(),r.max(); v[:,[0,2]]+=q/r*((R1-(R1-r)*(R1-1/np.sqrt((a[:,:1]/4.1)**2+(a[:,1:]/4.8)**2))/(R1-R0))-r)     # a pupil as wide as indoors in photos 44 and 48: narrower, he looks cross
        fs=[list(p.vertices) for p in o.data.polygons]
        # A real cornea bends light, so from the side his iris and pupil seem to fill the dome (photo 36). The game looks straight through clear
        # glass, past an iris that lies level with the lid's corner, and from the side he had no eye. So both lie close under the dome.
        E_=EYE*[sg,1,1]; dome=lambda r:np.sqrt(np.maximum(10.85**2-r*r,0))-np.sqrt(10.85**2-9.2**2)+np.sqrt(11.3**2-9.2**2)+E_[2]+HEAD[1]
        if part=='Iris': r=np.hypot(v[:,0]-E_[0],v[:,2]-E_[1]-HEAD[2]); v[:,1]=np.maximum(v[:,1],dome(r)-.7)
        if part=='Pupil':
            r=np.repeat(np.linspace(.01,5.4,14),48); a=np.tile(np.linspace(0,2*np.pi,48,endpoint=False),14); cap=np.stack([E_[0]+r*np.cos(a),dome(r)-.95,E_[1]+HEAD[2]+r*np.sin(a)],1); g=np.arange(14*48).reshape(14,48); h_=np.roll(g,-1,1)
            fs+=(np.stack([g[:-1],h_[:-1],h_[1:],g[1:]],-1).reshape(-1,4)+len(v)).tolist(); v=np.concatenate([v,cap])
        c=np.zeros((len(v),3)); 
        if 'Pigment' in o.data.attributes: q=np.empty((len(v),4),'f'); o.data.attributes['Pigment'].data.foreach_get('color',q.ravel()); c=q[:,:3]
        eyes.append((v,fs,c,2 if part=='Cornea' else 1,'eye_l' if sg>0 else 'eye_r'))
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.unit_settings.scale_length=.01

EXTRA={}
for i,e in enumerate(z['ears']):
    s='l' if e[:,0].mean()>0 else 'r'; EXTRA['ear_'+s]=e[np.argsort(e[:,2])[:len(e)//8]].mean(0)
for s,sg in (('l',1),('r',-1)): EXTRA['eye_'+s]=EYE*[sg,1,1]@np.array([[1,0,0],[0,0,1],[0,1,0]])+HEAD
# His loose flesh: bone, parent, where it hangs from, reach, strongest pull, whose skin it takes. No clip knows these
# bones, so they ride on their parent and only the game's weight layer (Softness.h) moves them.
TRUNK=('pelvis','lumbar1','lumbar2','thorax1','thorax2','withers'); PARENT={}
SOFT=[('belly',None,(0,-28,156),(94,98,60),.92,TRUNK),('chest',None,(0,160,205),(58,56,58),.80,TRUNK+('neck1','neck2'))]
for s,sg in (('l',1),('r',-1)):
    SOFT+=[('flank_'+s,'lumbar2',(sg*88,-34,204),(50,96,60),.88,TRUNK+('belly',)),('cheek_'+s,'head',(sg*40,256,298),(20,26,24),.50,('head','neck2'))]
SOFT.append(('scruff','withers',(0,140,350),(44,50,34),.55,TRUNK+('neck1','neck2')))
for n,p,c,_,_,_ in SOFT:
    if p: EXTRA[n]=np.array(c,float); PARENT[n]=p
EXTRA.update({n:face.to_cat(c) for n,c in face.BONES.items()})      # his living face: all of them hang from his head
ALL=names+sorted(EXTRA); index={n:i for i,n in enumerate(ALL)}

V=[];F=[];C=[];W=[];M=[]; base=0
def add(v,f,c,mat,w):
    global base
    V.append(np.asarray(v,float)); F.extend([[int(i)+base for i in q] for q in f]); M.extend([mat]*len(f)); C.append(c); W.append(w); base+=len(v)
def full(p,w):
    w=np.c_[w,np.zeros((len(w),len(EXTRA)),'f')]
    for n,_,c,reach,most,host in SOFT:
        h=[index[x] for x in host]; own=w[:,h].sum(1); g=most*np.exp(-(((p-np.array(c))/reach)**2).sum(1))
        if n in names: g=np.maximum(g*own-w[:,index[n]],0)/np.maximum(own,1e-6)
        g=np.clip(g,0,.95); w[:,h]*=(1-g)[:,None]; w[:,index[n]]+=g*own
    return w
def rigid(n,name): w=np.zeros((n,len(ALL)),'f'); w[:,index[name]]=1; return w
# An ear turns like living skin: its rim and tip go all the way, its foot only part of it, and the scalp round the foot is
# drawn along by as much, so that they never come apart. 12 of its rows lie hidden in his head (form.ear_sheet).
EARED=.42; _rows=np.concatenate([np.repeat(np.arange(162),90)]*2)
def ear_weights(e,name):
    t=np.clip((_rows-12)/52,0,1); own=EARED*np.clip((_rows+4)/16,0,1)+(1-EARED)*t*t*(3-2*t); w=np.zeros((len(e),len(ALL)),'f'); w[:,index[name]]=own; w[:,index['head']]=1-own; return w
def scalp(v,w):
    for e in z['ears']:
        foot=e[(_rows==12)|(_rows==16)][::3]; d=np.full(len(v),99.); near=np.nonzero(np.linalg.norm(v-foot.mean(0),axis=1)<60)[0]; d[near]=np.sqrt(((v[near,None]-foot[None])**2).sum(-1)).min(1)
        g=EARED*np.exp(-(np.maximum(d-2,0)/8)**2); g[g<.01]=0; g*=w[:,index['head']]; w[:,index['head']]-=g; w[:,index['ear_l' if e[:,0].mean()>0 else 'ear_r']]+=g
    return w
wet=lambda c,a:np.c_[np.sqrt(np.clip(c,0,1)),a]
add(z['body'],z['body_quads'],wet(z['body_tone'],np.zeros(len(z['body']))),0,full(z['body'],z['body_weights']))
PARTS=face.parts(z['head'],z['head_faces'],z['head_tone'],z['head_wet'],full(z['head'],z['head_weights']),index)
for v,f,c,w in PARTS: w=scalp(v,np.array(w)) if len(v)>20000 else w; add(v,f,wet(c[:,:3],c[:,3]),0,w)
for i in (0,1):
    e=z['ears'][i]; add(e,z['ear_faces'][i],wet(z['ear_tone'][i],np.zeros(len(e))),0,ear_weights(e,'ear_l' if e[:,0].mean()>0 else 'ear_r'))
for v,f,c,mat,bone in eyes: add(v,f,wet(c,np.ones(len(v))),mat,rigid(len(v),bone))
V=np.concatenate(V); C=np.concatenate(C); W=np.concatenate(W); fbx=lambda p:np.asarray(p,float)*[.1,-.1,.1]
me=bpy.data.meshes.new('Cat'); me.from_pydata(fbx(V).tolist(),[],F); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.polygons.foreach_set('material_index',np.array(M,'i'))
for n in ('Skin','Eye','Cornea'): me.materials.append(bpy.data.materials.new(n))
me.polygons.foreach_set('material_index',np.array(M,'i'))
a=me.color_attributes.new('Pigment','FLOAT_COLOR','POINT'); a.data.foreach_set('color',C.astype('f').ravel()); me.color_attributes.active_color=a
uv=me.uv_layers.new(name='UV'); li=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',li); uv.data.foreach_set('uv',(V[li][:,[1,2]]/800+.5).astype('f').ravel()); me.update()
ob=bpy.data.objects.new('Cat',me); S.collection.objects.link(ob)
top=np.argsort(-W,1)[:,:8]; w=np.take_along_axis(W,top,1); w[w<.004]=0; w/=w.sum(1,keepdims=True)
for j,n in enumerate(ALL):
    g=ob.vertex_groups.new(name=n); r,q=np.nonzero(top==j)
    for i,x in zip(r.tolist(),w[r,q].tolist()):
        if x>0: g.add((i,),x,'REPLACE')
arm=bpy.data.armatures.new('Skeleton'); ao=bpy.data.objects.new('Stripes',arm); S.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
E={}; E['root']=arm.edit_bones.new('root'); E['root'].head=(0,0,0); E['root'].tail=(0,-3,0)
for n in ALL:
    b=arm.edit_bones.new(n); E[n]=b
    if n in names: p=str(k['parent'][names.index(n)]); h,t=k['at'][names.index(n)]
    else: p,h=PARENT.get(n,'head'),EXTRA[n]; t=h+[0,10,0]
    b.head=Vector(fbx(h)); b.tail=Vector(fbx(t)); b.parent=E[p]
bpy.ops.object.mode_set(mode='OBJECT'); ob.parent=ao; ob.modifiers.new('Skin','ARMATURE').object=ao
for o in (ob,ao): o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(OUT/'Cat.fbx'),use_selection=True,object_types={'MESH','ARMATURE'},colors_type='LINEAR',prioritize_active_color=True,bake_anim=False,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_tspace=False)

def raw(path,p,r,c):
    n,m,_=p.shape; t=np.array([0,2,4,7])/7 if m==4 else np.array([0,4,7])/7 if m==3 else np.linspace(0,1,m); prof=np.where(t<.3,1,1-.92*((t-.3)/.7)**1.2)
    with open(path,'wb') as f: np.array([n,m],'i').tofile(f); assert len(p)==len(r)==len(c) and c.shape==p.shape,(p.shape,c.shape); (p*.1).astype('f').tofile(f); (r[:,None]*prof*.2).astype('f').tofile(f); np.asarray(c,'f').tofile(f)
G=np.random.default_rng(5); N=len(z['strands']); i=np.sort(G.choice(N,min(COUNT,N),replace=False)); K=[0,4,7]; lids,like=face.lid_fur_outside(PARTS[0],index,z['strands'][:,0])
# His shut lid is as light as the fur round it, and toward his nose it is white (owner's photo of him asleep, 26 December).
u_=np.clip((16.4-abs(lids[:,0,0]))/3+G.normal(0,.25,len(lids)),0,1)[:,None,None]; lid_dye=np.clip(z['dye'][like][:,K]*G.uniform(1.9,2.9,len(lids))[:,None,None],0,.55)*(1-u_)+np.array((.40,.35,.30))*u_
raw(OUT/'CatFur.raw',np.concatenate([z['strands'][i][:,K],lids[:,[0,2,3]]]),np.concatenate([z['radius'][i]*N/len(i),np.where(like<0,.034,G.uniform(.030,.044,len(lids)))]),np.concatenate([z['dye'][i][:,K],np.where((like<0)[:,None,None],np.array((.012,.009,.008)),lid_dye)]))
q=z['whiskers']; raw(OUT/'CatWhiskers.raw',q,z['whisker_radius']*.8,np.where(z['whisker_radius'][:,None,None]<.02,np.linspace(.03,.05,q.shape[1])[None,:,None],np.linspace(.85,.70,q.shape[1])[None,:,None])*np.random.default_rng(3).uniform(.65,1.15,(len(q),1,1))*np.ones(q.shape))      # finer than a pixel, so tone thins them: from a step away his brow bristles sink into the dark fur behind them
assert list(k['names'])==names      # his clips come from clips.py
for n,*_ in SOFT: print('CAT soft',n,'pulls',int((W[:,index[n]]>.1).sum()),'points, most',round(float(W[:,index[n]].max()),2),'around',(V*W[:,index[n]][:,None]).sum(0)/W[:,index[n]].sum())
print('CAT',V.min(0).round(),V.max(0).round(),len(V),'points',len(F),'faces',len(i),'strands',len(ALL),'bones','ears',EXTRA)
