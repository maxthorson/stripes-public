"""blender -b -P art/motion/clay.py -- body.npz out_dir phases... [--view side|quarter|front]: quick grey check."""
import bpy,sys; from pathlib import Path
import numpy as np; from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; A=np.load(ROOT/'build/motion/walk.npz')['matrices']
def skin(p,W,m): B=(W@m.reshape(len(m),16)).reshape(-1,4,4); return np.einsum('nij,nj->ni',B[:,:3,:3],p)+B[:,:3,3]
a=sys.argv[sys.argv.index('--')+1:]; view=a[a.index('--view')+1] if '--view' in a else 'side'; z=np.load(a[0]); out=a[1]; ph=[x for x in a[2:] if x.replace('.','').isdigit() or x=='rest']
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; to=lambda p:np.c_[p[:,0],-p[:,1],p[:,2]].astype('f')/1000
me=bpy.data.meshes.new('b'); me.from_pydata(to(z['points']).tolist(),[],z['faces'].tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); o=bpy.data.objects.new('b',me); S.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=6)
c=bpy.data.cameras.new('c'); c.lens=70; co=bpy.data.objects.new('c',c); S.collection.objects.link(co); S.camera=co
loc,aim={'side':((-2.05,.02,.42),(0,.03,.17)),'quarter':((-1.1,-1.55,.62),(0,-.02,.17)),'front':((-.12,-1.9,.45),(0,0,.18)),'back':((-.95,1.6,.6),(0,.05,.17))}[view]; co.location=loc; co.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
S.render.engine='BLENDER_WORKBENCH'; S.display.shading.light='STUDIO'; S.display.shading.show_cavity=True; S.display.shading.show_shadows=True; S.display.shading.color_type='SINGLE'; S.display.shading.single_color=(.62,.6,.58); S.render.resolution_x,S.render.resolution_y=960,600
for p in ph:
    q=z['points'] if p=='rest' else skin(z['points'],z['weights'],A[int(round(float(p)*len(A)))%len(A)]); me.vertices.foreach_set('co',to(q).ravel()); me.update(); S.render.filepath=f'{out}/{view}_{p}.png'; bpy.ops.render.render(write_still=True)
