"""blender -b scene.blend -P shoot.py -- cams.json out_prefix pixels samples [views...]"""
import bpy,json,sys
from mathutils import Matrix,Vector
cams,out,px,samples,*views=sys.argv[sys.argv.index('--')+1:]
cams=json.load(open(cams)); cams=cams.get('cams',cams); s=bpy.context.scene
data=bpy.data.cameras.new('Photo'); cam=bpy.data.objects.new('Photo',data); s.collection.objects.link(cam); s.camera=cam
data.clip_start=.002; data.sensor_width=36; data.sensor_fit='HORIZONTAL'
s.render.resolution_x=s.render.resolution_y=int(px); s.render.resolution_percentage=100; s.cycles.samples=int(samples)
s.render.film_transparent=True; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
p=bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type=='METAL'
    s.cycles.device='GPU'
except Exception as e: print('CPU',e)
for n in views or cams:
    c=cams[n]; cam.matrix_world=Matrix(c['matrix']); data.lens=c['lens']; data.shift_x,data.shift_y=c['shift']
    for name,value in c.get('keys',{}).items():
        for ob in bpy.data.objects:
            k=getattr(ob.data,'shape_keys',None)
            if k and name in k.key_blocks: k.key_blocks[name].value=value
    # He looks at whoever holds the camera, as far as the lids allow.
    for ob in bpy.data.objects:
        if 'side' in ob and ob.name.startswith('Eye'):
            aim=(cam.matrix_world.translation-ob.location).normalized(); aim=aim.lerp(Vector((.12*ob['side'],-1,.06)),c.get('away',.35)).normalized()
            ob.rotation_quaternion=aim.to_track_quat('-Y','Z')
    s.render.filepath=f'{out}{n}.png'; bpy.ops.render.render(write_still=True)
