"""Editor commandlet: import Stripes' skinned body, coat and whiskers and lay
out the plain test floor. STRIPES_ONLY=level|fur|mesh|materials limits the work."""
import math,os
from pathlib import Path
import unreal as ue
ROOT=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parents[1]; SRC=ROOT/'build/ue'; AT='/Game/Stripes'
lib=ue.EditorAssetLibrary; tools=ue.AssetToolsHelpers.get_asset_tools(); mel=ue.MaterialEditingLibrary; P=ue.MaterialProperty; only=os.environ.get('STRIPES_ONLY','mesh,materials,fur,level').split(',')
lib.make_directory(AT)


def bring(name,ext,factory=None,options=None,src=SRC):
    t=ue.AssetImportTask(); t.filename=str(src/(name+ext)); t.destination_path=AT; t.destination_name=name; t.automated=True; t.replace_existing=True; t.save=True
    if factory: t.factory=factory
    if options: t.options=options
    tools.import_asset_tasks([t]); ue.log('STRIPES imported '+str(t.imported_object_paths)); return lib.load_asset(f'{AT}/{name}')


def material(name,**props):
    path=f'{AT}/{name}'
    if lib.does_asset_exist(path): m=lib.load_asset(path); mel.delete_all_material_expressions(m)
    else: m=tools.create_asset(name,AT,ue.Material,ue.MaterialFactoryNew())
    for k,v in props.items(): m.set_editor_property(k,v)
    return m


def node(m,kind,x=0,y=0,**v):
    e=mel.create_material_expression(m,getattr(ue,'MaterialExpression'+kind),x,y)
    for k,q in v.items(): e.set_editor_property(k,q)
    return e


def value(m,x,prop): assert mel.connect_material_property(node(m,'Constant',-200,0,r=x),'',prop)


def squared(m):
    c=node(m,'VertexColor',-700,0); s=node(m,'Multiply',-450,0); assert mel.connect_material_expressions(c,'',s,'A') and mel.connect_material_expressions(c,'',s,'B'); return c,s


if 'materials' in only:
    m=material('M_Skin',used_with_skeletal_mesh=True,two_sided=True); c,s=squared(m); assert mel.connect_material_property(s,'',P.MP_BASE_COLOR); e=node(m,'Multiply',-250,500,const_b=.16); mel.connect_material_expressions(s,'',e,'A'); assert mel.connect_material_property(e,'',P.MP_EMISSIVE_COLOR); l=node(m,'LinearInterpolate',-250,250,const_a=.72,const_b=.28); assert mel.connect_material_expressions(c,'A',l,'Alpha') and mel.connect_material_property(l,'',P.MP_ROUGHNESS); value(m,.35,P.MP_SPECULAR); lib.save_loaded_asset(m)
    m=material('M_Eye',used_with_skeletal_mesh=True,two_sided=True); c,s=squared(m); assert mel.connect_material_property(s,'',P.MP_BASE_COLOR); g=node(m,'Multiply',-250,0,const_b=2.2); mel.connect_material_expressions(s,'',g,'A'); assert mel.connect_material_property(g,'',P.MP_BASE_COLOR); e=node(m,'Multiply',-250,200,const_b=.16); mel.connect_material_expressions(s,'',e,'A'); assert mel.connect_material_property(e,'',P.MP_EMISSIVE_COLOR); value(m,.5,P.MP_ROUGHNESS); value(m,.2,P.MP_SPECULAR); lib.save_loaded_asset(m)
    m=material('M_Cornea',two_sided=True,used_with_skeletal_mesh=True,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); value(m,.0,P.MP_BASE_COLOR); value(m,.05,P.MP_ROUGHNESS); value(m,.7,P.MP_SPECULAR)
    # One small glint inside his pupil and a dim bluish sheen above it, as the room leaves in photos 44 and 48, keep his eyes alive. (The cornea is wound inside out.)
    n=node(m,'VertexNormalWS',-1100,300); t=node(m,'Transform',-900,300,transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_VIEW); mel.connect_material_expressions(n,'',t,'')
    w=node(m,'Constant3Vector',-900,450,constant=ue.LinearColor(.115,-.10,.9883,0)); d=node(m,'DotProduct',-700,300); assert mel.connect_material_expressions(t,'',d,'A') and mel.connect_material_expressions(w,'',d,'B')
    g=node(m,'SmoothStep',-500,300,const_min=.9955,const_max=.9995); assert mel.connect_material_expressions(d,'',g,'Value')
    a=node(m,'LinearInterpolate',-300,300,const_a=.06,const_b=.5); assert mel.connect_material_expressions(g,'',a,'Alpha') and mel.connect_material_property(a,'',P.MP_OPACITY)
    e=node(m,'Multiply',-300,500,const_b=.5); assert mel.connect_material_expressions(g,'',e,'A'); z=node(m,'SmoothStep',-500,700,const_min=.93,const_max=1.); assert mel.connect_material_expressions(d,'',z,'Value'); k=node(m,'Constant3Vector',-500,850,constant=ue.LinearColor(.030,.039,.047,0)); y=node(m,'Multiply',-300,700); assert mel.connect_material_expressions(z,'',y,'A') and mel.connect_material_expressions(k,'',y,'B'); j=node(m,'Add',-150,600); assert mel.connect_material_expressions(e,'',j,'A') and mel.connect_material_expressions(y,'',j,'B') and mel.connect_material_property(j,'',P.MP_EMISSIVE_COLOR); lib.save_loaded_asset(m)
    m=material('M_Fur',used_with_hair_strands=True); m.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_HAIR); h=node(m,'HairAttributes',-600,0); ue.log('STRIPES hair pins '+str(mel.get_material_expression_output_names(h) if hasattr(mel,'get_material_expression_output_names') else '?'))
    w=node(m,'Power',-300,0,const_exponent=float(os.environ.get('FUR_POWER',1.3))); assert mel.connect_material_expressions(h,'BaseColor',w,'Base') and mel.connect_material_property(w,'',P.MP_BASE_COLOR); value(m,.66,P.MP_ROUGHNESS); value(m,float(os.environ.get('FUR_SPEC',.02)),P.MP_SPECULAR); value(m,float(os.environ.get('FUR_BACK',.25)),P.MP_CUSTOM_DATA0); lib.save_loaded_asset(m)
    m=material('M_Whisker',used_with_hair_strands=True); m.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_HAIR); c=node(m,'HairAttributes',-400,0); assert mel.connect_material_property(c,'BaseColor',P.MP_BASE_COLOR); value(m,.7,P.MP_ROUGHNESS); value(m,.04,P.MP_SPECULAR); value(m,.1,P.MP_CUSTOM_DATA0); lib.save_loaded_asset(m)
    m=material('M_Floor'); assert mel.connect_material_property(node(m,'Constant3Vector',-400,0,constant=ue.LinearColor(.17,.148,.128,1)),'',P.MP_BASE_COLOR); value(m,.7,P.MP_ROUGHNESS); lib.save_loaded_asset(m)

