"""blender -b -P art/stripes/head.py -- [out.blend] : assemble Stripes' head from build/face/head.npz."""
import bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'art/stripes'))
from form import EYE
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; out=args[0] if args else str(ROOT/'build/face/head.blend')
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; z=np.load(args[1] if len(args)>1 else ROOT/'build/face/head.npz')
to=lambda p:np.asarray(p,'f')[...,[0,2,1]]*np.array([.001,-.001,.001],'f')


def material(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links


def mesh(name,p,f,color=None,wet=None,mat=None):
    me=bpy.data.meshes.new(name); me.from_pydata(to(p).tolist(),[],np.asarray(f).tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    if color is not None: me.color_attributes.new('Pigment','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[color,np.ones(len(p))].astype('f').ravel())
    if wet is not None: me.attributes.new('Wet','FLOAT','POINT').data.foreach_set('value',np.asarray(wet,'f'))
    me.update(); o=bpy.data.objects.new(name,me); S.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def attribute(n,name):
    a=n.new('ShaderNodeAttribute'); a.attribute_name=name; return a


# Skin and nose leather.
m,n,l=material('Skin'); b=n['Principled BSDF']; l.new(attribute(n,'Pigment').outputs['Color'],b.inputs['Base Color'])
r=n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.62; r.inputs['To Max'].default_value=.24; l.new(attribute(n,'Wet').outputs['Fac'],r.inputs['Value']); l.new(r.outputs[0],b.inputs['Roughness'])
b.inputs['Subsurface Weight'].default_value=.18; b.inputs['Subsurface Radius'].default_value=(.0016,.0006,.0004); b.inputs['Subsurface Scale'].default_value=1.
co=n.new('ShaderNodeTexCoord'); v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=1500; l.new(co.outputs['Object'],v.inputs['Vector']); bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.22; bp.inputs['Distance'].default_value=.00025; l.new(v.outputs['Distance'],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
skin=mesh('Stripes',z['points'],z['faces'],z['skin'],z['wet'],m)
m,n,l=material('Ear'); b=n['Principled BSDF']; a=attribute(n,'Pigment'); l.new(a.outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.6
t=n.new('ShaderNodeBsdfTranslucent'); l.new(a.outputs['Color'],t.inputs['Color']); mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.25; l.new(b.outputs[0],mx.inputs[1]); l.new(t.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs['Surface'])
for i,side in enumerate(('Right','Left')): mesh('Ear'+side,z['ears'][i],z['ear_faces'][i],z['ear_color'][i],None,m)


# Eyes: globe with a clear dome, a recessed cone of iris and a real pupil hole.
def ring(profile,k=192,ay=None):
    a=np.linspace(0,2*np.pi,k,endpoint=False); p=np.array(profile)
    rx=p[:,0][:,None]; ry=rx if ay is None else np.array(ay)[:,None]
    v=np.stack([rx*np.cos(a),ry*np.sin(a),np.broadcast_to(p[:,1][:,None],(len(p),k))],-1).reshape(-1,3); g=np.arange(len(p)*k).reshape(len(p),k); h=np.roll(g,-1,1)
    return v,np.stack([g[:-1],h[:-1],h[1:],g[1:]],-1).reshape(-1,4),a


gm,n,l=material('Cornea'); n.remove(n['Principled BSDF']); g=n.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value=1.336; g.inputs['Roughness'].default_value=0
tr=n.new('ShaderNodeBsdfTransparent'); lp=n.new('ShaderNodeLightPath'); ma=n.new('ShaderNodeMath'); ma.operation='MAXIMUM'; l.new(lp.outputs['Is Shadow Ray'],ma.inputs[0]); l.new(lp.outputs['Is Diffuse Ray'],ma.inputs[1]); mx=n.new('ShaderNodeMixShader'); l.new(ma.outputs[0],mx.inputs[0]); l.new(g.outputs[0],mx.inputs[1]); l.new(tr.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n['Material Output'].inputs['Surface'])
im,n,l=material('Iris'); b=n['Principled BSDF']; l.new(attribute(n,'Pigment').outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.55; b.inputs['Specular IOR Level'].default_value=.2
bm,n,l=material('Pupil'); n['Principled BSDF'].inputs['Base Color'].default_value=(.002,.002,.002,1); n['Principled BSDF'].inputs['Roughness'].default_value=1; n['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
R=np.random.default_rng(3); GR=11.3; IR=8.75
for i,side in enumerate(('Right','Left')):
    sgn=1 if i==0 else -1; hub=bpy.data.objects.new('Eye'+side,None); S.collection.objects.link(hub); hub.location=to(EYE*[sgn,1,1]).tolist(); parts=[]
    # Dome: a tighter sphere breaking out of the globe at the limbus.
    th=np.linspace(0,1,70); rr=np.sin(th*np.pi/2)*9.2; dome=np.sqrt(10.85**2-rr**2); dome=dome-dome[-1]+np.sqrt(GR**2-9.2**2); prof=np.c_[rr,dome]; prof[0,0]=1e-3
    front,f,_=ring(prof); parts.append(('Cornea'+side,front,f,None,gm))
    # Sclera and black choroid behind.
    ph=np.linspace(np.arcsin(9.15/GR),np.pi,60); v,f,_=ring(np.c_[GR*np.sin(ph)+1e-3,GR*np.cos(ph)]); parts.append(('Sclera'+side,v,f,np.full((len(v),3),(.035,.024,.02)),im))
    q=np.linspace(0,1,40); PX,PY=4.6,5.1; rx=PX+(IR+.35-PX)*q; ry=PY+(IR+.35-PY)*q; zz=6.45+.55*(1-q)+.12*np.sin(q*9)*(1-q)
    v,f,a=ring(np.c_[rx,zz],360,ry); Q=np.repeat(q,360); A_=np.tile(a,40)
    fib=sum(R.uniform(.4,1)*np.sin(k*A_+R.uniform(0,6.3)+3*Q*R.uniform(-.5,.5)) for k in R.integers(24,120,26))/5
    c=np.array((.212,.178,.112))*(1-Q)[:,None]+np.array((.133,.123,.084))*Q[:,None]; warm=np.exp(-(Q/.22)**2)[:,None]; c=c+(np.array((.20,.150,.065))-c)*warm*.55
    c=c*np.exp(.10*fib)[:,None]; c*=(1-.9*np.clip((Q-.74)/.26,0,1)**1.5)[:,None]; c*=(1-.75*np.clip(1-Q/.05,0,1))[:,None]; c*=(1-.10-.38*np.clip((v[:,1]-1.5)/5.5,0,1)**1.3)[:,None]; v[:,2]+=.05*fib; parts.append(('Iris'+side,v,f,np.clip(c,0,1),im))
    v,f,_=ring([(1e-3,3.4),(8,3.4),(8.9,6.2)]); parts.append(('Pupil'+side,v,f,None,bm))
    for name,v,f,c,mat in parts: o=mesh(name,v,f,c,None,mat); o.parent=hub
    hub.rotation_mode='QUATERNION'; hub['side']=sgn

# Coat.
def hair(name,p,color,rad,mat,tip=.18):
    N,k,_=p.shape; d=bpy.data.hair_curves.new(name); d.add_curves([k]*N); d.attributes['position'].data.foreach_set('vector',to(p).ravel())
    t=np.linspace(0,1,k); prof=np.where(t<.55,1,1-(1-tip)*((t-.55)/.45)**1.3)*np.interp(t,[0,.15],[.75,1]); w=(rad[:,None]*prof*.001).astype('f').ravel()
    a=d.attributes.get('radius') or d.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',w)
    if color is not None: d.attributes.new('Pigment','FLOAT_COLOR','POINT').data.foreach_set('color',np.concatenate([color,np.ones((N,k,1),'f')],2).ravel())
    d.materials.append(mat); d.update_tag(); o=bpy.data.objects.new(name,d); S.collection.objects.link(o); return o


def strand(name,color=None):
    m,n,l=material(name); n.remove(n['Principled BSDF']); h=n.new('ShaderNodeBsdfHairPrincipled'); h.model='CHIANG'; h.parametrization='COLOR'
    h.inputs['Roughness'].default_value=.38; h.inputs['Radial Roughness'].default_value=.62; h.inputs['Random Roughness'].default_value=.2; h.inputs['IOR'].default_value=1.55; h.inputs['Offset'].default_value=.0349
    if color: h.inputs['Color'].default_value=(*color,1)
    else: l.new(attribute(n,'Pigment').outputs['Color'],h.inputs['Color'])
    l.new(h.outputs[0],n['Material Output'].inputs['Surface']); return m


hair('Groom',z['strands'],z['dye'],z['radius'],strand('Fur')); hair('Whiskers',z['whiskers'],None,z['whisker_radius'],strand('Whisker',(.93,.90,.85)),.08)

# Warm room light, like the evening photos.
def area(name,loc,size,power,color):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.size=size; d.color=color; o=bpy.data.objects.new(name,d); o.location=loc; o.rotation_euler=(Vector((0,-.02,-.01))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
area('Key',(-.34,-.62,.62),.30,9,(1,.87,.70)); area('Fill',(.6,-.7,.1),.8,2.2,(1,.90,.78)); area('Rim',(.35,.5,.55),.4,3,(1,.85,.68))
w=bpy.data.worlds.new('Room'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.90,.78,1); w.node_tree.nodes['Background'].inputs[1].default_value=.16
S.render.engine='CYCLES'; c=S.cycles; c.max_bounces=48; c.transmission_bounces=48; c.glossy_bounces=24; c.diffuse_bounces=4; c.transparent_max_bounces=24; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.caustics_refractive=True; c.caustics_reflective=False; c.sample_clamp_indirect=6
S.cycles_curves.shape='RIBBONS'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.use_white_balance=False; S.view_settings.exposure=.35
bpy.ops.wm.save_as_mainfile(filepath=out)
