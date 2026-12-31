"""Export the saved Blender study in centimetres. Real-time mesh plus editable groom."""
import bpy
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector
import subprocess
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parents[2]/'build/ue'
bpy.ops.object.select_all(action='DESELECT')
body='BodyCoat' in bpy.data.objects
bpy.context.scene.frame_set(1)
deps=bpy.context.evaluated_depsgraph_get()
# Capture the resting expression on the skin, lid margins and hairs alike.
def evaluated(name):
    return bpy.data.objects[name].evaluated_get(deps).data


def lid_positions():
    positions={}
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and ob.data.shape_keys:
            points=np.empty((len(ob.data.vertices),3),'f')
            evaluated(ob.name).vertices.foreach_get('co',points.ravel())
            positions[ob.name]=points
    groom=evaluated('Groom')
    points=np.empty((len(groom.points),3),'f')
    groom.position_data.foreach_get('vector',points.ravel())
    # Each third four-point strand becomes one six-vertex preview ribbon.
    positions['GroomPreview']=np.repeat(points[::12],6,axis=0)
    return positions


blink={}
if not body:
    rest=lid_positions()
    bpy.context.scene.frame_set(40)
    for name,closed in lid_positions().items():
        delta=closed-rest[name]
        assert np.max(np.abs(delta[:,0]))<1e-7
        blink[name]=delta[:,1:]*[-100,100]  # local Unreal Y,Z in cm
    bpy.context.scene.frame_set(1)

for name in (('BodyCoat',) if body else ('Groom','Whiskers')):
    obj=bpy.data.objects[name]
    geo=evaluated(name)
    n=len(geo.curves)
    k=len(geo.points)//n
    assert all(len(c.points)==k for c in geo.curves)
    points=np.empty((n*k,3),dtype='f')
    geo.position_data.foreach_get('vector',points.ravel())
    radius=np.empty(n*k,dtype='f')
    geo.attributes['radius'].data.foreach_get('value',radius)
    colors=np.empty((n*k,4),dtype='f')
    geo.attributes['Pigment'].data.foreach_get('color',colors.ravel())
    raw=out/(name+'.raw')
    with raw.open('wb') as f:
        np.array([n,k],dtype='i').tofile(f)
        (points*100).tofile(f)
        (radius*200).tofile(f)
        colors[:,:3].tofile(f)
    subprocess.run([out/'write-groom',raw,out/(name+'.abc')],check=True)
    raw.unlink()


def portrait_shading():
    """Sample short-range ambient occlusion on the resting sculpt in metres."""
    tree=BVHTree.FromObject(bpy.data.objects['Stripes'],deps)
    head=evaluated('Stripes')
    nearest=KDTree(len(head.vertices))
    normals=np.empty((len(head.vertices),3),'f')
    head.vertices.foreach_get('normal',normals.ravel())
    # Same spherical sample set at every vertex avoids grain across short hairs.
    i=np.arange(40)+.5
    z=1-2*i/len(i)
    r=np.sqrt(1-z*z)
    phi=i*np.pi*(3-np.sqrt(5))
    rays=[Vector(v) for v in zip(r*np.cos(phi),r*np.sin(phi),z)]
    access=np.ones(len(head.vertices),'f')
    for vertex in head.vertices:
        nearest.insert(vertex.co,vertex.index)
        normal=vertex.normal
        origin=vertex.co+normal*.0003
        occluded=0.
        for ray in rays:
            weight=ray.dot(normal)
            if weight<=0:
                continue
            distance=tree.ray_cast(origin,ray,.015)[3]
            if distance is not None:
                occluded+=weight*(1-distance/.015)
        access[vertex.index]-=occluded*4/len(rays)
    nearest.balance()
    # Restore a little form under the cheeks in the shadowless preview.
    shade=(.57+.43*np.clip(access,0,1))*(.94+.22*np.minimum(normals[:,2],0))
    print('Face accessibility',np.percentile(access,[1,50,99]))
    return nearest,normals,shade