if 'mesh' in only:
    o=ue.FbxImportUI(); o.automated_import_should_detect_type=False; o.mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH; o.import_mesh=True; o.import_as_skeletal=True; o.import_materials=False; o.import_textures=False; o.import_animations=False; o.create_physics_asset=False
    d=o.skeletal_mesh_import_data; d.set_editor_property('vertex_color_import_option',ue.VertexColorImportOption.REPLACE); d.set_editor_property('normal_import_method',ue.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS); d.set_editor_property('use_t0_as_ref_pose',False); d.set_editor_property('threshold_position',.00002); d.set_editor_property('preserve_smoothing_groups',False)
    bring('Cat','.fbx',ue.FbxFactory(),o); k=lib.load_asset(AT+'/Cat').get_editor_property('skeleton'); ue.log('STRIPES skeleton '+str(k)); assert k and ue.EditorLoadingAndSavingUtils.save_packages([k.get_outermost()],False)
mesh=lib.load_asset(AT+'/Cat'); assert isinstance(mesh,ue.SkeletalMesh),mesh
if 'mesh' in only or 'materials' in only:
    slots=[]
    for s in mesh.get_editor_property('materials'):
        n=str(s.get_editor_property('material_slot_name')); ue.log('STRIPES slot '+n); s.set_editor_property('material_interface',lib.load_asset(AT+'/M_'+n.split('_')[0])); slots.append(s)
    mesh.set_editor_property('materials',slots); lib.save_loaded_asset(mesh); b=mesh.get_bounds(); ue.log(f'STRIPES mesh bounds {b.origin} {b.box_extent}')

if 'mesh' in only: only.append('fur')
if 'fur' in only:
    for name,mat in (('CatFur','M_Fur'),('CatWhiskers','M_Whisker')):
        g=bring(name,'.abc',ue.HairStrandsFactory(),ue.GroomImportOptions()); assert isinstance(g,ue.GroomAsset)
        ue.StripesTools.dye(g,lib.load_asset(AT+'/'+mat),bool(int(os.environ.get('STEADY',0)))); lib.save_loaded_asset(g)
        path=f'{AT}/{name}_Binding'
        if lib.does_asset_exist(path): lib.delete_asset(path)
        b=ue.GroomLibrary.create_new_groom_binding_asset_with_path(path,g,mesh,100,None,0); ue.log('STRIPES binding '+str(b)); assert b; lib.save_loaded_asset(b)

