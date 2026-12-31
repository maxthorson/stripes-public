"""Run with Blender in background mode after sculpt.py. All pigment is synthetic."""
import bpy
from mathutils import Vector
from pathlib import Path
import numpy as np
import sys
from numpy import sin,cos,pi,sqrt,exp,stack,maximum
root=Path(__file__).resolve().parents[2]
out=root/'build/ue'
sys.path.insert(0,str(Path(__file__).parent))
import eyes
from muzzle import fit as fit_muzzle
from blender_mesh import xyz, mesh, material, curves

data=np.load(out/'study.npz')
rng=np.random.default_rng(164)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.diffuse_bounces=2
scene.cycles.use_adaptive_sampling=True
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Base Contrast'
scene.render.resolution_x=960
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.world=bpy.data.worlds.new('Cool grey')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.17,.20,.24,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.65


def patch(name,pts,color,mat,reverse=False):
    h,w,_=pts.shape
    i=np.arange(h*w).reshape(h,w)[:-1,:-1].ravel()
    f=stack([i,i+1,i+1+w,i+w],1)
    return mesh(name,pts.reshape(-1,3),f[:,::-1] if reverse else f,color.reshape(-1,3),mat)


fur=material('Tabby undercoat',.79,.20)
head=mesh('Stripes',data['points'],data['faces'],data['tint'],fur)
hair=curves('Groom',data['strands'],data['colors'],data['radii'],material('Hair',.56,.23,True))
eye=material('Cornea',.174,.22)
nose=material('NasalLeather',.57,.18)
rim=material('LidMargin',.46,.25)
closed_rims={}
for sign,side in [(-1,'Right'),(1,'Left')]:
    # Spherical corneal surface with irregular limbus, iris fibres and a dark pupil.
    lat,lon=np.mgrid[-1.567:1.567:196j,-pi:pi:385j]
    x=12.68*sin(lon)*cos(lat)
    y=12.68*sin(lat)
    d=12.68*cos(lat)*cos(lon)
    a=np.arctan2(y,x)
    r=np.hypot(x,y)/10.7
    light=np.clip(.76-.039*y,.36,.98)
    texture=(.068*sin(81*a+2*r+.6*sin(27*a))+.033*cos(148*a-3*r)
             +.027*sin(55*a+sin(16*r))+.024*cos(29*a+r)+rng.normal(0,.022,r.shape))
    iris=np.array([.455,.426,.331])+np.array([.109,.103,.09])*exp(-((r-.72)/.21)**2)[...,None]
    iris+=np.array([.065,.048,.007])*exp(-((r-.47-.04*sin(19*a))/.15)**2)[...,None]
    rgb=iris*((light+texture)*np.clip(4.25-4.42*r,.19,1))[...,None]
    pupil=((x+.68*sign+.48)/4.08)**2+((y-.64)/5.05)**2
    # A dark limbal ring and a soft pupil margin, without jagged color steps.
    mix=np.clip((pupil-.84)/.32,0,1)*(d>0)
    rgb=np.array([.088,.063,.086])+mix[...,None]*(rgb-[.088,.063,.086])
    # Soft reflection of the large key with a separate sharp corneal highlight.
    reflection=exp(-((x+1.57)/4.4)**2-((y-2.75)/2.35)**2)
    rgb=np.sqrt(rgb**2+reflection[...,None]*np.array([.035,.041,.064]))
    # A dim lower corneal reflection under the broad window light.
    glint=exp(-((x+2.16)/.58)**2-((y+.54)/.49)**2)
    rgb+=glint[...,None]*np.array([.45,.47,.5])
    patch('Eye'+side,stack([x+sign*eyes.CENTER,y+.3,d+33],2),rgb,eye)
    for top in (-1,1):
        t,u=np.mgrid[0:1:8j,-1:1:102j]
        x=u*eyes.HALF_WIDTH
        y=eyes.baseline(u)+(eyes.upper(u) if top>0 else eyes.lower(u))*(1-u*u)+top*(t-.23)*1.06
        d=33+sqrt(maximum(.1,13.37**2-x*x-(y-.3)**2))+.18*sin(t*pi)
        rgb=np.array([.151,.103,.122])+(.14*t*t)[...,None]
        name='Rim'+side+str(top)
        patch(name,stack([sign*(eyes.CENTER+x),y,d],2),rgb,rim,sign*top<0)
        # A common edge on the globe keeps the two rims in contact without
        # driving one through the other as the upper lid settles.
        seam=eyes.baseline(u)-1.48*(1-u*u)+top*t*.76
        depth=33+sqrt(13.37**2-x*x-(seam-.3)**2)+.12*sin(t*pi)
        closed_rims[name]=xyz(stack([sign*(eyes.CENTER+x),seam,depth],2).reshape(-1,3))

