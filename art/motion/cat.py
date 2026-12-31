"""blender -b -P art/motion/cat.py -- cat.npz out_prefix view width samples phase... : furred stills or walk frames.

Views: side, right, quarter, front, back, face. Phase "rest" is the standing pose.
The walk plays on the spot here; the plain floor is the only setting.
"""
import math,bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2]; ARGS=a=sys.argv[sys.argv.index('--')+1:]; src,out,view,W,SAMP,phases=a[0],a[1],a[2],int(a[3]),int(a[4]),a[5:]
z=np.load(src); walk=np.load(ROOT/'build/motion/walk.npz'); names=list(z['names']); A=walk['matrices']
sys.argv=['x','--',str(ROOT/'build/motion/_shell.blend'),str(ROOT/'build/motion/head.npz')]; code=(ROOT/'art/stripes/head.py').read_text()
code=code.replace("skin=mesh('Stripes',z['points'],z['faces'],z['skin'],z['wet'],m)","").replace("for i,side in enumerate(('Right','Left')): mesh('Ear'","for i,side in enumerate(()): mesh('Ear'").split("hair('Groom',")[0]; exec(compile(code.replace('__file__',repr(str(ROOT/'art/stripes/head.py'))),'head','exec'),globals())
a=ARGS; out,W=a[1],int(a[3]); z=np.load(src); S=bpy.context.scene; sys.path.insert(0,str(ROOT/'art/motion')); from skeleton import HEAD
m2b=np.array([[.001,0,0,0],[0,-.001,0,0],[0,0,.001,0],[0,0,0,1]]); cat=lambda p:(np.asarray(p,'f')*np.array([.001,-.001,.001],'f'))


def blend(p,Wt,M):
    B=(Wt@M.reshape(len(M),16)).reshape(-1,4,4); return np.einsum('nij,nj->ni',B[:,:3,:3],p)+B[:,:3,3] if p.ndim==2 else np.einsum('nij,nkj->nki',B[:,:3,:3],p)+B[:,None,:3,3]


