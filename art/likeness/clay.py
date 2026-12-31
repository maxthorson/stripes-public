"""blender -b -P clay.py -- mesh.npz cams.json out_prefix px views... : quick shaded clay at the photo cameras."""
import bpy,json,sys
import numpy as np
from mathutils import Matrix
src,cams,out,px,*views=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
z=np.load(src); me=bpy.data.meshes.new('m'); p=z['points'][:,[0,2,1]]*[.001,-.001,.001]
me.from_pydata(p.tolist(),[],z['faces'].tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.update()
o=bpy.data.objects.new('m',me); s.collection.objects.link(o)
m=bpy.data.materials.new('c'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.62,.55,.5,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.6; me.materials.append(m)
if 'color' in z:
    a=me.color_attributes.new('Pigment','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[z['color']**2.2,np.ones(len(p))].astype('f').ravel()); t=m.node_tree.nodes.new('ShaderNodeAttribute'); t.attribute_name='Pigment'; m.node_tree.links.new(t.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
for x in (-1,1):
    e=bpy.data.meshes.new('e'); import bmesh; b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=48,v_segments=32,radius=.0117); b.to_mesh(e); b.free()
    e.polygons.foreach_set('use_smooth',np.ones(len(e.polygons),bool)); k=bpy.data.objects.new('e',e); k.location=(x*.0214,-.0256,.001); s.collection.objects.link(k)
    n=bpy.data.materials.new('e'); n.use_nodes=True; n.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.05,.06,.02,1); n.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.1; e.materials.append(n)
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.36,.4,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
from mathutils import Vector
l=bpy.data.lights.new('k','AREA'); l.energy=3; l.size=.25; lo=bpy.data.objects.new('k',l); lo.location=(-.25,-.4,.4); lo.rotation_euler=(-Vector(lo.location)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(lo)
s.render.engine='CYCLES'; s.cycles.samples=12; s.cycles.use_denoising=True; s.render.film_transparent=True; s.render.resolution_x=s.render.resolution_y=int(px)
P=bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type='METAL'; P.get_devices(); [setattr(d,'use',d.type=='METAL') for d in P.devices]; s.cycles.device='GPU'
C=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',C); s.collection.objects.link(co); s.camera=co; C.clip_start=.002; C.sensor_width=36
cams=json.load(open(cams)); cams=cams.get('cams',cams)
for n in views:
    c=cams[n]; co.matrix_world=Matrix(c['matrix']); C.lens=c['lens']; C.shift_x,C.shift_y=c['shift']; s.render.filepath=f'{out}{n}.png'; bpy.ops.render.render(write_still=True)
