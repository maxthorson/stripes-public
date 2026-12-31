"""Unreal Editor Python commandlet for the Stripes portrait and resting body."""
from pathlib import Path
import unreal as ue

project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
exports=project.parents[1]/'build/ue'
assets=ue.EditorAssetLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
folder='/Game/Study'
assets.make_directory(folder)
V=ue.Vector
R=ue.Rotator


def load_mesh(name):
    path=folder+'/'+name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    task=ue.AssetImportTask()
    task.filename=str(exports/(name+'.fbx'))
    task.destination_path=folder
    task.destination_name=name
    task.automated=True
    task.save=True
    task.factory=ue.FbxFactory()
    opts=ue.FbxImportUI()
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
    opts.import_mesh=True
    opts.import_materials=False
    opts.import_textures=False
    opts.import_as_skeletal=False
    opt=opts.static_mesh_import_data
    opt.set_editor_property('combine_meshes',True)
    if name=='Stripes':
        # The exported short hairs share normals with the skin beneath them.
        opt.set_editor_property('normal_import_method',ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    opt.set_editor_property('vertex_color_import_option',ue.VertexColorImportOption.REPLACE)
    opt.set_editor_property('generate_lightmap_u_vs',False)
    opt.set_editor_property('auto_generate_collision',False)
    opt.set_editor_property('remove_degenerates',False)
    task.options=opts
    tools.import_asset_tasks([task])
    ue.log('Stripes assets '+str(task.imported_object_paths))
    loaded=[o for o in task.get_objects() if isinstance(o,ue.StaticMesh)]
    assert len(loaded)==1, 'Expected one assembled portrait'
    return loaded[0]


def motion_nodes(mat):
    lib=ue.MaterialEditingLibrary
    def node(kind,x,y,**values):
        expr=lib.create_material_expression(mat,getattr(ue,'MaterialExpression'+kind),x,y)
        for key,value in values.items():
            expr.set_editor_property(key,value)
        return expr
    def wire(src,dst,pin=''):
        assert lib.connect_material_expressions(src,'',dst,pin), str(dst)+' '+pin
        return dst
    return node,wire


def slow_blink(mat):
    # The same head appears in two poses. Transform the local lid travel
    # through the actor's orientation before applying world displacement.
    node,wire=motion_nodes(mat)
    yz=node('TextureCoordinate',-1480,550,coordinate_index=1)
    local=wire(node('Constant',-1480,410,r=0.),node('AppendVector',-1260,440),'A')
    wire(yz,local,'B')
    world=wire(local,node('Transform',-1020,440,
        transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
        transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD))
    # Frames 31–39 close. Hold to 41, then slowly open through 54.
    t=wire(node('Time',-2380,900),node('Multiply',-2190,900,const_b=.4),'A')
    phase=wire(t,node('Frac',-1980,900))
    tick=wire(phase,node('Multiply',-1790,900,const_b=60.),'A')
    ramps=[]
    for y,start,speed in [(840,30.,.125),(1120,53.,-1./13)]:
        d=wire(tick,node('Subtract',-1550,y,const_b=start),'A')
        ramps.append(wire(d,node('Multiply',-1330,y,const_b=speed),'A'))
    ramp=wire(ramps[0],node('Min',-1100,900),'A')
    wire(ramps[1],ramp,'B')
    x=wire(ramp,node('Saturate',-910,900))
    sq=wire(x,node('Multiply',-700,820),'A')
    wire(x,sq,'B')
    twice=wire(x,node('Multiply',-700,1090,const_b=-2.),'A')
    factor=wire(twice,node('Add',-490,1090,const_b=3.),'A')
    amount=wire(sq,node('Multiply',-300,840),'A')
    wire(factor,amount,'B')
    offset=wire(world,node('Multiply',-100,500),'A')
    wire(amount,offset,'B')
    assert ue.MaterialEditingLibrary.connect_material_property(offset,'',ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)


def resting_motion(mat):
    # UV1.xy and UV2.x are world-space centimetres at the original Loaf
    # transform. UV2.y separates the tail from the slower chest movement.
    lib=ue.MaterialEditingLibrary
    node,wire=motion_nodes(mat)
    xy=node('TextureCoordinate',-1460,440,coordinate_index=1)
    zt=node('TextureCoordinate',-1460,640,coordinate_index=2)
    z=wire(zt,node('ComponentMask',-1200,590,r=True,g=False,b=False,a=False))
    tip=wire(zt,node('ComponentMask',-1200,775,r=False,g=True,b=False,a=False))
    travel=wire(xy,node('AppendVector',-940,480),'A')
    wire(z,travel,'B')
    time=node('Time',-2020,1120)
    # Short shoulder rise, then a quieter pause and a delayed tip curl.
    waves=[]
    for row,delay,power in [(1000,0.,1.15),(1260,.75,10.)]:
        phase=wire(time,node('Subtract',-1810,row,const_b=delay),'A')
        wave=wire(phase,node('Cosine',-1620,row,period=2.5))
        half=wire(wave,node('Multiply',-1420,row,const_b=-.5),'A')
        positive=wire(half,node('Add',-1210,row,const_b=.5),'A')
        waves.append(wire(positive,node('Power',-990,row,const_exponent=power),'Base'))
    amount=wire(tip,node('LinearInterpolate',-740,820),'Alpha')
    wire(waves[0],amount,'A')
    wire(waves[1],amount,'B')
    offset=wire(travel,node('Multiply',-480,530),'A')
    wire(amount,offset,'B')
    assert lib.connect_material_property(offset,'',ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)


def pigment(name,roughness,moving=False):
    path=folder+'/'+name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    mat=tools.create_asset(name,folder,ue.Material,ue.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    lib=ue.MaterialEditingLibrary
    color=lib.create_material_expression(mat,ue.MaterialExpressionVertexColor,-460,-150)
    # FBX vertex colors need a darker midtone response under the portrait lights.
    tone=lib.create_material_expression(mat,ue.MaterialExpressionPower,-295,-210)
    tone.set_editor_property('const_exponent',1.7)
    lib.connect_material_expressions(color,'',tone,'Base')
    spec=lib.create_material_expression(mat,ue.MaterialExpressionConstant,-280,245)
    spec.set_editor_property('r',{'M_Cornea':.48,'M_NasalLeather':.28}.get(name,.065))
    lib.connect_material_property(spec,'',ue.MaterialProperty.MP_SPECULAR)
    value=lib.create_material_expression(mat,ue.MaterialExpressionConstant,-280,140)
    value.set_editor_property('r',roughness)
    lib.connect_material_property(tone,'',ue.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(value,'',ue.MaterialProperty.MP_ROUGHNESS)
    if name=='M_Hair':
        # Both faces of a thin ribbon must keep the outward coat normal.
        # Cancel Unreal's automatic normal inversion on the back face.
        node,wire=motion_nodes(mat)
        sign=node('TwoSidedSign',-900,220)
        up=node('Constant3Vector',-900,340,constant=ue.LinearColor(0,0,1,1))
        normal=wire(up,node('Multiply',-640,300),'A')
        wire(sign,normal,'B')
        assert lib.connect_material_property(normal,'',ue.MaterialProperty.MP_NORMAL)
    # A little fill so the neck and far cheek remain visible without scenery.
    ambient=lib.create_material_expression(mat,ue.MaterialExpressionMultiply,-180,-170)
    ambient.set_editor_property('const_b',.13)
    lib.connect_material_expressions(tone,'',ambient,'A')
    lib.connect_material_property(ambient,'',ue.MaterialProperty.MP_EMISSIVE_COLOR)
    if moving:
        resting_motion(mat)
    elif name in ('M_LidMargin','M_Tabby_undercoat','M_Hair'):
        slow_blink(mat)
    assets.save_loaded_asset(mat)
    return mat


def prepare(name):
    model=load_mesh(name)
    slots=model.get_editor_property('static_materials')
    bounds=model.get_bounds()
    ue.log(name+' bounds '+str(bounds.origin)+' '+str(bounds.box_extent))
    assert 6<bounds.box_extent.z<14
    for i,slot in enumerate(slots):
        n=str(slot.material_slot_name)
        ue.log(name+' material '+n)
        rough={'Cornea':.115,'NasalLeather':.43,'LidMargin':.38,'Hair':.61}.get(n,.79)
        moving=name=='Body'
        prefix='M_Rest_' if moving else 'M_'
        model.set_material(i,pigment(prefix+n.replace(' ','_'),rough,moving))
    assets.save_loaded_asset(model)
    return model


model=prepare('Stripes')
body=prepare('Body')
level=ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
for study in ('Portrait','Loaf'):
    path=folder+'/'+study
    if not assets.does_asset_exist(path):
        assert level.new_level(path)
        def spawn(cls,name,pos,rot=R()):
            ob=actors.spawn_actor_from_class(cls,pos,rot)
            ob.set_actor_label(name)
            return ob
        head=spawn(ue.StaticMeshActor,'Stripes',V(0,0,0))
        head.static_mesh_component.set_static_mesh(model)
        head.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        if study=='Loaf':
            # Reflect Blender's Y axis and convert metres to centimetres.
            head.set_actor_location_and_rotation(V(-1.0,1.9,-2.9),R(roll=-14.90,pitch=5.44,yaw=-20.05),False,True)
            head.set_actor_scale3d(V(1.08,1.08,1.08))
            torso=spawn(ue.StaticMeshActor,'Resting body',V(0,0,0))
            torso.static_mesh_component.set_static_mesh(body)
            torso.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        for name,pos,power,tint in [
                ('Window',V(-28,36,32),1.85,ue.Color(255,238,217,255)),
                ('Fill',V(34,33,9),.68,ue.Color(208,227,255,255)),
                ('Rim',V(16,-29,20),1.45,ue.Color(255,230,202,255))]:
            ob=spawn(ue.DirectionalLight,name,pos,ue.MathLibrary.find_look_at_rotation(pos,V(0,0,0)))
            light=ob.get_component_by_class(ue.DirectionalLightComponent)
            light.set_mobility(ue.ComponentMobility.MOVABLE)
            light.set_intensity(power)
            light.set_cast_shadows(False)
            light.set_editor_property('light_color',tint)
            light.set_editor_property('light_source_angle',8)
            ue.log(name+' illuminance '+str(light.get_editor_property('intensity')))
        pos,target=(V(43.4,85,54.2),V(10.5,-7.5,-5.7)) if study=='Loaf' else (V(0,44,3),V(0,0,-.5))
        rot=ue.MathLibrary.find_look_at_rotation(pos,target)
        cam=spawn(ue.CameraActor,'PortraitCamera',pos,rot)
        cam.set_editor_property('auto_activate_for_player',ue.AutoReceiveInput.PLAYER0)
        cam.camera_component.set_editor_property('field_of_view',30 if study=='Loaf' else 43)
        cam.camera_component.set_editor_property('constrain_aspect_ratio',False)
        spawn(ue.PlayerStart,'View',V(0,80,0),rot)
        ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(pos,rot)
        assert level.save_current_level()
    else:
        assert level.load_level(path)
    assert any(o.get_actor_label()=='Stripes' for o in actors.get_all_level_actors())
    ue.log('STRIPES_STUDY_READY '+study)
