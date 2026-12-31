using UnrealBuildTool;

public class MeowAstraEditorTarget : TargetRules
{
    public MeowAstraEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("MeowAstra");
    }
}
