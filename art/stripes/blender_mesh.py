"""Create color-carrying meshes and hair curves in Blender."""
import bpy
import numpy as np


def xyz(points):
    return (points[...,[0,2,1]]*[.001,-.001,.001]).astype('f')


def linear(rgb):
    return np.column_stack([np.clip(rgb,0,1)**2.2,np.ones(len(rgb))]).astype('f')


def material(name,rough,spec=.3,hair=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    shader=nt.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Specular IOR Level'].default_value=spec
    if hair:
        shader.inputs['Sheen Weight'].default_value=.27
        shader.inputs['Sheen Roughness'].default_value=.55
    attr=nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='Pigment'
    attr.location=(-340,300)
    nt.links.new(attr.outputs['Color'],shader.inputs['Base Color'])
    if hair:
        # Fine coat fibres scatter light through the back of each strand.
        through=nt.nodes.new('ShaderNodeBsdfTranslucent')
        through.location=(0,440)
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.location=(330,300)
        mix.inputs[0].default_value=.21
        nt.links.new(attr.outputs['Color'],through.inputs['Color'])
        nt.links.new(shader.outputs[0],mix.inputs[1])
        nt.links.new(through.outputs[0],mix.inputs[2])
        output=nt.nodes.get('Material Output')
        output.location=(570,300)
        nt.links.new(mix.outputs[0],output.inputs['Surface'])
    return m


def attach(name,geo,mat):
    obj=bpy.data.objects.new(name,geo)
    bpy.context.scene.collection.objects.link(obj)
    geo.materials.append(mat)
    return obj


def mesh(name,pts,faces,rgb,mat):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(xyz(pts).tolist(),[],faces.tolist())
    geo.update()
    geo.polygons.foreach_set('use_smooth',np.ones(len(geo.polygons),bool))
    color=geo.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',linear(rgb).ravel())
    geo.color_attributes.active_color=color
    return attach(name,geo,mat)


def curves(name,paths,tint,width,mat):
    geo=bpy.data.hair_curves.new(name)
    n,k,_=paths.shape
    geo.add_curves([k]*n)
    geo.position_data.foreach_set('vector',xyz(paths).ravel())
    radius=geo.attributes.new('radius','FLOAT','POINT')
    radius.data.foreach_set('value',(.001*width[:,None]*np.linspace(1,.08,k)).astype('f').ravel())
    color=geo.attributes.new('Pigment','FLOAT_COLOR','POINT')
    rgba=linear(tint)
    samples=np.repeat(rgba[:,None,:],k,axis=1)
    samples[:,:,:3]*=np.linspace(.83,1.04,k)[None,:,None]
    color.data.foreach_set('color',samples.ravel())
    return attach(name,geo,mat)
