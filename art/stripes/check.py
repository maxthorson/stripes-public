"""Reopen the actual output files in Blender, check content and scale."""
from pathlib import Path
import bpy
import numpy as np
from mathutils.kdtree import KDTree
out=Path(__file__).resolve().parents[2]/'build/ue'
objects=bpy.context.scene.objects
assert len(bpy.data.images)==0 or all(not i.filepath for i in bpy.data.images)
assert not bpy.data.libraries
sizes={k:len(objects[k].data.curves) for k in ('Groom','Whiskers')}
print('Native curves',sizes)
assert sizes['Groom']>550000 and sizes['Whiskers']==42
hair=objects['Groom'].data
paths=np.empty((sizes['Groom'],4,3),'f')
hair.position_data.foreach_get('vector',paths.ravel())
lengths=np.linalg.norm(np.diff(paths,axis=1),axis=2).sum(axis=1)*1000
median,p95=np.percentile(lengths,[50,95])
print('Head hair lengths in mm, median and p95',median,p95)
assert 5<median<8 and 9<p95<13
head=objects['Stripes']
key=head.data.shape_keys.key_blocks['Sleepy']
assert abs(key.value-.77)<1e-5
def positions(name):
    geo=objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    if name=='Groom':
        coords=np.empty((len(geo.points),3),'f')
        geo.position_data.foreach_get('vector',coords.ravel())
        return coords[::4].copy()
    coords=np.empty((len(geo.vertices),3),'f')
    geo.vertices.foreach_get('co',coords.ravel())
    return coords

features=['Stripes','Groom']+[name for name in objects.keys() if name.startswith('Rim')]
rest={name:positions(name) for name in features}
# Measure the sculpt independently of camera framing and flyaway hairs.
def width_at(z_mm):
    x,_,z=rest['Stripes'].T*1000
    return np.ptp(x[np.abs(z-z_mm)<.5])
cheeks,jaw,bib=[width_at(z) for z in (-10,-40,-80)]
print('Cheeks, jaw and lower bib widths in mm',cheeks,jaw,bib)
assert 113<cheeks<122 and 90<jaw<cheeks and 60<bib<jaw
x,d,z=(rest['Stripes']*[1000,-1000,1000]).T
# The photo overlays register to both eyes, so test spacing independently.
crown=z[np.abs(x)<1].max()
centers=[]
for side in ('Right','Left'):
    rim=rest['Rim'+side+'1'][:102,0]*1000
    center=(rim.min()+rim.max())/2
    globe=positions('Eye'+side)[:,0]*1000
    assert abs(center-(globe.min()+globe.max())/2)<.01
    assert 18.8<np.ptp(rim)<19.0
    centers.append(center)
print('Eye spacing, opening width and crown in mm',np.ptp(centers),np.ptp(rim),crown)
assert 43.5<np.ptp(centers)<43.7 and 34.5<crown<35
def pad_depth(offset):
    return d[(np.abs(np.abs(x)-offset)<1)&(np.abs(z+24)<.65)].max()
projection=pad_depth(10)-pad_depth(30)
nose=-positions('Nose')[:,1].min()*1000
print('Pad relief and nose depth in mm',projection,nose)
assert 4<projection<8 and 58<nose<61
# Sample the recessed part of the cleft, independent of paint and head tilt.
cleft=(z<-33)&(z>-43)&(d>45)&(d<50)
for side in (-1,1):
    seam=[np.median(z[cleft&(np.abs(x-side*i)<.75)]) for i in (0,4,12)]
    print('Mouth from center to corner in mm',side,seam)
    assert seam[0]>seam[1]>seam[2] and 3<seam[0]-seam[2]<6
    assert -36.5<seam[0]<-35
