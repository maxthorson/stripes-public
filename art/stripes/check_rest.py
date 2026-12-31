"""Check the saved linked study, evaluated movement and static interchange files."""
from pathlib import Path
import bpy
import numpy as np

out=Path(__file__).resolve().parents[2]/'build/ue'
scene=bpy.context.scene
assert [lib.filepath for lib in bpy.data.libraries]==['//Stripes.blend']
assert all(not im.filepath for im in bpy.data.images)
mount=scene.objects['Resting head']
assert 'Stripes' in mount.instance_collection.objects
body=scene.objects['Body']
fur=scene.objects['BodyCoat']
n=len(fur.data.curves)
assert n>500000 and len(fur.data.points)==4*n


def sample(frame):
    scene.frame_set(frame)
    deps=bpy.context.evaluated_depsgraph_get()
    portrait=mount.instance_collection.objects
    for side in ('Left','Right'):
        def margin(top):
            rim=portrait['Rim'+side+str(top)].evaluated_get(deps)
            return rim.data.vertices[51].co.z
        gap=margin(1)-margin(-1)
        if frame==40:
            assert abs(gap)<1e-7
        else:
            assert gap>.009
    mesh=np.empty((len(body.data.vertices),3),'f')
    roots=np.empty((n,4,3),'f')
    body.evaluated_get(deps).data.vertices.foreach_get('co',mesh.ravel())
    fur.evaluated_get(deps).data.position_data.foreach_get('vector',roots.ravel())
    return mesh,roots[:,0].copy(),np.array(mount.matrix_world)


base=sample(1)
# Undo the resting pose's yaw and isolate the closed body from the tail.
with np.load(out/'loaf.npz') as source:
    p=base[0][:int(source['torso'])]
    x,y,l=(p[:,[0,2,1]]*[1000,1000,-1000] @ source['basis'].T).T
    widths=[np.ptp(x[np.abs(l-s)<1]) for s in (80,160,215,275)]
    print('Shoulder, belly, hip and rear widths in mm',widths)
    assert 175<widths[0]<205 and 215<min(widths[1:3])<=max(widths[1:3])<240
    assert 185<widths[3]<widths[2]-10
feet=base[0][:,2]<-.137
assert feet.sum()>200
inhale_cm={}
for frame,lower,upper in ((22,.002,.004),(40,.010,.014),(61,0,.000001)):
    current=sample(frame)
    mesh,roots,head=[a-b for a,b in zip(current,base)]
    for difference in mesh,roots:
        d=np.linalg.norm(difference,axis=1).max()
        print(frame,'maximum travel in mm',d*1000)
        assert lower<=d<=upper
    if frame==22:
        assert np.abs(mesh[feet]).max()<1e-6
        for obj,difference in ((body,mesh),(fur,roots)):
            offset=np.empty_like(difference)
            obj.data.attributes['Breath'].data.foreach_get('vector',offset.ravel())
            np.testing.assert_allclose(difference,offset,atol=1e-7)
            # The exporter samples every fifth strand for the mesh preview.
            exported=offset[::5] if obj==fur else offset
            inhale_cm[obj.name]=100*np.linalg.norm(exported,axis=1).max()
    assert (np.abs(head).max()>1e-6)==(frame!=61)
print('Motion checks passed',len(body.data.vertices),'vertices',n,'body hairs')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.alembic_import(filepath=str(out/'BodyCoat.abc'),as_background_job=False)
assert sum(len(o.data.splines if o.type=='CURVE' else o.data.curves)
           for o in bpy.context.scene.objects if o.type in ('CURVES','CURVE'))==n
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.fbx_import(filepath=str(out/'Body.fbx'))
objects=bpy.context.scene.objects
for name in ('Body','BodyCoatPreview'):
    assert objects[name].data.color_attributes and objects[name].data.uv_layers
    geo=objects[name].data
    assert len(geo.uv_layers)==3
    pairs=[]
    for layer in list(geo.uv_layers)[1:]:
        uv=np.empty((len(geo.loops),2),'f')
        layer.data.foreach_get('uv',uv.ravel())
        uv[:,1]=1-uv[:,1]
        pairs.append(uv)
    delta=np.column_stack(pairs)
    assert np.all(np.isin(delta[:,3],[0,1]))
    length=np.linalg.norm(delta[:,:3],axis=1)
    np.testing.assert_allclose(length[delta[:,3]==0].max(),
                               inhale_cm[name.removesuffix('Preview')],atol=1e-5)
    assert 1.23<length[delta[:,3]==1].max()<1.25
assert .15<objects['Body'].dimensions.z<.18
assert len(objects['BodyCoatPreview'].data.polygons)==4*((n+4)//5)
print('Body FBX and Alembic reimport passed')