def surf(name,p,f,tone,wet,mat):
    me=bpy.data.meshes.new(name); me.from_pydata(cat(p).tolist(),[],np.asarray(f).tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.color_attributes.new('Pigment','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[tone,np.ones(len(p))].astype('f').ravel())
    me.attributes.new('Wet','FLOAT','POINT').data.foreach_set('value',np.asarray(wet,'f')); me.materials.append(mat); me.update(); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); return o


def fur(name,p,color,rad,mat,tip):
    N,k,_=p.shape; d=bpy.data.hair_curves.new(name); d.add_curves([k]*N); d.attributes['position'].data.foreach_set('vector',cat(p).ravel()); t=np.linspace(0,1,k); prof=np.where(t<.55,1,1-(1-tip)*((t-.55)/.45)**1.3)*np.interp(t,[0,.15],[.75,1])
    r=d.attributes.get('radius') or d.attributes.new('radius','FLOAT','POINT'); r.data.foreach_set('value',(rad[:,None]*prof*.001).astype('f').ravel())
    if color is not None: d.attributes.new('Pigment','FLOAT_COLOR','POINT').data.foreach_set('color',np.concatenate([color,np.ones((N,k,1),'f')],2).ravel())
    d.materials.append(mat); d.update_tag(); o=bpy.data.objects.new(name,d); S.collection.objects.link(o); return o


def strand(name,color=None):
    m,n,l=material(name); n.remove(n['Principled BSDF']); h=n.new('ShaderNodeBsdfHairPrincipled'); h.model='CHIANG'; h.parametrization='COLOR'; h.inputs['Roughness'].default_value=.38; h.inputs['Radial Roughness'].default_value=.62; h.inputs['Random Roughness'].default_value=.2; h.inputs['IOR'].default_value=1.55
    if color: h.inputs['Color'].default_value=(*color,1)
    else: l.new(attribute(n,'Pigment').outputs['Color'],h.inputs['Color'])
    l.new(h.outputs[0],n['Material Output'].inputs['Surface']); return m


skin_mat=bpy.data.materials['Skin']; ear_mat=bpy.data.materials['Ear']
B=surf('Body',z['body'],z['body_quads'],z['body_tone'],np.zeros(len(z['body'])),skin_mat); H=surf('Head',z['head'],z['head_faces'],z['head_tone'],z['head_wet'],skin_mat); E=[surf('Ear',z['ears'][i],z['ear_faces'][i],z['ear_tone'][i],np.zeros(len(z['ears'][i])),ear_mat) for i in(0,1)]
G=fur('Groom',z['strands'],z['dye'],z['radius'],strand('Fur'),.18); K=fur('Whiskers',z['whiskers'],None,z['whisker_radius'],strand('Whisker',(.93,.90,.85)),.08)
headroot=bpy.data.objects.new('HeadRoot',None); S.collection.objects.link(headroot)
for o in list(S.collection.objects):
    if o.name in('EyeRight','EyeLeft') or o in E or o is K: o.parent=headroot
# Each ear turns on its own base: + swings the opening out to his side. Walking, he carries them half out.
for i,o in enumerate(E):
    p=cat(z['ears'][i]); base=Vector(p[np.argsort(p[:,2])[:len(p)//8]].mean(0).tolist()); a=math.radians(28)*(-1 if base.x<0 else 1); o.matrix_basis=Matrix.Translation(base)@Matrix.Rotation(a,4,'Z')@Matrix.Translation(-base)
offset=Matrix.Translation(cat(HEAD).tolist())
for n in('EyeRight','EyeLeft'): bpy.data.objects[n].matrix_basis=offset@bpy.data.objects[n].matrix_basis


import os
TRAVEL=float(os.environ['TRAVEL']) if 'TRAVEL' in os.environ else np.mean([float(q[1:]) for q in phases]) if phases[0][0]=='t' else 0      # clips rendered in parts share one centre


def pose(ph):
    if ph=='rest': M=np.tile(np.eye(4),(len(names),1,1))
    else: u=float(ph.lstrip('t'))%1*len(A); i=int(u); w=u-i; M=A[i%len(A)]*(1-w)+A[(i+1)%len(A)]*w
    if ph[0]=='t': M=M.copy(); M[:,1,3]+=float(walk['stride'])*(float(ph[1:])-TRAVEL)
    B.data.vertices.foreach_set('co',cat(blend(z['body'],z['body_weights'],M)).ravel()); B.data.update(); H.data.vertices.foreach_set('co',cat(blend(z['head'],z['head_weights'],M)).ravel()); H.data.update()
    G.data.attributes['position'].data.foreach_set('vector',cat(blend(z['strands'],z['strand_weights'],M)).ravel()); G.data.update_tag(); headroot.matrix_world=Matrix((m2b@M[names.index('head')]@np.linalg.inv(m2b)).tolist())


# A plain floor that curves up into a plain wall, so nothing behind him goes black.
prof=[(0,0),(1.5,0)]+[(3.2+1.2*math.sin(a),1.2-1.2*math.cos(a)) for a in np.linspace(0,math.pi/2,12)]+[(4.4,4.)]; ring=64
fm=bpy.data.meshes.new('Floor'); fm.from_pydata([(q*math.cos(t),q*math.sin(t),h) for q,h in prof for t in np.arange(ring)*2*math.pi/ring],[],[(i*ring+j,i*ring+(j+1)%ring,(i+1)*ring+(j+1)%ring,(i+1)*ring+j) for i in range(len(prof)-1) for j in range(ring)]); fm.polygons.foreach_set('use_smooth',[True]*len(fm.polygons)); fo=bpy.data.objects.new('Floor',fm); S.collection.objects.link(fo); bpy.context.view_layer.objects.active=fo
fl,n,l=material('Floor'); n['Principled BSDF'].inputs['Base Color'].default_value=(.115,.092,.074,1); n['Principled BSDF'].inputs['Roughness'].default_value=.7; bpy.context.object.data.materials.append(fl)
def lamp(name,loc,size,power,color):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.size=size; d.color=color; o=bpy.data.objects.new(name,d); o.location=loc; o.rotation_euler=(Vector((0,0,.18))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
# His living room at dusk: a warm lamp-lit window from one side, a faint cool
# bounce from the other, and a soft glow behind him that catches the fur.
lamp('Window',(-1.7,-1.25,1.55),.75,46,(1,.87,.70)); lamp('Bounce',(1.3,-1.9,.8),1.8,12,(.74,.84,1)); lamp('Glow',(.9,1.9,1.25),.8,24,(1,.84,.66))
w=bpy.data.worlds.new('Room'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.50,.62,.85,1); w.node_tree.nodes['Background'].inputs[1].default_value=.22
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.25
S.render.engine='CYCLES'; c=S.cycles; c.max_bounces=24; c.transmission_bounces=24; c.glossy_bounces=8; c.diffuse_bounces=3; c.transparent_max_bounces=16; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.caustics_reflective=False; c.sample_clamp_indirect=5; c.samples=SAMP; S.cycles_curves.shape='RIBBONS'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.2
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices(); [setattr(d,'use',d.type=='METAL') for d in p.devices]; c.device='GPU'
cams={'above':((.12,.95,1.75),(0,0,.24),50),'side':((2.05,.02,.40),(0,.03,.205),70),'right':((-2.05,.02,.40),(0,.03,.205),70),'quarter':((-1.15,-1.5,.55),(0,-.04,.205),70),'left':((1.15,-1.5,.55),(0,-.04,.205),70),'front':((-.10,-1.9,.42),(0,0,.19),75),'back':((-.95,1.6,.6),(0,.05,.18),70),'pass':((-2.5,-.55,.42),(0,-.02,.20),66),'face':((-.12,-1.05,.40),(0,-.27,.30),95)}
if view[:5]=='match':
    import json; q=json.load(open(ROOT/'build/motion/side'/f'cam_{view[6:]}.json')); b=np.array([-np.cos(q['el'])*np.cos(q['az']),np.cos(q['el'])*np.sin(q['az']),np.sin(q['el'])]); aim=cat(np.array(q['aim'])).tolist(); loc=cat(np.array(q['aim'])+b*q['dist']).tolist(); lens=36*q['f']/q['w']
else: loc,aim,lens=cams[view]
cd=bpy.data.cameras.new('c'); cd.lens=lens; cd.clip_start=.01; co=bpy.data.objects.new('c',cd); S.collection.objects.link(co); S.camera=co; co.location=loc; co.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.render.resolution_x,S.render.resolution_y=W,int(W*.62)//2*2
if view[:5]=='match': co.rotation_euler=(co.rotation_euler.to_matrix()@Matrix.Rotation(q['roll'],3,'Z')).to_euler(); S.render.resolution_y=int(W*q['h']/q['w']); cd.shift_x=.5-q['cx']/q['w']; cd.shift_y=(q['cy']-q['h']/2)/q['w']
for i,ph in enumerate(phases): pose(ph); S.render.filepath=f'{out}_{view}_{ph if len(phases)<9 else "%03d"%i}.png'; bpy.ops.render.render(write_still=True)