# A curved triangular nose with recessed nostrils, edging and pigment on his right.
t,u=np.mgrid[0:1:64j,-1:1:109j]
x=u*(1.04+7.87*sin(1.88*t))
y=-27.2+11.1*t-1.15*u*u+.13*cos(4*u)*t+.18*u
w=abs(u)-.548-.023*u
nostril=exp(-(w/.216)**4-((t-.51-.54*w+.67*w*w-.022*u)/.104)**2)
d=60.72+4.18*sin(t*2.92)-2.48*u*u-.63*nostril-1.36*t-.89*u**8-1.86*t**5
# Blend the upper edge into the bridge and indent the vertical groove.
d-=.28*exp(-(u/.115)**2)*(1-t)+.42*t**4
d+=.042*sin(11*x+.4*cos(13*y))*cos(10*y+.3*sin(9*x))
rgb=np.array([.727,.42,.47])+(.082*t-.063*u*u+rng.normal(0,.025,t.shape))[...,None]
# The pigment on his right nostril follows the thin dark line to his lip.
ink=maximum(nostril*(.82-.23*u),exp(-((u+.574)/.254)**4-((t-.715)/.235)**4))
ink=maximum(ink,exp(-((u+.56)/.257)**2)*np.clip((.59-t)*7,0,1))
rgb+=(np.array([.189,.097,.129])-rgb)*np.clip(ink*1.06,0,1)[...,None]
rgb*=1-.12*exp(-(u/.12)**2)[...,None]*(1-t[...,None])
patch('Nose',fit_muzzle(stack([x,y,d],2)),rgb,nose)
paths=[]
for s in [-1,1]:
    for i in range(21):
        t=np.linspace(0,1,14)
        if i<17:
            x=10+2.65*(i%4)+rng.uniform(-1,1)
            paths.append(stack([s*(x+t*rng.uniform(48,79)), -23-2*(i%4)+(rng.uniform(-3,4)+25-i*2.87)*t-rng.uniform(8,23)*t*t, 56.8-.36*(x-11)+t*24-t*t*rng.uniform(22,59)],1))
        else:
            paths.append(stack([s*(14+t*(i-16)*8), 9+t*rng.uniform(24,44)-12*t*t, 39+31*t-rng.uniform(8,23)*t*t],1))
paths=np.array(paths)
# The whisker shafts follow the pads without changing the brow tufts.
for start in (0,21):
    pads=paths[start:start+17]
    pads[:]=fit_muzzle(pads)
whiskers=curves('Whiskers',paths,np.repeat(rng.uniform(.72,.92,(len(paths),1)),3,axis=1),rng.uniform(.038,.065,len(paths)),material('Vibrissae',.39))
# A heavy upper lid for his relaxed expression, preserving the globe.
# Keep the free edges on concentric arcs instead of flattening the eyeballs.
def lid_positions(original,closed=False):
    X,d,y=original.T*1000
    d=-d
    u,v=eyes.coordinates(X,y)
    influence=np.clip((d-31)/6,0,1)*np.clip((16-abs(v))/8,0,1)
    span=np.clip(1-u*u,0,1)
    if closed:
        # Follow the two cut arcs to a single curved seam below the pupil.
        # Fade behind the orbital rim so cheek and brow remain anchored.
        upper=v>0
        arc=np.where(upper,eyes.upper(u),eyes.lower(u))*span
        crease=-1.48*span
        edge=np.clip(abs(v)/maximum(.2,.72*abs(arc)),0,1)
        drop=(arc-crease+np.sign(v)*.15*span)*influence*edge
    else:
        drop=(np.clip(v/4,0,1)*2.52+np.clip(v/-4,0,1)*-.65)*influence*span**.72
    offset=sqrt(maximum(0,(d-33)**2+(y-.3)**2-(y-drop-.3)**2))-(d-33)
    relaxed=original.copy()
    relaxed[:,2]-=.001*drop
    relaxed[:,1]-=.001*np.where(abs(drop)>.001,offset,0)
    return relaxed


def lid_shape(ob):
    original=np.empty((len(ob.data.vertices),3),dtype='f')
    ob.data.vertices.foreach_get("co",original.ravel())
    ob.shape_key_add(name='Alert')
    sleepy=ob.shape_key_add(name='Sleepy',from_mix=False)
    sleepy.data.foreach_set('co',lid_positions(original).ravel())
    blink=ob.shape_key_add(name='Blink',from_mix=False)
    closed=closed_rims[ob.name] if ob.name in closed_rims else lid_positions(original,True)
    blink.data.foreach_set('co',closed.ravel())
    # Subtract the resting expression in proportion to closure.
    correction=ob.shape_key_add(name='Release sleepy',from_mix=False)
    correction.relative_key=sleepy
    return sleepy,blink,correction


