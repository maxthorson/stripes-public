"""Animate a soft inhale and a single tip curl on the resting mesh and coat."""
import bpy
import numpy as np
from blender_mesh import xyz


def ramp(value):
    t=np.clip(value,0,1)
    return t*t*(3-2*t)


def offsets(p,split,basis):
    # Sample the same displacement field on the skin and at each hair root.
    x,y,l=(p@basis.T).T
    tail=np.arange(len(p))>=split
    w=ramp((y+126)/67)*np.exp(-((l-122)/90)**2)*ramp(l/54)*(~tail)
    sides=2.85*w*np.tanh(x/54)
    rise=2.4*w*ramp((y+95)/84)
    inhale=np.column_stack([sides,rise,-.7*w])
    curl=tail*ramp((216-l)/70)
    tip=np.column_stack([6*curl,4.2*curl**2,-10*curl])
    return xyz(inhale@basis), xyz(tip@basis)


def motion_group():
    group=bpy.data.node_groups.new('Resting movement','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    source=group.nodes.new('NodeGroupInput')
    sink=group.nodes.new('NodeGroupOutput')
    source.location=(-650,200)
    sink.location=(410,200)
    geometry=source.outputs[0]
    for i,(name,keys) in enumerate([
        ('Breath',[(1,0),(19,.96),(22,1),(48,.07),(57,0),(61,0)]),
        ('Tip',[(1,0),(32,0),(40,1),(46,.23),(51,.36),(59,0),(61,0)])
    ]):
        attr=group.nodes.new('GeometryNodeInputNamedAttribute')
        attr.data_type='FLOAT_VECTOR'
        attr.inputs['Name'].default_value=name
        attr.location=(-670,-50-285*i)
        scale=group.nodes.new('ShaderNodeVectorMath')
        scale.operation='SCALE'
        scale.location=(-410,-50-285*i)
        for frame,value in keys:
            scale.inputs['Scale'].default_value=value
            scale.inputs['Scale'].keyframe_insert('default_value',frame=frame)
        move=group.nodes.new('GeometryNodeSetPosition')
        move.location=(-120+250*i,190-130*i)
        group.links.new(geometry,move.inputs['Geometry'])
        group.links.new(attr.outputs['Attribute'],scale.inputs[0])
        group.links.new(scale.outputs[0],move.inputs['Offset'])
        geometry=move.outputs[0]
    group.links.new(geometry,sink.inputs[0])
    return group


def animate(scene,body,fur,mount,data):
    scene.frame_start=1
    scene.frame_end=60
    scene.render.fps=24
    group=motion_group()
    for obj,domain,p,n in [(body,'POINT',data['points'],int(data['torso'])),
                            (fur,'CURVE',data['strands'][:,0,:],int(data['coat']))]:
        for name,field in zip(('Breath','Tip'),offsets(p,n,data['basis'])):
            attr=obj.data.attributes.new(name,'FLOAT_VECTOR',domain)
            attr.data.foreach_set('vector',field.ravel())
        obj.modifiers.new('Quiet breathing','NODES').node_group=group
    rest=mount.location.copy()
    angles=mount.rotation_euler.copy()
    for frame,amplitude,turn in [(1,0,0),(22,1,0),(36,.46,.55),(42,.21,1),(56,0,.08),(61,0,0)]:
        mount.location.z=rest.z+.0015*amplitude
        mount.rotation_euler.x=angles.x-.013*amplitude
        mount.rotation_euler.z=angles.z+.042*turn
        mount.keyframe_insert('location',frame=frame)
        mount.keyframe_insert('rotation_euler',frame=frame)
    scene.frame_set(1)