if 'props' in only:         # the scratching post and the rocking chair; credits in art/props/README.md
    src=ROOT/'build/props'; tex={}
    for n in ('T_Post','T_PostRough','T_PostNormal','T_Wood','T_WoodNormal','T_CushionNormal'):
        t=tex[n]=bring(n,'.png',src=src); normal=n.endswith('Normal')
        t.set_editor_property('compression_settings',ue.TextureCompressionSettings.TC_NORMALMAP if normal else ue.TextureCompressionSettings.TC_MASKS if n.endswith('Rough') else ue.TextureCompressionSettings.TC_DEFAULT)
        t.set_editor_property('srgb',not normal and not n.endswith('Rough')); t.set_editor_property('flip_green_channel',normal); t.set_editor_property('max_texture_size',1024); lib.save_loaded_asset(t)
    def sample(m,n,out,prop,y):
        e=node(m,'TextureSample',-500,y,texture=tex[n],sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_NORMAL if n.endswith('Normal') else ue.MaterialSamplerType.SAMPLERTYPE_MASKS if n.endswith('Rough') else ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
        assert mel.connect_material_property(e,out,prop); return e
    m=material('M_Post'); sample(m,'T_Post','RGB',P.MP_BASE_COLOR,0); sample(m,'T_PostRough','G',P.MP_ROUGHNESS,300); sample(m,'T_PostNormal','RGB',P.MP_NORMAL,600); value(m,.25,P.MP_SPECULAR); lib.save_loaded_asset(m)
    m=material('M_Wood'); sample(m,'T_Wood','RGB',P.MP_BASE_COLOR,0); sample(m,'T_WoodNormal','RGB',P.MP_NORMAL,600); value(m,.42,P.MP_ROUGHNESS); value(m,.4,P.MP_SPECULAR); lib.save_loaded_asset(m)
    m=material('M_Slat'); assert mel.connect_material_property(node(m,'Constant3Vector',-400,0,constant=ue.LinearColor(.025,.019,.019,1)),'',P.MP_BASE_COLOR); value(m,.6,P.MP_ROUGHNESS); lib.save_loaded_asset(m)
    # Blue cloth: paler where it is seen edge on, as the nap of a cushion is.
    m=material('M_Cushion'); f=node(m,'Fresnel',-700,200,exponent=2.6,base_reflect_fraction=.0); a=node(m,'Constant3Vector',-700,0,constant=ue.LinearColor(.040,.105,.235,1)); b=node(m,'Constant3Vector',-700,100,constant=ue.LinearColor(.13,.23,.40,1)); l=node(m,'LinearInterpolate',-400,0)
    assert mel.connect_material_expressions(a,'',l,'A') and mel.connect_material_expressions(b,'',l,'B') and mel.connect_material_expressions(f,'',l,'Alpha') and mel.connect_material_property(l,'',P.MP_BASE_COLOR); sample(m,'T_CushionNormal','RGB',P.MP_NORMAL,600); value(m,.85,P.MP_ROUGHNESS); value(m,.12,P.MP_SPECULAR); lib.save_loaded_asset(m)
    for n in ('Post','Rocker'):
        o=ue.FbxImportUI(); o.automated_import_should_detect_type=False; o.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH; o.import_mesh=True; o.import_as_skeletal=False; o.import_materials=False; o.import_textures=False; d=o.static_mesh_import_data; d.set_editor_property('auto_generate_collision',False); d.set_editor_property('combine_meshes',True)
        k=bring(n,'.fbx',ue.FbxFactory(),o,src); assert isinstance(k,ue.StaticMesh)
        for i,s in enumerate(k.get_editor_property('static_materials')): c=str(s.get_editor_property('material_slot_name')); k.set_material(i,lib.load_asset(f'{AT}/M_{c}')); ue.log(f'STRIPES slot {n} {c}')
        lib.save_loaded_asset(k); b=k.get_bounds(); ue.log(f'STRIPES {n} bounds {b.origin} {b.box_extent}')

if 'level' in only:
    level=ue.get_editor_subsystem(ue.LevelEditorSubsystem); actors=ue.get_editor_subsystem(ue.EditorActorSubsystem); path=AT+'/Room'; V=ue.Vector; R=ue.Rotator
    if lib.does_asset_exist(path): assert level.load_level(path); [actors.destroy_actor(a) for a in actors.get_all_level_actors()]
    else: assert level.new_level(path)
    def spawn(cls,name,pos,rot=R()): a=actors.spawn_actor_from_class(cls,pos,rot); a.set_actor_label(name); return a
    def box(name,pos,size):
        a=spawn(ue.StaticMeshActor,name,pos); c=a.static_mesh_component; c.set_static_mesh(lib.load_asset('/Engine/BasicShapes/Cube')); a.set_actor_scale3d(size); c.set_material(0,lib.load_asset(AT+'/M_Floor')); return a
    box('Floor',V(0,0,-10),V(30,30,.2)); box('Ledge',V(260,140,14),V(1.6,1.0,.28))
    # Furniture. What he feels are plain boxes: his paws and the camera do not need every slat.
    def piece(name,at,yaw,solids):
        a=spawn(ue.StaticMeshActor,name,V(at[0],at[1],0),R(yaw=yaw)); c=a.static_mesh_component; c.set_static_mesh(lib.load_asset(f'{AT}/{name}')); c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION); a.set_editor_property('tags',[name])
        for i,(x,y,z,w,d,h) in enumerate(solids):      # middle and size, cm, in the piece's own axes
            t=math.radians(yaw); b=box(f'{name} solid {i}',V(at[0]+x*math.cos(t)-y*math.sin(t),at[1]+x*math.sin(t)+y*math.cos(t),z),V(w/100,d/100,h/100)); b.set_actor_rotation(R(yaw=yaw),False); b.set_actor_hidden_in_game(True); b.set_editor_property('tags',[f'{name} solid']); b.static_mesh_component.set_cast_shadow(False); b.static_mesh_component.set_collision_response_to_channel(ue.CollisionChannel.ECC_CAMERA,ue.CollisionResponseType.ECR_IGNORE)      # the camera looks past them
    piece('Post',(105,72),0,[(0,0,1.2,40,40,2.4),(0,0,29,8,8,56)])
    piece('Rocker',(170,-215),0,[(0,13,20.65,56,50,41.3),(0,-26,60,60,24,120),(-30.5,8,30,5,60,60),(30.5,8,30,5,60,60)])
    s=spawn(ue.DirectionalLight,'Window',V(0,0,300),R(roll=0,pitch=-38,yaw=-52)); c=s.get_component_by_class(ue.DirectionalLightComponent); c.set_mobility(ue.ComponentMobility.MOVABLE); c.set_intensity(3.6); c.set_editor_property('light_color',ue.Color(r=255,g=244,b=230,a=255)); c.set_editor_property('light_source_angle',6.); c.set_editor_property('dynamic_shadow_distance_movable_light',480.); c.set_editor_property('contact_shadow_length',.06); c.set_editor_property('contact_shadow_casting_intensity',1.)
    s=spawn(ue.DirectionalLight,'Glow',V(0,0,300),R(roll=0,pitch=-24,yaw=125)); c=s.get_component_by_class(ue.DirectionalLightComponent); c.set_mobility(ue.ComponentMobility.MOVABLE); c.set_intensity(1.15); c.set_editor_property('light_color',ue.Color(r=255,g=241,b=224,a=255)); c.set_editor_property('light_source_angle',10.); c.set_editor_property('shadow_amount',.5); c.set_editor_property('forward_shading_priority',0)
    # Soft light bounced off a room: shadowless, so nothing on him goes black. (A sky light has no effect in this build.)
    for name,rot,power,col in (('Ceiling',R(roll=0,pitch=-62,yaw=-150),.75,(253,249,248)),('Bounce',R(roll=0,pitch=14,yaw=30),.68,(255,242,228))):
        s=spawn(ue.DirectionalLight,name,V(0,0,300),rot); c=s.get_component_by_class(ue.DirectionalLightComponent); c.set_mobility(ue.ComponentMobility.MOVABLE); c.set_intensity(power); c.set_editor_property('light_color',ue.Color(r=col[0],g=col[1],b=col[2],a=255)); c.set_cast_shadows(False); c.set_editor_property('specular_scale',.2); c.set_editor_property('forward_shading_priority',0)
    f=spawn(ue.ExponentialHeightFog,'Backdrop',V(0,0,0)); c=f.get_component_by_class(ue.ExponentialHeightFogComponent); c.set_editor_property('fog_density',.25); c.set_editor_property('fog_height_falloff',.02); c.set_editor_property('start_distance',250.); c.set_editor_property('fog_inscattering_luminance',ue.LinearColor(.135,.118,.102,1))
    v=spawn(ue.PostProcessVolume,'Look',V(0,0,0)); v.set_editor_property('unbound',True); q=v.get_editor_property('settings')
    for k,x in dict(auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,auto_exposure_bias=.2,auto_exposure_apply_physical_camera_exposure=False,vignette_intensity=.25).items(): q.set_editor_property('override_'+k,True); q.set_editor_property(k,x)
    v.set_editor_property('settings',q); spawn(ue.PlayerStart,'Stripes starts',V(0,0,0))
    w=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(); w.get_world_settings().set_editor_property('default_game_mode',ue.load_class(None,'/Script/MeowAstra.MeowGame')); assert level.save_current_level()
ue.log('STRIPES_CAT_READY')