def follow_lid(socket,prop,expression):
    driver=socket.driver_add(prop).driver
    for name in ('Sleepy','Blink'):
        if name.lower() not in expression:
            continue
        control=driver.variables.new()
        control.name=name.lower()
        control.type='SINGLE_PROP'
        control.targets[0].id_type='KEY'
        control.targets[0].id=head.data.shape_keys
        control.targets[0].data_path=f'key_blocks["{name}"].value'
    driver.expression=expression


sleepy,blink,release=lid_shape(head)
follow_lid(release,'value','sleepy*blink')
for ob in scene.objects:
    if ob.name.startswith('Rim'):
        for key,weight in zip(lid_shape(ob),('sleepy','blink','sleepy*blink')):
            follow_lid(key,'value',weight)
roots=xyz(data['strands'][:,0,:])
group=bpy.data.node_groups.new('Lid fur','GeometryNodeTree')
for direction in ('INPUT','OUTPUT'):
    group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
source=group.nodes.new('NodeGroupInput')
source.location=(-800,180)
previous=source.outputs[0]
for i,(name,weight) in enumerate([('LidOffset','sleepy*(1-blink)'),('BlinkOffset','blink')]):
    delta=lid_positions(roots,closed=bool(i))-roots
    offset=hair.data.attributes.new(name,'FLOAT_VECTOR','CURVE')
    offset.data.foreach_set('vector',delta.ravel())
    attr=group.nodes.new('GeometryNodeInputNamedAttribute')
    attr.data_type='FLOAT_VECTOR'
    attr.inputs['Name'].default_value=name
    scale=group.nodes.new('ShaderNodeVectorMath')
    scale.operation='SCALE'
    follow_lid(scale.inputs['Scale'],'default_value',weight)
    move=group.nodes.new('GeometryNodeSetPosition')
    attr.location=(-800,-100-i*280)
    scale.location=(-580,-100-i*280)
    move.location=(-340+i*230,180)
    group.links.new(previous,move.inputs['Geometry'])
    group.links.new(attr.outputs['Attribute'],scale.inputs[0])
    group.links.new(scale.outputs[0],move.inputs['Offset'])
    previous=move.outputs[0]
sink=group.nodes.new('NodeGroupOutput')
sink.location=(140,180)
group.links.new(previous,sink.inputs[0])
hair.modifiers.new('Follow eyelids','NODES').node_group=group
sleepy.value=.77
scene.frame_end=60
scene.render.fps=24
for f,value in [(1,0),(31,0),(39,1),(41,1),(54,0),(61,0)]:
    blink.value=value
    blink.keyframe_insert('value',frame=f)
scene.frame_set(1)


def point(obj,loc,target=(0,0,0)):
    obj.location=loc
    obj.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()


for name,location,size,power,tone in [
    ('Window',(-.24,-.43,.32),.42,2.52,(1,.87,.86)),
    ('Fill',(.28,-.4,.075),.30,.64,(.91,.85,1)),
    ('Edge',(.21,.22,.25),.39,1.62,(1,.92,.84))]:
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=power
    lamp.color=tone
    lamp.shape='DISK'
    lamp.size=size
    obj=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    point(obj,location)
cam=bpy.data.cameras.new('Portrait')
cam.lens=80
cam.clip_start=.002
camera=bpy.data.objects.new('Camera',cam)
scene.collection.objects.link(camera)
scene.camera=camera
def frame(angle):
    a=np.radians(float(angle))
    point(camera,(.43*sin(a),-.43*cos(a),.025),(0,-.009,-.002))
frame(0)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.clip_start=.001
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='VERTEX'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Stripes.blend'),compress=True)
for angle in sys.argv[sys.argv.index('--')+1:]:
    alert=angle in ('alert','match')
    scene.frame_set({'blink':40,'blink32':40,'half':35}.get(angle,1))
    sleepy.value=0 if alert else .77
    if alert:
        # Preserve the original comparison angle and vary only camera X.
        point(camera,(-.009 if angle=='alert' else -.027,-.407,.116),(-.0023,-.008,-.0024))
        camera.rotation_euler.rotate_axis('Z',-.188)
    elif angle=='bed':
        point(camera,(-.113,-.395,.106),(-.009,-.008,-.003))
        camera.rotation_euler.rotate_axis('Z',.09)
    else:
        frame({'blink':'0','half':'0','blink32':'32'}.get(angle,angle))
    scene.render.filepath=str(out/f'angle{angle}.png')
    bpy.ops.render.render(write_still=True)
