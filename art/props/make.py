"""Blender: the found scratching post and rocking chair made ready for the game."""
import bpy,sys,math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
src,tex,out=sys.argv[sys.argv.index('--')+1:][:3]
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); M=[o for o in bpy.data.objects if o.type=='MESH']
    for o in M: W=o.matrix_world.copy(); o.parent=None; o.data.transform(W); o.matrix_world=Matrix()
    return M
def write(M,name,rename):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active=M[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=name
    for m in o.data.materials: m.name=rename[m.name]
    [bpy.data.objects.remove(x) for x in list(bpy.data.objects) if x!=o]
    bpy.ops.export_scene.fbx(filepath=f'{out}/{name}.fbx',use_selection=False,object_types={'MESH'},mesh_smooth_type='FACE',path_mode='STRIP',axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_space_transform=True); print(name,len(o.data.polygons),[m.name for m in o.data.materials],[round(x,3) for x in o.dimensions])
def pic(a): i=bpy.data.images.load(f'{tex}/{a}'); p=np.array(i.pixels[:],'f').reshape(i.size[1],i.size[0],4); return p
def save(p,n): i=bpy.data.images.new(n,p.shape[1],p.shape[0]); i.pixels=p.ravel().tolist(); i.filepath_raw=f'{out}/{n}.png'; i.file_format='PNG'; i.save()
M=load(f'{src}/post/post.glb'); lo=min(v.co.z for o in M for v in o.data.vertices)
for o in M: o.data.transform(Matrix.Translation((0,0,-lo)))
write(M,'Post',{'CatPost':'Post'}); [save(pic(f'post_Image_{i}.png'),n) for i,n in enumerate(('T_Post','T_PostRough','T_PostNormal'))]
M=load(f'{src}/poang/poang.glb'); K=.605
for o in M: o.data.transform(Matrix.Diagonal((K,K,K,1)))
cush=[o for o in M if o.data.materials[0].name=='Material_2']
def top(ys,xs=(0,)):
    T=[]
    for o in cush: T.append(BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices for p in o.data.polygons]))
    return np.array([[max([h[0].z for t in T if (h:=t.ray_cast(Vector((x,y,3)),Vector((0,0,-1))))[0]] or [-9]) for x in xs] for y in ys])
ys=np.arange(-.47,.47,.02); z=top(ys)[:,0]; print(np.c_[ys,z].round(3).tolist())
seat=(z>-1)&(ys>-.37)&(ys<-.02); a,b=np.polyfit(ys[seat],z[seat],1); print('seat slope',math.degrees(math.atan(a)))
R=Matrix.Rotation(-math.atan(a)+math.radians(-1.5),4,'X')
for o in M: o.data.transform(R)
lo=min(v.co.z for o in M for v in o.data.vertices)
for o in M: o.data.transform(Matrix.Translation((0,0,-lo)))
xs=np.arange(-.36,.37,.06); ys=np.arange(-.56,.62,.04); Z=top(ys,xs); print('x',xs.round(2).tolist()); [print(round(float(y),2),(100*r).round(1).tolist()) for y,r in zip(ys,Z)]
for o in M:
    v=np.array([v.co for v in o.data.vertices]); print(o.data.materials[0].name,v.min(0).round(3),v.max(0).round(3))
fr=[o for o in M if o.data.materials[0].name=='Material_1'][0]; v=np.array([v.co for v in fr.data.vertices]); s=v[abs(v[:,0])>.24]
for y in np.arange(-.5,.5,.08): q=s[abs(s[:,1]-y)<.04][:,2]; print('side frame y %.2f'%y,'top %.3f'%q.max() if len(q) else '')
for o in M:
    if len(o.data.polygons)>30000:
        d=o.modifiers.new('d','DECIMATE'); d.ratio=.4; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d')
write(M,'Rocker',{'default':'Slat','Material_1':'Wood','Material_2':'Cushion'})
save(pic('poang_Image_0.png'),'T_Wood'); save(pic('poang_Image_2.png'),'T_WoodNormal'); save(pic('poang_Image_8.png'),'T_CushionNormal')
