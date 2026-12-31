"""Assemble the resting model using a relative link to the portrait."""
import bpy
from mathutils import Vector
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).parent))
from blender_mesh import mesh, curves, material

out=Path(__file__).resolve().parents[2]/'build/ue'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
data=np.load(out/'loaf.npz')
body=mesh('Body',data['points'],data['faces'],data['tint'],material('Tabby undercoat',.78,.19))
fur=curves('BodyCoat',data['strands'],data['colors'],data['radii'],material('Hair',.61,.23,True))
with bpy.data.libraries.load(str(out/'Stripes.blend'),link=True) as (available,loaded):
    loaded.objects=[n for n in available.objects if n not in ('Camera','Window','Fill','Edge')]
head=bpy.data.collections.new('Portrait')
for obj in loaded.objects:
    head.objects.link(obj)
mount=bpy.data.objects.new('Resting head',None)
mount.instance_type='COLLECTION'
mount.instance_collection=head
mount.location=(-.010,-.019,-.029)
mount.scale=(1.08,)*3
mount.rotation_euler=(-.26,-.095,.35)
scene.collection.objects.link(mount)
from breath import animate
animate(scene,body,fur,mount,data)
scene.render.engine='CYCLES'
scene.cycles.samples=18
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.diffuse_bounces=2
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.resolution_x=1280
scene.render.resolution_y=850
scene.render.resolution_percentage=100
scene.render.image_settings.color_mode='RGB'
scene.world=bpy.data.worlds.new('Portrait grey')
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=(.16,.205,.229,1)
sky.inputs[1].default_value=.74


def point(obj,loc,target):
    obj.location=loc
    obj.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()


center=(.105,.075,-.057)
for name,loc,size,power,tint in [
        ('Window',(-.29,-.46,.40),.32,4.9,(1,.90,.81)),
        ('Fill',(.47,-.38,.13),.22,1.8,(.88,.92,1)),
        ('Edge',(.36,.49,.41),.37,6.9,(1,.9,.78))]:
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=power
    lamp.shape='DISK'
    lamp.size=size
    lamp.color=tint
    obj=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    point(obj,loc,center)
cam=bpy.data.cameras.new('Loaf camera')
cam.lens=73
cam.clip_start=.002
camera=bpy.data.objects.new('Camera',cam)
scene.collection.objects.link(camera)
scene.camera=camera
views={'loaf':(.434,-.85,.542),'rear':(.996,.715,.545),'low':(.68,-.83,.095)}
point(camera,views['loaf'],center)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='VERTEX'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Loaf.blend'),compress=True,relative_remap=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Loaf.blend'),compress=True)
for view in sys.argv[sys.argv.index('--')+1:]:
    point(camera,views[view],center)
    scene.render.filepath=str(out/(view+'.png'))
    bpy.ops.render.render(write_still=True)
