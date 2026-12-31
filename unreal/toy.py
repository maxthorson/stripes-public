"""Editor commandlet: import Stripes' toy, a stuffed core with shag. See art/stripes/toy.py and unreal/toy.sh."""
from pathlib import Path
import unreal as ue
ROOT=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parents[1]; SRC=ROOT/'build/ue'; AT='/Game/Stripes'
lib=ue.EditorAssetLibrary; tools=ue.AssetToolsHelpers.get_asset_tools(); mel=ue.MaterialEditingLibrary; P=ue.MaterialProperty
GLOW=.05
def bring(name,ext,factory,options):
    t=ue.AssetImportTask(); t.filename=str(SRC/('Toy'+ext)); t.destination_path=AT; t.destination_name=name; t.automated=True; t.replace_existing=True; t.save=True; t.factory=factory; t.options=options
    tools.import_asset_tasks([t]); ue.log('STRIPES imported '+str(t.imported_object_paths)); return lib.load_asset(f'{AT}/{name}')
def material(name,hair,pins):
    path=f'{AT}/{name}'
    if lib.does_asset_exist(path): m=lib.load_asset(path); mel.delete_all_material_expressions(m)
    else: m=tools.create_asset(name,AT,ue.Material,ue.MaterialFactoryNew())
    m.set_editor_property('used_with_hair_strands' if hair else 'used_with_skeletal_mesh',True)
    if hair:
        m.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_HAIR); h=mel.create_material_expression(m,ue.MaterialExpressionHairAttributes,-500,0); assert mel.connect_material_property(h,'BaseColor',P.MP_BASE_COLOR)
        # Pale fibres pass light on to each other: his shadow on the toy stays sage green instead of going black.
        glow=mel.create_material_expression(m,ue.MaterialExpressionMultiply,-250,350); glow.set_editor_property('const_b',GLOW); assert mel.connect_material_expressions(h,'BaseColor',glow,'A') and mel.connect_material_property(glow,'',P.MP_EMISSIVE_COLOR)
    for prop,x in pins.items():
        e=mel.create_material_expression(m,ue.MaterialExpressionConstant3Vector if isinstance(x,tuple) else ue.MaterialExpressionConstant,-250,200)
        if isinstance(x,tuple): e.set_editor_property('constant',ue.LinearColor(*x,1))
        else: e.set_editor_property('r',x)
        assert mel.connect_material_property(e,'',prop)
    lib.save_loaded_asset(m); return m
GREEN=(.04,.06,.047)
core=material('M_ToyCore',False,{P.MP_BASE_COLOR:GREEN,P.MP_EMISSIVE_COLOR:tuple(GLOW*x for x in GREEN),P.MP_ROUGHNESS:.95,P.MP_SPECULAR:.1})
shag=material('M_ToyShag',True,{P.MP_ROUGHNESS:.62,P.MP_SPECULAR:.06,P.MP_CUSTOM_DATA0:.3})
o=ue.FbxImportUI(); o.automated_import_should_detect_type=False; o.mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH; o.import_mesh=True; o.import_as_skeletal=True; o.import_materials=False; o.import_textures=False; o.import_animations=False; o.create_physics_asset=False
o.skeletal_mesh_import_data.set_editor_property('use_t0_as_ref_pose',False)
mesh=bring('Toy','.fbx',ue.FbxFactory(),o); assert isinstance(mesh,ue.SkeletalMesh),mesh
k=mesh.get_editor_property('skeleton'); assert k and ue.EditorLoadingAndSavingUtils.save_packages([k.get_outermost()],False)
slots=[]
for s in mesh.get_editor_property('materials'): s.set_editor_property('material_interface',core); slots.append(s)
mesh.set_editor_property('materials',slots); lib.save_loaded_asset(mesh); b=mesh.get_bounds(); ue.log(f'STRIPES toy bounds {b.origin} {b.box_extent}')
g=bring('ToyShag','.abc',ue.HairStrandsFactory(),ue.GroomImportOptions()); assert isinstance(g,ue.GroomAsset); ue.StripesTools.dye(g,shag,False); lib.save_loaded_asset(g)
path=AT+'/ToyShag_Binding'
if lib.does_asset_exist(path): lib.delete_asset(path)
b=ue.GroomLibrary.create_new_groom_binding_asset_with_path(path,g,mesh,100,None,0); assert b; lib.save_loaded_asset(b); ue.log('STRIPES_TOY_READY')