height=np.ptp(rest['Stripes'][:,2])
scene=bpy.context.scene
still={name:positions(name) for name in ('Nose','EyeLeft','EyeRight')}
travel={}
for frame in (31,35,40,47,54,61):
    scene.frame_set(frame)
    lids={name:positions(name) for name in features}
    for name,coords in still.items():
        np.testing.assert_allclose(positions(name),coords,atol=1e-7)
    for side in ('Left','Right'):
        # Compare the inner edges of the lid strips across the pupil.
        top=lids['Rim'+side+'1'][30:72,2]
        lower=lids['Rim'+side+'-1'][30:72,2]
        gap=(top-lower)*1000
        print(frame,side,'central aperture in mm',gap.min(),gap.max())
        if frame==40:
            np.testing.assert_allclose(lids['Rim'+side+'1'][:102],
                                       lids['Rim'+side+'-1'][:102],atol=1e-7)
        elif frame in (35,47):
            assert 2<gap.min() and gap.max()<8
        else:
            assert gap.min()>8
    for name,coords in lids.items():
        delta=coords-rest[name]
        if frame==40:
            values=delta[::3] if name=='Groom' else delta
            travel[name+'Preview' if name=='Groom' else name]=np.abs(values[:,1:]).max(axis=0)*100
            assert np.max(np.abs(delta))>.003
        elif frame in (31,54,61):
            assert np.max(np.abs(delta))<1e-7
scene.frame_set(1)
key.value=0
bpy.context.view_layer.update()
for name in features:
    delta=rest[name]-positions(name)
    print(name,'maximum eyelid travel',np.linalg.norm(delta,axis=1).max())
    assert np.linalg.norm(delta,axis=1).max()>.0001
for key,n in sizes.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.alembic_import(filepath=str(out/(key+'.abc')),as_background_job=False)
    found=0
    for ob in bpy.context.scene.objects:
        if ob.type=='CURVE':
            found+=len(ob.data.splines)
        if ob.type=='CURVES':
            found+=len(ob.data.curves)
    print('Alembic',key,found)
    assert found==n
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.fbx_import(filepath=str(out/'Stripes.fbx'))
objects=bpy.context.scene.objects
print('FBX objects',list(objects.keys()))
assert .15<height<.17
assert abs(objects['Stripes'].dimensions.z-height)<1e-5
for name,expected in travel.items():
    mesh=objects[name].data
    assert len(mesh.uv_layers)==2
    yz=np.empty((len(mesh.loops),2),'f')
    mesh.uv_layers[1].data.foreach_get('uv',yz.ravel())
    yz[:,1]=1-yz[:,1]
    np.testing.assert_allclose(np.abs(yz).max(axis=0),expected,atol=1e-5)
print('Blink and FBX lid travel passed')
for name in ('Stripes','GroomPreview','WhiskersPreview','Nose','EyeRight','EyeLeft'):
    assert len(objects[name].data.color_attributes)
assert len(objects['GroomPreview'].data.polygons)==4*((sizes['Groom']+2)//3)
coat=objects['GroomPreview'].data
assert coat.has_custom_normals
vectors=np.empty((len(coat.loops),3),'f')
coat.corner_normals.foreach_get('vector',vectors.ravel())
# FBX triangulation can reorder faces. Group loops by the six source vertices.
indices=np.empty(len(coat.loops),'i')
coat.loops.foreach_get('vertex_index',indices)
strand=indices//6
assert np.all(np.bincount(strand)==12)
normals=vectors[strand.argsort()].reshape(-1,12,3)
skin=objects['Stripes'].data
tree=KDTree(len(skin.vertices))
for v in skin.vertices:
    tree.insert(v.co,v.index)
tree.balance()
expected=np.array([skin.vertices[tree.find(p)[1]].normal for p in rest['Groom'][::3*101]])
alignment=np.sum(normals[::101]*expected[:,None,:],axis=2)
degrees=np.degrees(np.arccos(np.clip(alignment,-1,1)))
print('Ribbon vs skin normal angle in degrees, median and p95',np.percentile(degrees,[50,95]))
assert np.percentile(degrees,95)<3
assert objects['Nose'].dimensions.x<.02
print('Geometry and colour checks passed')
