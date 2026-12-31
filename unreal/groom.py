"""Import curve masters as separate editable Unreal groom assets."""
from pathlib import Path
import unreal as ue

project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
exports=project.parents[1]/'build/ue'
for name in ('Whiskers','Groom','BodyCoat'):
    target='/Game/Study/'+name
    lib=ue.EditorAssetLibrary
    if not lib.does_asset_exist(target):
        task=ue.AssetImportTask()
        task.filename=str(exports/(name+'.abc'))
        task.destination_name=name
        task.destination_path='/Game/Study'
        task.automated=True
        task.factory=ue.HairStrandsFactory()
        task.options=ue.GroomImportOptions()
        task.save=True
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        ue.log(name+' import '+str(task.imported_object_paths))
    groom=lib.load_asset(target)
    assert isinstance(groom,ue.GroomAsset),name
    ue.log('STRIPES_CURVES_READY '+groom.get_path_name())