def ribbons(name,step):
    """Tapered two-segment ribbons for a preview independent of strand support."""
    geo=evaluated(name)
    xyz=np.empty((len(geo.points),3),dtype='f')
    geo.position_data.foreach_get('vector',xyz.ravel())
    n=len(geo.curves)
    radii=np.empty(len(xyz),dtype='f')
    geo.attributes['radius'].data.foreach_get('value',radii)
    rgba=np.empty((len(xyz),4),dtype='f')
    geo.attributes['Pigment'].data.foreach_get('color',rgba.ravel())
    paths=xyz.reshape(n,-1,3)[::step]
    radius=radii.reshape(n,-1)[::step]
    colors=rgba.reshape(n,-1,4)[::step]
    if name!='Whiskers':
        paths,radius,colors=[v[:,[0,2,3]] for v in (paths,radius,colors)]
    axis=paths[:,-1]-paths[:,0]
    if name=='Groom':
        normal=paths[:,0].copy()
        normal[:,2]=np.maximum(normal[:,2],-.007)
        normal[:,1]+=.008
    elif name=='BodyCoat':
        # Approximate outwards vectors around the reclining torso.
        normal=paths[:,0].copy()
        normal-=np.array([.105,.095,-.071])
    else:
        normal=np.tile([0,-1,0],(n,1))
    side=np.cross(axis,normal)
    side/=np.maximum(1e-10,np.linalg.norm(side,axis=1)[:,None])
    offset=side[:,None,:]*radius[:,:,None]*(1.35 if name=='Whiskers' else 1.65)
    pos=np.stack([paths-offset,paths+offset],axis=2).reshape(-1,3)
    index=np.arange(len(pos)).reshape(len(paths),-1,2)[:,:-1,0].ravel()
    faces=np.stack([index,index+2,index+3,index+1],1)
    mesh=bpy.data.meshes.new(name+'Preview')
    mesh.from_pydata(pos.tolist(),[],faces.tolist())
    mesh.update()
    if name=='Groom':
        # Light the short coat along the cheek surface. Ribbons share the
        # root normal and lose some of the contact shade toward the tips.
        ids=np.fromiter((nearest.find(p)[1] for p in paths[:,0]),int,count=len(paths))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
        mesh.normals_split_custom_set_from_vertices(np.repeat(normals[ids],6,axis=0))
        colors=colors.copy()
        colors[:,:,:3]*=1-(1-shade[ids,None,None])*np.array([1.,.85,.65])[None,:,None]
    col=mesh.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
    col.data.foreach_set('color',np.repeat(colors.reshape(-1,4),2,axis=0).ravel())
    mesh.color_attributes.active_color=col
    ob=bpy.data.objects.new(name+'Preview',mesh)
    bpy.context.scene.collection.objects.link(ob)
    mesh.materials.append(geo.materials[0])


def motion_uv(mesh,coat):
    # One displacement per vertex in Unreal cm. A ribbon moves as a unit.
    # Unreal flips V on FBX import. The fourth component selects the tip pulse.
    data=bpy.data.objects['BodyCoat' if coat else 'Body'].data
    fields=[]
    for name in ('Breath','Tip'):
        values=data.attributes[name].data
        field=np.empty((len(values),3),'f')
        values.foreach_get('vector',field.ravel())
        fields.append(np.repeat(field[::5],6,axis=0) if coat else field)
    breath,tip=fields
    assert len(tip)==len(mesh.vertices)
    assert not np.any(np.any(tip,axis=1)&np.any(breath,axis=1))
    dx,dy,dz=((breath+tip)*[100,-100,100]).T
    idx=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',idx)
    for name,u,v in [('OffsetXY',dx,dy),('OffsetZTip',dz,np.any(tip,axis=1).astype('f'))]:
        layer=mesh.uv_layers.new(name=name,do_init=False)
        layer.data.foreach_set('uv',np.column_stack([u,1-v])[idx].astype('f').ravel())


if body:
    ribbons('BodyCoat',5)
else:
    nearest,normals,shade=portrait_shading()
    ribbons('Groom',3)
    ribbons('Whiskers',1)
for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and ob.library is None:
        if ob.data.shape_keys:
            ob.data=bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
            ob.modifiers.clear()
        mesh=ob.data
        # Give each face a local tangent basis, even on submillimetre hairs.
        # The shader samples pigment per vertex. This is not a texture atlas.
        uv=mesh.uv_layers.new(name='Tangent')
        size=np.empty(len(mesh.polygons),dtype='i')
        mesh.polygons.foreach_get('loop_total',size)
        if np.all(size==4):
            coords=np.tile([[0,0],[0,1],[1,1],[1,0]],(len(size),1))
        else:
            phase=2*np.pi*(np.arange(len(mesh.loops))-np.repeat(np.cumsum(size)-size,size))/np.repeat(size,size)
            coords=.5+.5*np.column_stack([np.cos(phase),np.sin(phase)])
        uv.data.foreach_set('uv',coords.astype('f').ravel())
        if body:
            motion_uv(mesh,ob.name=='BodyCoatPreview')
        elif ob.name in blink:
            indices=np.empty(len(mesh.loops),'i')
            mesh.loops.foreach_get('vertex_index',indices)
            yz=blink[ob.name][indices]
            yz[:,1]=1-yz[:,1]
            mesh.uv_layers.new(name='BlinkYZ').data.foreach_set('uv',yz.astype('f').ravel())
        if mesh.materials[0].name.startswith(('Tabby','Hair')):
            attr=mesh.color_attributes.active_color
            col=np.empty((len(attr.data),4),dtype='f')
            attr.data.foreach_get('color',col.ravel())
            if ob.name=='Stripes':
                col[:,:3]*=shade[:,None]
            col[:,:3]=np.maximum(0,col[:,:3])**1.28
            attr.data.foreach_set('color',col.ravel())
        ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(out/('Body.fbx' if body else 'Stripes.fbx')),use_selection=True,object_types={'MESH'},
    colors_type='SRGB',prioritize_active_color=True,bake_anim=False,
    axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',use_triangles=True)
