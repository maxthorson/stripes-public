#include "Stripes.h"

#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
    constexpr float Ahead = 25.5f;          // His nose path passes the farthest a front paw lands.
    constexpr float Snout = 6.3f;           // His head reaches this much farther, and a ball there holds his face.
    constexpr float Grain = .5f;            // Trail spacing, cm.
    constexpr float TrotUp = 240;           // Room to get up to a trot and down from it again.
    constexpr float Tightest = 1.f / 24.f;  // Sharpest bend his back allows while walking.
    constexpr float Amble = 27.f;
    constexpr float RunUp = 540.f;          // Room to reach a run, keep it up for a few strides and come to rest again.
    const TCHAR* Limb[Paws][3] = {{TEXT("upperarm_l"), TEXT("forearm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("forearm_r"), TEXT("hand_r")}, {TEXT("thigh_l"), TEXT("shin_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("shin_r"), TEXT("foot_r")}};
    const TCHAR* Tip[Paws] = {TEXT("fingers_l"), TEXT("fingers_r"), TEXT("toes_l"), TEXT("toes_r")};
    FVector2D Dir(float Heading) { return FVector2D(FMath::Cos(Heading), FMath::Sin(Heading)); }
    FTransform Placed(const FVector2D& Place, float Z, float Heading) { return FTransform(FRotator(0, FMath::RadiansToDegrees(Heading) - 90, 0), FVector(Place, Z)); }
    float Smooth(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
}

struct FStripesProxy : FAnimInstanceProxy
{
    explicit FStripesProxy(UAnimInstance* Owner) : FAnimInstanceProxy(Owner) {}
    TArray<FTransform> Pose;

    virtual void PreUpdate(UAnimInstance* Owner, float Seconds) override
    {
        FAnimInstanceProxy::PreUpdate(Owner, Seconds);
        Pose = CastChecked<UStripesAnim>(Owner)->Pose;
    }

    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
        for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
        {
            const int32 At = Bones.MakeMeshPoseIndex(Bone).GetInt();
            if (!Pose.IsValidIndex(At)) continue;
            const FCompactPoseBoneIndex Up = Output.Pose.GetParentBoneIndex(Bone);
            Output.Pose[Bone] = Up == INDEX_NONE ? Pose[At] : Pose[At].GetRelativeTransform(Pose[Bones.MakeMeshPoseIndex(Up).GetInt()]);
        }
        return true;
    }
};

FAnimInstanceProxy* UStripesAnim::CreateAnimInstanceProxy() { return new FStripesProxy(this); }

AMeowGame::AMeowGame() { DefaultPawnClass = AStripes::StaticClass(); HUDClass = AStripesHelp::StaticClass(); }

AStripes::AStripes()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
    Body->SetupAttachment(RootComponent);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetAnimInstanceClass(UStripesAnim::StaticClass());
    Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Body->SetBoundsScale(1.6f);
    Fur = CreateDefaultSubobject<UGroomComponent>(TEXT("Fur"));
    Fur->SetupAttachment(Body);
    Whiskers = CreateDefaultSubobject<UGroomComponent>(TEXT("Whiskers"));
    Whiskers->SetupAttachment(Body);
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(RootComponent);
    Camera->SetUsingAbsoluteLocation(true);
    Camera->SetUsingAbsoluteRotation(true);
    Camera->SetFieldOfView(48);
    Camera->bConstrainAspectRatio = false;
}

void AStripes::BeginPlay()
{
    Super::BeginPlay();
    USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Stripes/Cat.Cat"));
    if (!Mesh) { UE_LOG(LogTemp, Error, TEXT("STRIPES missing his mesh")); SetActorTickEnabled(false); return; }
    Body->SetSkeletalMesh(Mesh);
    Body->SetAnimInstanceClass(UStripesAnim::StaticClass());
    auto Dress = [](UGroomComponent* Hair, const TCHAR* Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Stripes/%s.%s"), Name, Name), Bound = FString::Printf(TEXT("/Game/Stripes/%s_Binding.%s_Binding"), Name, Name);
        Hair->SetGroomAsset(LoadObject<UGroomAsset>(nullptr, *Path), LoadObject<UGroomBindingAsset>(nullptr, *Bound));
    };
    const TCHAR* Line = FCommandLine::Get();
    if (!FParse::Param(Line, TEXT("Bare"))) { Dress(Fur, TEXT("CatFur")); Dress(Whiskers, TEXT("CatWhiskers")); }

    const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
    TArray<FName> Names;
    int32 Head = INDEX_NONE;
    for (int32 i = 0; i < Skeleton.GetNum(); ++i)
    {
        const int32 Up = Skeleton.GetParentIndex(i);
        Names.Add(Skeleton.GetBoneName(i));
        Parents.Add(Up);
        RestLocal.Add(Skeleton.GetRefBonePose()[i]);
        Rest.Add(Up < 0 ? RestLocal[i] : RestLocal[i] * Rest[Up]);
        Index.Add(Names[i], i);
        if (Names[i] == TEXT("head")) Head = i;
        // His face bends with his head, so his ears and eyes never shear on a curve.
        const bool bLimb = Up >= 0 && (Names[Pivot[Up]].ToString().StartsWith(TEXT("thigh")) || Names[Pivot[Up]].ToString().StartsWith(TEXT("blade")));
        Pivot.Add((Head != INDEX_NONE && Up >= 0 && (Up == Head || Pivot[Up] == Head)) || bLimb ? int32(Pivot[Up]) : i);
    }
    Library.Load(Names);
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips) if (Clip->Travels() && !Clip->Has(TEXT("stalk")) && !Clip->Has(TEXT("back"))) Gaits.Add(Clip.Get());
    // walk_b, walk_c, run_b and so on are the same gait taken a little differently.
    for (int32 i = Gaits.Num() - 1; i >= 0; --i)
    {
        FString Name = Gaits[i]->Name.ToString(), Letter;
        if (!Name.Split(TEXT("_"), &Name, &Letter) || Letter.Len() != 1 || !Library.Find(FName(*Name))) continue;
        Strides.FindOrAdd(FName(*Name)).Add(Gaits[i]); Gaits.RemoveAt(i);
    }
    for (const auto& Each : Strides) UE_LOG(LogTemp, Display, TEXT("STRIPES has %d ways to take a stride of his %s"), Each.Value.Num() + 1, *Each.Key.ToString());
    Gaits.Sort([](const FStripesClip& A, const FStripesClip& B) { return A.Pace() < B.Pace(); });
    if (Gaits.IsEmpty()) { UE_LOG(LogTemp, Error, TEXT("STRIPES has no walk")); SetActorTickEnabled(false); return; }

    int32 Seed;
    if (FParse::Value(Line, TEXT("-Seed="), Seed)) Dice().Initialize(Seed); else Dice().Initialize(int32(FPlatformTime::Cycles()));
    FVector Start = GetActorLocation();
    FString Place;
    // -At=x,y,z,yaw stands him somewhere else for a test.
    if (FParse::Value(Line, TEXT("-At="), Place, false))
    {
        TArray<FString> V; Place.ParseIntoArray(V, TEXT(","));
        if (V.Num() == 4) { Start = FVector(FCString::Atof(*V[0]), FCString::Atof(*V[1]), FCString::Atof(*V[2])); Facing = FMath::DegreesToRadians(FCString::Atof(*V[3])); }
    }
    else Facing = FMath::DegreesToRadians(GetActorRotation().Yaw);
    Spot = Start;
    Survey();
    StandClear();
    Yaw = FMath::RadiansToDegrees(Facing) + 40;
    Straight = 1; bPath = false;
    Relay();
    Straight = 1; bPath = false;
    Joints = RestLocal;
    Loosen();
    Seams.Init(Soft::FSeam(), Rest.Num()); Former = Joints;
    Stand();
    bBlend = false;
    Focus = Spot + FVector(0, 0, 21);
    Fetch();

    // -Keys="from,until,W/2,3,LeftMouseButton,head,lumbar1" presses real keys, and points at or strokes along his joints.
    FString Pressed;
    if (FParse::Value(Line, TEXT("-Keys="), Pressed, false))
    {
        TArray<FString> Each; Pressed.ParseIntoArray(Each, TEXT("/"));
        for (const FString& One : Each) { TArray<FString> V; One.ParseIntoArray(V, TEXT(",")); if (V.Num() > 2) Taps.Add({FCString::Atof(*V[0]), FCString::Atof(*V[1]), V[2], V.Num() > 3 ? V[3] : FString(), V.Num() > 4 ? V[4] : FString()}); }
    }
    // -Drive="seconds,forward,right,hurry[,word]/..." moves him without a player.
    FString Script;
    if (FParse::Value(Line, TEXT("-Drive="), Script, false))
    {
        TArray<FString> Parts; Script.ParseIntoArray(Parts, TEXT("/"));
        float Until = 0;
        for (const FString& Part : Parts)
        {
            TArray<FString> V; Part.ParseIntoArray(V, TEXT(","));
            if (V.Num() < 4) continue;
            const float From = Until; Until += FCString::Atof(*V[0]);
            Orders.Add({From, Until, FVector2D(FCString::Atof(*V[1]), FCString::Atof(*V[2])), FCString::Atoi(*V[3]) != 0, V.Num() > 4 ? V[4] : FString()});
        }
        bAlone = FParse::Param(Line, TEXT("Alone")); bScripted = true;
    }
    Rehearse();
    FParse::Value(Line, TEXT("-ViewYaw="), Yaw);
    FParse::Value(Line, TEXT("-ViewPitch="), Pitch);
    FParse::Value(Line, TEXT("-ViewDistance="), Distance);
    Began = FPlatformTime::Seconds();
    if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
    {
        Player->bShowMouseCursor = true;
        FInputModeGameAndUI Mode; Mode.SetHideCursorDuringCapture(false); Player->SetInputMode(Mode);
    }
}

/** One key press, or one word of a test script. */
void AStripes::Press(const FString& Word)
{
    Alone = 0; Wander = 0;
    FString Kind, Name;
    if (Word.Split(TEXT(":"), &Kind, &Name)) { const int32 Joint = Bone(*Name); if (Joint == INDEX_NONE) Refuse(Word, TEXT("no such place on him")); else Touch(Joint, Kind == TEXT("pet")); return; }
    if (Word == TEXT("toy")) { Go(false); return; }
    if (Word == TEXT("post")) { Sharpen(false); return; }
    if (Word == TEXT("help")) { bHelp = !bHelp; return; }
    if (Word == TEXT("reset"))
    {
        const FTransform Home = GetWorld()->GetFirstPlayerController() && GetWorld()->GetFirstPlayerController()->StartSpot.IsValid() ? GetWorld()->GetFirstPlayerController()->StartSpot->GetActorTransform() : FTransform::Identity;
        Spot = FVector(FVector2D(Home.GetLocation()), 0); Facing = FMath::DegreesToRadians(Home.Rotator().Yaw);
        Want = FWant(); Crossing = FCrossing(); Hunt = FHunt(); ToyIn = nullptr; if (Toy) { Toy->Destroy(); Toy = nullptr; } Fetch(); Speed = 0; Rounds = 0; bBraking = false; Other = nullptr; Fit = 1; FaceUp = 0; Shift = FVector2D::ZeroVector; ShiftTurn = 0; ShiftFrom = 0; ShiftTo = 1; Follow.bOn = Arm.bOn = false; Swing = 0; Backing = 0; bDone = false;
        StandClear();
        Relay(); bPath = false; Straight = 1; Stand();
        for (FPaw& Paw : Feet) Paw = FPaw();
        for (FFoothold& Hold : Holds) Hold = FFoothold();
        bLeaning = false; Lean = LeanRate = FVector::ZeroVector; Drop = 0;
        for (Soft::FSeam& Seam : Seams) Seam = Soft::FSeam();
        bBlend = false; Before.Reset(); Last.Reset();
        return;
    }
    if (Word == TEXT("jump"))
    {
        // Only where there is something to jump onto or off. Near enough he goes at once; already on his way and half a second off, as soon as he can reach. Nothing is kept for later.
        FCrossing Way;
        if (CanLeap(Way)) { Spring(Way); return; }
        const float H = Crossing.Clip ? Crossing.Heading : bPath ? Nose.Heading : Facing;
        if (Posture == TEXT("stand") && FindCrossing(FVector2D(Spot) + Dir(H) * 15, H, Take.Num() ? 400 : 110, true, Way) && Way.Clip->Name.ToString().Contains(TEXT("jump")) && (Take.Num() || ((Way.Mark - FVector2D(Spot)) | Dir(Way.Heading)) - Leaps < Speed * .5f)) { Crossing = Way; Crossing.bJump = true; Want = FWant(); UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f will %s"), Clock, *Way.Clip->Name.ToString()); return; }
        Refuse(Word, Posture == TEXT("stand") ? TEXT("nothing here to jump onto or off") : TEXT("he is not on his feet"));
        return;
    }
    // Calls and blinks play over whatever he is doing. A yawn is a whole movement if he has one from here.
    if (Word == TEXT("meow") || Word == TEXT("hiss") || Word == TEXT("trill") || Word == TEXT("chatter") || Word == TEXT("yawn"))
    {
        const FStripesClip* Best = nullptr;
        for (const FStripesClip* Clip : Library.All(*Word)) if (!Clip->bLoop && (!Best || (Clip->From == Posture) > (Best->From == Posture) || ((Clip->From == Posture) == (Best->From == Posture) && Clip->Used < Best->Used))) Best = Clip;
        if (Best && !Best->Has(TEXT("face")) && Best->From == Posture && !Walking() && Wish.IsZero()) { Wants(false, Word); if (Best->Events.IsEmpty()) Say(FName(*Word)); return; }
        if (Best) { Face = Best; FaceAt = 0; Best->Used = Clock; }
        else NodTo = 13, NextLook = .9f;
        if (!Best || Best->Events.IsEmpty()) Say(FName(*Word));
        return;
    }
    Wants(false, Word);
}

void AStripes::Tap(APlayerController* Player)
{
    for (FTap& One : Taps)
    {
        const bool bNow = Clock >= One.From && Clock < One.Until;
        const int32 A = Bone(*One.Start), B = One.End.IsEmpty() ? A : Bone(*One.End);
        if (Clock > One.From - .1f && Clock < One.Until && A >= 0 && B >= 0 && Last.Num())
        {
            const float T = FMath::Clamp((Clock - One.From) / FMath::Max(One.Until - One.From, .01f), 0.f, 1.f);
            bPointer = Player->ProjectWorldLocationToScreen(FMath::Lerp(Last[A], Last[B], T), Pointer);
        }
        if (bNow == One.bDown) continue;
        One.bDown = bNow;
        UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f key %s %s"), Clock, *One.Key, bNow ? TEXT("down") : TEXT("up"));
        Player->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(*One.Key), bNow ? IE_Pressed : IE_Released, bNow ? 1.f : 0.f));
    }
}

void AStripes::ReadPlayer(float Seconds)
{
    if (Taps.Num()) if (APlayerController* Player = Cast<APlayerController>(GetController())) Tap(Player);
    FVector2D Move = FVector2D::ZeroVector;
    bHurry = false;
    if (Take.Num()) Direct(Move);
    else if (Orders.Num())
    {
        for (FOrder& Order : Orders)
            if (Clock >= Order.From && Clock < Order.Until)
            {
                Move = Order.Move; bHurry = Order.bHurry;
                if (!Order.bDone && !Order.Word.IsEmpty()) { Order.bDone = true; Press(Order.Word); }
            }
    }
    else if (const APlayerController* Player = Cast<APlayerController>(GetController()))
    {
        auto Held = [Player](const FKey& A, const FKey& B) { return float(Player->IsInputKeyDown(A) || Player->IsInputKeyDown(B)); };
        Move.X = Held(EKeys::W, EKeys::Up) - Held(EKeys::S, EKeys::Down) + Player->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
        Move.Y = Held(EKeys::D, EKeys::Right) - Held(EKeys::A, EKeys::Left) + Player->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
        bHurry = Held(EKeys::LeftShift, EKeys::RightShift) > 0 || Player->IsInputKeyDown(EKeys::Gamepad_RightTrigger);
        static const TPair<FKey, const TCHAR*> Keys[] = {
            {EKeys::SpaceBar, TEXT("jump")}, {EKeys::Q, TEXT("sit")}, {EKeys::Z, TEXT("loaf")}, {EKeys::L, TEXT("lie")}, {EKeys::N, TEXT("sleep")}, {EKeys::G, TEXT("wash")}, {EKeys::T, TEXT("stretch")},
            {EKeys::F, TEXT("roll")}, {EKeys::V, TEXT("poke")}, {EKeys::J, TEXT("toy")}, {EKeys::K, TEXT("post")}, {EKeys::P, TEXT("pounce")}, {EKeys::Gamepad_LeftTrigger, TEXT("pounce")}, {EKeys::C, TEXT("crouch")}, {EKeys::LeftControl, TEXT("crouch")}, {EKeys::M, TEXT("meow")}, {EKeys::E, TEXT("meow")}, {EKeys::B, TEXT("trill")}, {EKeys::X, TEXT("hiss")}, {EKeys::Y, TEXT("yawn")}, {EKeys::H, TEXT("help")}, {EKeys::R, TEXT("reset")},
            {EKeys::Gamepad_FaceButton_Bottom, TEXT("jump")}, {EKeys::Gamepad_FaceButton_Right, TEXT("sit")}, {EKeys::Gamepad_FaceButton_Left, TEXT("wash")}, {EKeys::Gamepad_FaceButton_Top, TEXT("meow")}, {EKeys::Gamepad_LeftShoulder, TEXT("loaf")}, {EKeys::Gamepad_RightShoulder, TEXT("stretch")},
            {EKeys::Gamepad_DPad_Down, TEXT("lie")}, {EKeys::Gamepad_DPad_Up, TEXT("poke")}, {EKeys::Gamepad_DPad_Left, TEXT("roll")}, {EKeys::Gamepad_DPad_Right, TEXT("sleep")}, {EKeys::Gamepad_RightThumbstick, TEXT("pet:head")}, {EKeys::Gamepad_Special_Right, TEXT("help")}, {EKeys::Gamepad_Special_Left, TEXT("reset")}};
        for (const auto& Key : Keys) if (Player->WasInputKeyJustPressed(Key.Key)) Press(Key.Value);
        ReadMouse(Player, Seconds);
    }
    Pitch = FMath::Clamp(Pitch, -60.f, 4.f);
    if (Move.SizeSquared() < .04f) { Wish = bOnward ? Dir(Facing) : FVector2D::ZeroVector; return; }
    bOnward = false;
    Wish = Move.GetSafeNormal().GetRotated(Orders.Num() || Take.Num() ? 0.f : Yaw);
    Alone = 0; Wander = 0;
}

/** Drag anywhere to look around, click or stroke him to touch him. */
void AStripes::ReadMouse(const APlayerController* Player, float Seconds)
{
    Yaw += Player->GetInputAnalogKeyState(EKeys::Gamepad_RightX) * 130 * Seconds;
    Pitch += Player->GetInputAnalogKeyState(EKeys::Gamepad_RightY) * 80 * Seconds;
    if (Player->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Distance *= .9f;
    if (Player->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Distance *= 1.1f;
    Distance = FMath::Clamp(Distance, 45.f, 240.f);
    float X, Y; int32 Wide, High;
    if (bPointer) { X = Pointer.X; Y = Pointer.Y; }
    else if (!Player->GetMousePosition(X, Y)) return;
    Player->GetViewportSize(Wide, High);
    const FVector2D Here(X, Y), By = (Here - Cursor) / FMath::Max(High, 1);
    Cursor = Here;
    FVector From, Way;
    const bool bRay = Player->DeprojectScreenPositionToWorld(X, Y, From, Way);
    const bool bLeft = Player->IsInputKeyDown(EKeys::LeftMouseButton), bRight = Player->IsInputKeyDown(EKeys::RightMouseButton);
    if (Player->WasInputKeyJustPressed(EKeys::LeftMouseButton) && bRay)
    {
        const int32 On_ = Under(From, Way);
        // Whether this is a poke or the start of a stroke shows once the hand moves or lets go.
        bStroking = On_ != INDEX_NONE; bDragging = !bStroking; Petting = 0; Poking = On_;
        return;
    }
    if (bStroking && bLeft && bRay)
    {
        // Moving the hand along him strokes him instead of poking.
        if ((Petting += By.Size()) > .06f) { Petting = 0; Poking = INDEX_NONE; const int32 On_ = Under(From, Way); if (On_ != INDEX_NONE) Touch(On_, true); }
    }
    else if (bRight || (bDragging && bLeft)) { Yaw += By.X * 190; Pitch -= By.Y * 120; }
    if (!bLeft) { if (bStroking && Poking != INDEX_NONE) Touch(Poking, false); Poking = INDEX_NONE; bStroking = bDragging = false; }
}

/** How far a path is open: nothing in the way and floor all along it. */
float AStripes::Clear(const FVector2D& From, float Heading, float Reach, bool bFace) const
{
    FHitResult Hit;
    FCollisionQueryParams Query(NAME_None, false, this);
    const FVector2D Way = Dir(Heading), Side(-Way.Y, Way.X);
    const FVector A(From, Spot.Z + 15);
    float Open = GetWorld()->SweepSingleByChannel(Hit, A, A + FVector(Way, 0) * Reach, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(9), Query) ? Hit.Distance : Reach;
    const FVector B(From + Way * Snout, Spot.Z + 29);
    if (bFace && GetWorld()->SweepSingleByChannel(Hit, B, B + FVector(Way, 0) * Reach, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(6), Query)) Open = FMath::Min(Open, float(Hit.Distance));
    for (float D = 2; D < Open; D += 5) for (const float S : {-6.f, 6.f}) if (Ground(From + Way * D + Side * S) < Spot.Z - 3) return FMath::Max(0.f, D - 4);
    return Open;
}

float AStripes::Ground(const FVector2D& Place) const { return Uneven.Shut(Place) ? -1e4f : Floor(Place); }

float AStripes::Floor(const FVector2D& Place) const
{
    FHitResult Hit;
    FCollisionQueryParams Query(NAME_None, false, this);
    return GetWorld()->LineTraceSingleByChannel(Hit, FVector(Place, Spot.Z + 90), FVector(Place, Spot.Z - 500), ECC_WorldStatic, Query) ? Hit.ImpactPoint.Z : -1e4f;
}

/** How deep a ball is inside something that stands on his floor. */
float AStripes::Into(const FVector& Place, float Round) const
{
    float Deep = 0;
    for (int32 i = 0; i < 17; ++i)
    {
        const float R = i ? (i < 9 ? 1.f : .7f) * Round : 0, A = i * PI / 4 + (i < 9 ? 0 : PI / 8);
        const float Top = Ground(FVector2D(Place) + Dir(A) * R), Low = Place.Z - FMath::Sqrt(FMath::Max(0.f, Round * Round - R * R));
        if (Top > Spot.Z + 3) Deep = FMath::Max(Deep, Top - Low);
    }
    return Deep;
}

float AStripes::Free(float Curve, float Far, float Round, float Wide) const
{
    FCollisionQueryParams Query(NAME_None, false, this);
    FVector2D Place = Nose.Place; float Heading = Nose.Heading, Now_ = Bend;
    constexpr float D = 4;
    auto Open = [&](const FVector2D& P, float H, float Out)
    {
        const FVector2D Side(-FMath::Sin(H), FMath::Cos(H));
        return Ground(P + Side * Out) >= Spot.Z - 3 && Ground(P - Side * Out) >= Spot.Z - 3;
    };
    // The faster he goes, the wider the berth he gives an edge. Already nearer than that, he must not get nearer still.
    float Berth = FMath::Clamp(Speed * .1f, 6.f, Wide);
    while (Berth > 0 && !Open(Place, Heading, Berth)) Berth -= 2;
    float Off = 0; bool bOver = Berth <= 0 && !Open(Place, Heading, 0);
    Berth = FMath::Max(Berth, 0.f);
    auto Faces = [&](const FVector2D& P, float H) { return GetWorld()->OverlapAnyTestByChannel(FVector(P + Dir(H) * Snout, Spot.Z + 29), FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(6), Query); };
    // Room for his flanks and the coat on them, which are far wider than his chest. Already nearer than that, he must not get nearer still.
    auto Sides = [&](const FVector2D& P, float Much) { return GetWorld()->OverlapAnyTestByChannel(FVector(P, Spot.Z + 15), FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(Much), Query); };
    float Girth = 13.5f; while (Girth > 9 && Sides(Place, Girth)) Girth -= .75f;
    bool bNear = Faces(Place, Heading);     // Already too close with his face, he may turn it away.
    for (float Along_ = 0; Along_ < Far; Along_ += D)
    {
        if (FMath::Abs(Heading - Nose.Heading) >= Round) Curve = 0;
        Now_ += (Curve - Now_) * (1 - FMath::Exp(-D / 7));
        Heading += Now_ * D; Place += Dir(Heading) * D;
        if (Sides(Place, Girth)) return bOver ? 0 : Along_;
        const bool bHits = Faces(Place, Heading);
        if (bHits && (!bNear || Along_ > 16)) return bOver || bNear ? 0 : Along_;
        bNear &= bHits;
        if (Open(Place, Heading, Berth)) { bOver = false; continue; }
        // His nose is out over the drop: the way that brings it back soonest is the best there is.
        if (!bOver || (Off += D) > 60) return Off > 0 ? 0 : Along_;
    }
    return Off > 0 ? FMath::Max(1.f, 32 - Off * .5f) : Far;
}

float AStripes::Choose(float Curve, float Far, float& Room, float Round, float Pace, float Wide) const
{
    const float Sharp = FMath::Min(Tightest, 260 / FMath::Max(FMath::Square(FMath::Max(Speed, Pace)), 1.f));     // The faster he goes, the wider he turns.
    Room = Free(Curve, Far, Round, Wide);
    if (Room >= Far) return Curve;
    float Best = Curve, Score = Room, Most = Room;
    for (const float K : {-1.f, -.5f, 0.f, .5f, 1.f})
    {
        const float C = K * Sharp, F = Free(C, Far, 100, Wide);
        // Prefer the way he means to go, and the side he is already turning to.
        const float S = Room > 0 ? F - 9 * FMath::Abs(C - Curve) / Sharp + (Turned * K > 0 ? 8 : 0) : F;
        if (S > Score) { Score = S; Best = C; Most = F; }
    }
    Room = Most;
    return Best;
}

/** Before anyone sees him: he is never put down with his face in something. */
void AStripes::StandClear()
{
    const FVector Start = Spot;
    for (float Back = 0; Back <= 40; Back += 1)
    {
        Spot = Start - FVector(Dir(Facing), 0) * Back;
        if (Into(FVector(FVector2D(Spot) + Dir(Facing) * (Ahead + Snout), Spot.Z + 29), 6) <= 0 && Ground(FVector2D(Spot) - Dir(Facing) * 15) > Spot.Z - 3) return;
    }
    Spot = Start;
}

/** He has stopped before a ledge: cross it from here, wherever along its edge that is. */
void AStripes::LineUp()
{
    const FVector2D Way = Dir(Crossing.Heading);
    FCrossing Fresh;
    if (FindCrossing(FVector2D(Spot) + Way * 15, Crossing.Heading, 80, Crossing.bJump, Fresh))
    {
        Fresh.bJump = Crossing.bJump; Fresh.bLined = true;
        const float Gap = (Fresh.Mark - FVector2D(Spot)) | Way;
        Crossing = Fresh;
        if (Gap >= (Fresh.Rise > 0 ? -TooNear : -13)) return;     // His face would be in it: he steps back, as a shuffle that far would be a slide.
        if (Clear(FVector2D(Spot) - Dir(Facing) * 14, Facing + PI, 14 - Gap, false) >= 12 - Gap) { Relay(); Begin(Gaits[0], Match(Gaits[0])); Backing = -Gap; Crossing.bLined = false; return; }
    }
    Refuse(Crossing.Clip->Name.ToString(), TEXT("does not fit from where he stopped"));
    Crossing = FCrossing(); NextTry = Clock + 1; NextLedge = Clock + 8;
}

float AStripes::Match(const FStripesClip* Gait) const
{
    float Best = 0, Least = 1e9f;
    for (int32 i = 0; i < 48; ++i)
    {
        const float T = i / 48.f; float Sum = 0;
        for (int32 p = 0; p < Paws; ++p)
        {
            const FVector Goal = Gait->Paw(p, T) - FVector(0, Gait->Stride * T, 0), Is = GetActorTransform().InverseTransformPosition(Feet[p].Out);
            const bool bHolds = Gait->Holds(p, T);
            Sum += FVector::DistSquared(Goal, Is) * (bHolds ? 1.f : .6f);
            // A paw on its way through the air should not be stopped dead, nor a planted one be snatched up.
            if (Speed > 0 && bHolds == !Feet[p].bLocked) Sum += bHolds ? 80 : 25;
        }
        if (Sum < Least) { Least = Sum; Best = T; }
    }
    return Best;
}

/** With no room before or behind him, the smallest turn on the spot that gives him some. */
/** The floor for his tail. Past an edge it falls away steeply but not at once, so that the tail hangs over it and slides back up as he leaves. */
float AStripes::Slope(const FVector2D& Place) const
{
    // On uneven ground his tail is worked out before he is tilted to it, so the ground is tilted the other way.
    if (Uneven.Near(Place, 0)) return Spot.Z + Bump(Place, Lean.Z) - Tilted(Place);
    const float Low = Ground(Place), Top = Spot.Z;
    if (Low > Top - 3) return Low;
    const FVector2D In = (FVector2D(Spot) - Place).GetSafeNormal();
    for (float D = 1; D <= 18; D += 1) if (Ground(Place + In * D) > Top - 3) return FMath::Max(Low, Top - 1.5f * D);
    return Low;
}

bool AStripes::FindSwing(float Towards, float& Out, FVector2D& Over, bool bAnyFloor) const
{
    FCollisionQueryParams Query(NAME_None, false, this);
    // Round on the spot if he can. Too near an edge for that, he also steps away from it as he turns.
    // On a seat no longer than he is he draws himself together, and it is enough that he ends up facing the way down.
    for (const bool bTight : {false, true}) for (const float Off : {0.f, 5.f, 10.f, 15.f})
    {
        float Least = 9;
        for (int32 Turned_ = 0; Turned_ < (Off > 0 ? 8 : 1); ++Turned_)
        {
            const FVector2D Off_ = Dir(Turned_ * PI / 4) * Off;
            const FVector Place = Spot + FVector(Off_, 0);
            for (const float Side : {-1.f, 1.f})
                for (float A = Off > 0 ? .05f : .26f; A < 3.2f; A += .26f)
                {
                    const float H = Facing + A * Side;
                    const FQuat Way = FRotator(0, FMath::RadiansToDegrees(H), 0).Quaternion();
                    if (GetWorld()->OverlapAnyTestByChannel(Place + Way.RotateVector(FVector(4, 0, 0)) + FVector(0, 0, 16), Way, ECC_WorldStatic, bTight ? FCollisionShape::MakeBox(FVector(17, 6, 10)) : FCollisionShape::MakeBox(FVector(25, 7, 10)), Query)) break;
                    if (Into(FVector(FVector2D(Place) + Dir(H) * (Ahead + Snout), Spot.Z + 29), 5) > 0) { if (A < .6f) continue; break; }
                    bool bOpen = true;
                    for (const FVector& At_ : {FVector(15, 5, 0), FVector(15, -5, 0), FVector(-12, 5, 0), FVector(-12, -5, 0)}) bOpen &= FMath::Abs(Ground(FVector2D(Place + Way.RotateVector(At_))) - Spot.Z) < 3;
                    // If a paw already hangs over an edge, passing one on the way round is no worse.
                    if (!bOpen) { if (bAnyFloor || Off > 0) continue; break; }
                    const float Cost = A + .4f * FMath::Abs(FMath::FindDeltaAngleRadians(H, Towards));
                    FCrossing Down;
                    if (Cost < Least && (Clear(FVector2D(Place) + Dir(H) * Ahead, H, 45) >= 45 || (bTight && FMath::Abs(FMath::FindDeltaAngleRadians(H, Towards)) < 1 && FindCrossing(FVector2D(Place) + Dir(H) * 15, H, 60, true, Down) && Down.Rise < 0))) { Least = Cost; Out = A * Side; Over = Off_; if (Down.Clip) Out += FMath::FindDeltaAngleRadians(H, Down.Heading); }
                }
        }
        if (Least < 9) return true;
    }
    return false;
}

/** Too close to turn or climb: he goes back the way he came, step by step. */
void AStripes::BackUp(float Seconds)
{
    const float Was = At, Goal = Backing > 5 ? 15 : 9;
    Speed = FMath::FInterpConstantTo(Speed, Goal, Seconds, 40);
    const float D = Speed * Seconds;
    const FStep To = On(D);
    Travelled -= D;
    while (Laid > Travelled && Trail.Num() > 170) { Laid -= Grain; Trail.Pop(EAllowShrinking::No); }
    Nose = To; Bend = 0; bPath = true;
    At = FMath::Frac(At - D / Now->Stride + 1);
    Backing = FMath::Max(.001f, Backing - D);       // Out of distance, he still finishes the step.
    bool bDown = Now->Exits.IsEmpty();
    for (const float Exit : Now->Exits) bDown |= FMath::Frac(Was - Exit + 1) < .5f && FMath::Frac(At - Exit + 1) > .5f;
    if ((Backing <= .001f && bDown) || Trail.Num() <= 170) { Backing = 0; Speed = 0; Still = 0; Stand(); }
}

/** He makes his last strides a little longer or shorter so that he stops at the mark, rather than shuffling to it afterwards. */
float AStripes::Fitted(float Gap, bool& bLast) const
{
    const FStripesClip* Walk = Gaits[0];
    const bool bSteps = Now->Steps();
    if (!bSteps && Now != Walk) return 1;
    const float Left = bSteps ? Now->Root.Last().Y - Now->RootAt(At).Y : 0;
    if (bSteps && Now->To == TEXT("stand")) return FMath::Clamp(Gap / FMath::Max(Left, 1.f), .72f, 1.25f);
    if (bSteps && Now->To != TEXT("walk")) return 1;
    float Best = 1e9f, Way = 1, Soonest = 1e9f, Chosen = 0;
    for (const float Exit : Walk->Exits)
        for (int32 Round = 0; Round < 5; ++Round)
        {
            const FStripesClip* Stops = StopAt(Exit);
            if (!Stops) continue;
            float To = FMath::Frac(Exit - (bSteps ? Now->ToPhase : At) + 1);
            if (bSteps && To > .97f) To = 0;
            Soonest = FMath::Min(Soonest, To + Round);
            const float All = Left + (To + Round) * Walk->Stride + Stops->Root.Last().Y, Ratio = Gap / All;
            // Rather a little long than short.
            const float Cost = FMath::Abs(FMath::Loge(FMath::Max(Ratio, .01f)));
            if (Cost < Best) { Best = Cost; Way = Ratio; Chosen = To + Round; }
        }
    if (Best < 1e9f) bLast = Chosen < Soonest + .01f;
    const float Much = bSteps && Now->From != TEXT("stand") ? .1f : .26f;
    return Best < 1e9f ? FMath::Clamp(Way, 1 - Much, 1 + Much) : 1;
}

void AStripes::Advance(float Seconds)
{
    // No two strides take quite as long.
    Seconds *= 1 + .06f * FMath::Clamp(Soft::Drift(Travelled / FMath::Max(Gaits[0]->Stride, 1.f), .45f, 61), -1.f, 1.f);
    // How much farther he travels if he decides to stop now.
    auto Length = [](const FStripesClip* Clip) { return Clip ? Clip->Root.Last().Y : 0.f; };
    float Ends = Speed * Speed / 220, Later = 0;
    // From a trot or a run he slows down footfall by footfall, at either of two moments in the stride: Ends if he takes the next, Later if he waits for the one after.
    // Fastest: the gait he is in, or that these steps lead to.
    const FStripesClip* Fastest = nullptr;
    for (const FStripesClip* One : Gaits) if (One == Now || (Now->Steps() && Now->To == One->Name)) Fastest = One;
    if (Speed <= 0 || (Now == Gaits[0] && Speed < Gaits[0]->Pace() * 1.25f)) bBraking = false;
    const FName Walk_ = TEXT("walk"), Trot_ = TEXT("trot"), Run_ = TEXT("run");
    const float Left_ = Now->Steps() ? Length(Now) - Now->RootAt(At).Y : 0;
    bool bJoined = Fastest && Fastest != Gaits[0] && Fastest->Exits.Num() && !bBraking;
    if (bJoined)
    {
        float First = 1e9f, Second = 1e9f;
        for (const float Exit : Fastest->Exits)
        {
            const FStripesClip* Slows = StepsAt(Fastest->Name, Walk_, Exit);
            if (!Slows) { bJoined = false; break; }
            const float To = FMath::Frac(Exit - (Now == Fastest ? At : Now->ToPhase) + 1) * Fastest->Stride, All = Left_ + To + Length(Slows) + Length(StopAt(Slows->ToPhase));
            if (To < First) { Second = First; Later = Ends; First = To; Ends = All; } else if (To < Second) { Second = To; Later = All; }
        }
        if (Second > 1e8f) Later = Ends + Fastest->Stride;
    }
    if (bJoined) {}
    else if (Now->Steps()) Ends = Left_ + (Now->ToPhase >= 0 ? Length(StopAt(Now->ToPhase)) : 0);
    else if (Now->Exits.Num())
    {
        float To = 1; for (const float Stop : Now->Exits) To = FMath::Min(To, FMath::Frac(Stop - At + 1));
        Ends = FMath::Max(Ends, To * Now->Stride + Length(StopAt(FMath::Frac(At + To))));
    }
    const bool bSlowing = Now->Steps() && Now->To == Walk_ && Now->From != TEXT("stand");
    // A ledge he is walking at, or was asked to jump, sets the line he takes.
    if (Crossing.Clip && !Crossing.bJump && !Crossing.bToy && (Wish.IsZero() || (Wish | Dir(Crossing.Heading)) < .4f)) { UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f gives up the ledge, key released"), Clock); Crossing = FCrossing(); }
    if (!Crossing.Clip && !Wish.IsZero() && Wander <= 0 && !Hunt.Clip && Clock > NextLedge && FMath::Abs(FMath::FindDeltaAngleRadians(Nose.Heading, FMath::Atan2(Wish.Y, Wish.X))) < .8f)
    {
        FCrossing Way;
        if (FindCrossing(Nose.Place, Nose.Heading, FMath::Max(bHurry ? 130.f : 80.f, bJoined ? Later + 40 : 50 + Speed * Speed / 180), false, Way) && (Wish | Dir(Way.Heading)) > .5f && ((Way.Mark - On(Ahead).Place) | Dir(Way.Heading)) > (bJoined ? Ends : 14 + Speed * Speed / 240)) { Crossing = Way; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f sees a ledge %.0f cm %s, will %s"), Clock, FMath::Abs(Way.Rise), Way.Rise > 0 ? TEXT("up") : TEXT("down"), *Way.Clip->Name.ToString()); }
    }
    const int32 Gait = FMath::Max(0, Gaits.Find(Now));
    const bool bGo = !Wish.IsZero() || Crossing.Clip;
    const float Slow = Gaits[0]->Pace(), Sharpest = FMath::Min(Tightest, 260 / FMath::Max(Speed * Speed, 1.f));
    float Goal = !bGo ? 0.f : bHurry && !Crossing.Clip ? (Gaits.Num() > 1 ? Gaits.Last()->Pace() : Slow * 1.8f) : FMath::Max(Amble, Slow), Steer = 0;
    float Curve = 0, Fits_ = 1;
    bool bHard = false;
    bool bSlow = bJoined && (!bGo || !bHurry);      // From a run back to a walk.
    FName Go;                                       // The faster or slower gait he means to change to.
    if (Crossing.Clip)
    {
        const FVector2D Way = Dir(Crossing.Heading);
        Crossing.bLined = false;
        Steer = FMath::FindDeltaAngleRadians(Nose.Heading, Crossing.Heading);
        // At a ledge anywhere along it will do. His toy lies in one place.
        if (Crossing.bToy) Steer -= FMath::Clamp(float((Nose.Place - Crossing.Mark) | FVector2D(-Way.Y, Way.X)) / 30, -.5f, .5f);
        Curve = FMath::Clamp(Steer * .075f, -Sharpest, Sharpest);
        // He stops at whichever end of a stride leaves him nearest the mark.
        const float Gap = (Crossing.Mark - On(Ahead).Place) | Way;
        // In a hurry he keeps his pace up for as long as he can still walk his last steps to the mark.
        if (bJoined && bHurry) bSlow = Gap < Later + Gaits[0]->Stride * .25f;
        else if (bHurry && Gait == 0 && Gap > 60) Goal = Slow * 1.45f;
        else if (bHurry && Gait > 0) Goal = FMath::Clamp(FMath::Sqrt(FMath::Max(0.f, 2 * 95 * (Gap - Gaits[0]->Stride * 1.6f))), Goal, Gaits.Last()->Pace());
        bool bLast = Gap < Ends + Gaits[0]->Stride * .25f;
        Fits_ = Gap < 100 && Gap > 0 ? Fitted(Gap, bLast) : 1;
        if (bLast) Goal = 0;
        bHard = bJoined || bSlowing ? Speed > 60 && Gap < Ends - 12 : Speed > 50 && Gap < Speed * Speed / 200 + 10;
    }
    else if (bGo || Speed > 0)      // Until he stands still he has to miss walls and edges, stopping steps included.
    {
        Steer = bGo ? FMath::FindDeltaAngleRadians(Nose.Heading, FMath::Atan2(Wish.Y, Wish.X)) : 0;
        // Behind him: keep to the side he has begun to turn to.
        if (FMath::Abs(Steer) > 2.4f && Turned * Steer < 0) Steer = -Steer;
        Curve = FMath::Clamp(Steer * .075f, -Sharpest, Sharpest);
        // He sees a wall or a drop coming and takes the nearest open curve instead.
        const float See = bGo || Speed > 40 ? FMath::Max3(48.f, Speed * Speed / 170 + 60, bJoined ? Later + 30 : bSlowing ? Ends + 10 : 0.f) : Ends + 10;
        float Room;
        const float Meant = Curve;
        // At a run he looks far ahead: along the way he will go once he has turned, at the bends his pace will allow by then.
        const bool bLong = bJoined || bSlowing;
        const float Round = bGo ? FMath::Abs(Steer) : 100.f;
        Curve = bLong ? Choose(Curve, See, Room, Round, bJoined ? Fastest->Pace() : 0.f) : Choose(Curve, See, Room);
        // Running along an edge he comes a little nearer than he meant to. That alone is no reason to brake.
        if (bLong && Room < Ends + 3) Curve = Choose(Meant, See, Room, Round, bJoined ? Fastest->Pace() : 0.f, 7);
        if (!bJoined && FMath::Abs(Curve - Meant) > .001f) Goal = FMath::Min(Goal, FMath::Max(Amble, .8f * FMath::Sqrt(260 / FMath::Max(FMath::Abs(Curve), .001f))));     // Slow enough to hold the way round.
        if (bJoined || bSlowing)
        {
            bSlow |= Room < Later + 20;
            // For a sharp turn a run becomes a trot, and with the way open again a trot becomes a run.
            if (bJoined && !bSlow && Clock > Changed + 2.4f)
            {
                if (Fastest->Name == Run_ && FMath::Abs(Steer) > 1.3f) Go = Trot_;
                else if (Fastest->Name == Trot_ && FMath::Abs(Steer) < .6f && Free(Curve, RunUp, Round) >= RunUp && Free(FMath::Clamp(Curve, -.005f, .005f), RunUp, Round) >= RunUp) Go = Run_;
            }
            bHard = Speed > 60 && Room < Ends - 12;
        }
        else
        {
            if (!bGo && Room < Speed * Speed / 200 + 45) bHard = true;
            // Never faster than he can stop in the room he sees.
            if (Room < See || bHurry)
            {
                const float Far = Room < See ? Room : Free(Curve, RunUp, Round);
                Goal = FMath::Min(Goal, FMath::Max(Amble, FMath::Sqrt(FMath::Max(0.f, 2 * 110 * (Far - 40)))));
                bHard = Speed > 60 && Speed * Speed / 240 > Far - 35;
                // A run needs room to get up to it and to come down from it again. Short of that he trots.
                const bool bOpen = bHurry && Far >= RunUp && Free(FMath::Clamp(Curve, -.005f, .005f), RunUp, Round) >= RunUp;
                if (bHurry && bGo && Gait == 0 && !bBraking && Gaits[0]->Exits.Num())
                {
                    if (bOpen && StepsAt(Walk_, Run_, Gaits[0]->Exits[0])) Go = Run_;
                    else if (Far >= TrotUp && Free(Curve, TrotUp, Round) >= TrotUp && StepsAt(Walk_, Trot_, Gaits[0]->Exits[0])) Go = Trot_;
                }
                // Short of that he walks briskly.
                if (Gait == 0) Goal = FMath::Min(Goal, Slow * 1.6f);
            }
        }
        if (bGo && Room < Ends + 3) { Goal = 0; NextTry = Clock + .5f; }
    }
    if (FMath::Abs(Curve) > .004f) Turned = FMath::Sign(Curve);

    // Once he has had to brake he slows right down to a walk, even if the way opens again.
    if (bBraking && Gait > 0) Goal = FMath::Min(Goal, Slow);
    // Each gait covers a range of speeds. He changes only as a stride allows.
    const bool bLowest = Gait == 0;
    float Aim = Goal;
    if (!bLowest && Goal < Gaits[Gait]->Pace() * .8f) Aim = FMath::Max(Goal, FMath::Min(Gaits[Gait - 1]->Pace() * 1.5f, Gaits[Gait]->Pace() * .62f));
    // He breaks into a trot or a run from a steady walk, once he faces nearly the right way, and keeps it up until he slows.
    if (!bJoined && !Go.IsNone()) { Aim = Slow * (FMath::Abs(Steer) > .6f ? 1.3f : 1.f); if (Aim > Slow) Go = FName(); }
    if (bSlow && bJoined) Go = Walk_;
    if (bJoined || bSlowing) bBraking |= bHard;
    if (bJoined && !bHard) Aim = Fastest->Pace();
    const bool bEnds = Aim <= 0 && Now->Exits.Num() && StopAt(Now->Exits[0]);
    const float Was = At;
    float Step = 0, Into = 0;
    const FStripesClip* After = nullptr;
    // Something is in the way that was not there when he began to change pace: he brakes, footfalls or not. The same if he is let go while still hardly faster than a walk.
    const bool bBrakes = Now->Steps() && bHard && (bJoined || bSlowing), bBreaks = bBrakes || (Now->Steps() && Now->From == Walk_ && bJoined && bSlow && Speed < Slow * 1.25f);
    if (bBreaks)
    {
        if (bBrakes) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f brakes hard at %.0f cm/s"), Clock, Speed);
        const FStripesClip* To = Gaits[bBrakes && Gaits.Num() > 2 ? 1 : 0];
        Begin(To, Match(To));
        Aim = FMath::Max(Goal, Slow);
    }
    if (Now->Steps())
    {
        // First and last steps bring their own pace.
        const float Over = (At + Seconds / Now->Seconds - 1) * Now->Seconds;
        At = FMath::Min(1.f, At + Seconds / Now->Seconds);
        Step = FMath::Max(0.f, Now->RootAt(At).Y - Now->RootAt(Was).Y);
        if (Over >= 0 && Now->ToPhase >= 0 && Now->To != TEXT("stand"))
        {
            // What follows takes over within this very frame, so that no footfall is held up.
            After = Now->To == Walk_ && Goal <= 0 ? StopAt(Now->ToPhase) : !Go.IsNone() ? StepsAt(Now->To, Go, Now->ToPhase) : nullptr;
            if (After) { Into = Over / After->Seconds; Step += After->RootAt(Into).Y; }
            else { After = Fastest ? Fastest : Gaits[0]; Into = FMath::Frac(Now->ToPhase + Over * After->Pace() / After->Stride); Step += Over * After->Pace(); }
        }
        Speed = Step / Seconds;
    }
    else if (Aim > 0 || bEnds) Speed = FMath::FInterpConstantTo(Speed, bEnds ? Slow : Aim, Seconds, bHard ? 360 : Speed > 60 ? 130 : 70);
    else if (Speed > 0)
    {
        // Slow down just hard enough to finish this step with every paw down.
        float Left = 1e3f;
        for (const float Stop : Now->Exits)
        {
            float To = FMath::Frac(Stop - At) * Now->Stride;
            while (Speed * Speed > 2 * 110 * To) To += Now->Stride;
            Left = FMath::Min(Left, To);
        }
        if (Now->Exits.IsEmpty()) Left = Speed * Speed / 220;
        const float Slower = Speed - Speed * Speed / (2 * FMath::Max(Left, .02f)) * Seconds;
        Speed = Left < .06f || (Now->Exits.IsEmpty() && Speed < 1) ? 0 : FMath::Max(.7f, Slower);
    }

    // His back takes a moment to bend and to straighten: curvature is eased
    // over distance, so a turn starts and ends smoothly at any speed.
    if (!Now->Steps()) Step = Speed * Seconds;
    Fit = FMath::FInterpTo(Fit, Fits_, Seconds, 8);
    const float Stepped = Step * Fit;
    const int32 Parts = FMath::Max(1, FMath::CeilToInt(Stepped / .25f));
    for (int32 i = 0; i < Parts && Step > 0; ++i)
    {
        const float D = Stepped / Parts;
        Bend += (Curve - Bend) * (1 - FMath::Exp(-D / 7.f));
        Nose.Heading += Bend * D;
        Nose.Place += Dir(Nose.Heading) * D;
        Travelled += D;
        while (Laid + Grain <= Travelled)
        {
            Laid += Grain;
            const float Back = Travelled - Laid;
            Trail.Add({Nose.Place - Dir(Nose.Heading) * Back, Nose.Heading - Bend * Back});
            if (Trail.Num() > 1400) Trail.RemoveAt(0, 700);
        }
    }
    if (!Now->Steps())
    {
        const float Then = At;
        At = FMath::Frac(At + Step / Now->Stride);
        if (const TArray<const FStripesClip*>* Ways = At < Then && Step > 0 ? Strides.Find(Now->Name) : nullptr)
        {
            const int32 Pick = Twitch.Own.RandRange(0, Ways->Num()); const FStripesClip* Way = Pick < Ways->Num() ? (*Ways)[Pick] : nullptr;
            if (Way != Other) { Other = Way; bBlend = true; }
        }
    }
    Still = Speed > 0 ? 0 : Still + Seconds;
    if (Speed > 0) { Straight = FMath::Max(0.f, Straight - Step / 30); bPath = true; }
    if (Now->Steps())
    {
        if (At < 1) return;
        if (After) { if (!After->bLoop) Changed = Clock; Begin(After, Into, true); if (After->bLoop) Speed = After->Pace(); }
        else if (Now->To == TEXT("walk")) { Begin(Gaits[0]); Speed = Slow; }
        else { Speed = 0; Still = 0; Stand(); }
        return;
    }
    // From a loop to the steps that leave it, at the moment they are made for.
    if ((bEnds && bLowest) || (!Go.IsNone() && Now == Fastest && !bBraking))
        for (const float Exit : Now->Exits)
        {
            const float Past = FMath::Frac(At - Exit + 1);
            if (Past * Now->Stride > Step + .001f) continue;
            const float Off = FMath::Abs(Speed / Now->Pace() - 1);
            const FStripesClip* To = bEnds && bLowest ? StopAt(Exit) : StepsAt(Now->Name, Go, Exit);
            if (!To || Off > (bEnds && bLowest ? .35f : .2f)) continue;
            Begin(To, Past * Now->Stride / FMath::Max(Speed, 1.f) / To->Seconds, true); Changed = Clock;
            return;
        }
    if (Speed > 0 && !bBreaks && !bJoined && MayLeave(Was))
    {
        const FStripesClip* To = Now;
        if (!bLowest && Aim < Gaits[Gait]->Pace() * .8f && Speed <= Aim * 1.15f) { To = Gaits[Gait - 1]; Eased = Clock; }
        if (To != Now) Begin(To, Match(To));
    }
}

const FStripesClip* AStripes::StepsAt(FName From, FName To, float Phase) const
{
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips) if (Clip->Steps() && Clip->From == From && Clip->To == To && Clip->Root.Num() && FMath::Abs(FMath::Frac(Clip->FromPhase - Phase + .5f + 1) - .5f) < .06f) return Clip.Get();
    return nullptr;
}

/** Whether there is a platform to jump onto or off within his reach right now, and how. */
bool AStripes::CanLeap(FCrossing& Way) const
{
    if (Posture != TEXT("stand") || Backing > 0 || !(Now->bLoop || Now->Steps())) return false;
    const FStep Is = bPath ? On(Ahead) : FStep{FVector2D(Spot), Facing};
    if (!FindCrossing(Is.Place + Dir(Is.Heading) * 15, Is.Heading, 85, true, Way)) return false;
    // Straight at the edge from where he is, not where his nose happens to point.
    FCrossing Square; if (FindCrossing(Is.Place + Dir(Way.Heading) * 15, Way.Heading, 85, true, Square)) Way = Square;
    if (!Way.Clip->Name.ToString().Contains(TEXT("jump"))) return false;
    const FVector2D Off = Way.Mark - Is.Place, On_ = Dir(Way.Heading);
    const float Short = Off | On_;
    return Short > (Way.Rise > 0 ? -9.f : -5.f) && Short < Leaps && FMath::Abs(Off | FVector2D(-On_.Y, On_.X)) < 12 && FMath::Abs(FMath::FindDeltaAngleRadians(Is.Heading, Way.Heading)) < .75f;
}

/** He goes now: a third of a second of crouch, and off. What he is short of the mark, or askew, he makes up on the way. */
void AStripes::Spring(const FCrossing& Way)
{
    const float Going = Speed;
    const FStep Is = bPath ? On(Ahead) : FStep{FVector2D(Spot), Facing};
    const FVector2D Off = Way.Mark - Is.Place; const float Turn_ = FMath::FindDeltaAngleRadians(Is.Heading, Way.Heading);
    if (bPath) Unbend();
    const FStripesClip* Leap = Way.Clip;
    Speed = 0; Bend = 0; Swing = 0; bBraking = false; Other = nullptr; Want = FWant(); Wish = FVector2D::ZeroVector; Rounds = 0;
    Begin(Leap);
    RiseScale = Way.Rise / Leap->Rise();
    // From when his last front paw leaves the floor until the first comes down.
    float From = 0, To = 1;
    for (int32 p = 0; p < 2; ++p) { float Up = 0; for (const FVector2f& Held : Leap->Planted[p]) if (Held.X < .36f) Up = FMath::Max(Up, Held.Y); From = FMath::Max(From, Up); }
    for (int32 p = 0; p < Paws; ++p) for (const FVector2f& Held : Leap->Planted[p]) if (Held.X > From + .02f && !(p > 1 && Held.X < .36f)) To = FMath::Min(To, Held.X);
    // Out of a walk or a run his own way carries him through the crouch.
    Shift = Off; ShiftTurn = Turn_; ShiftFrom = From * (Going > 30 ? .25f : .7f); ShiftTo = To;
    Hasten = FMath::Max(1.f, From * Leap->Seconds / .34f); HastenTo = From;
    Crossing = FCrossing(); Drift = 0; NextLedge = Clock + 4;
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f leaps %.1f cm short, %.0f degrees off, off the floor in %.2f s"), Clock, Off | Dir(Way.Heading), FMath::RadiansToDegrees(Turn_), From * Leap->Seconds / Hasten);
}

/** Standing: draw the hind end in line, square up, and shuffle to a mark if he has one. */
void AStripes::Settle(float Seconds)
{
    if (bPath)
    {
        if (Walking() && Library.Hold(TEXT("stand"), nullptr)) Stand();
        // The more bent he stopped, the longer he takes to square up.
        const FStep Mid_ = On(Ahead);
        float Off = 0;
        for (const float Back : {0.f, 38.f, 55.f}) Off = FMath::Max(Off, float((On(Back).Place - Mid_.Place - Dir(Mid_.Heading) * (Ahead - Back)).Size()));
        Straight = FMath::Min(1.f, Straight + Seconds / FMath::Clamp(Off * .3f, .05f, 1.3f));
        if (Straight >= 1) { const FStep Mid = On(Ahead); Spot = FVector(Mid.Place, Spot.Z); Facing = Mid.Heading; Relay(); bPath = false; Straight = 1; }
        return;
    }
    if (Swing != 0)
    {
        // He gets going gently and slows down again before he is there.
        const float Left = Effort(Swing, Sidle);
        // His body never runs away from a paw that is still down.
        // The moment a leg is at full stretch he waits for that paw to step, however long his legs are.
        float Behind = 0;
        for (const FPaw& Paw : Feet) if (Paw.bLocked && Paw.Step < 0) Behind = FMath::Max3(Behind, float(FVector::Dist2D(Paw.Lock, Paw.Goal)), 6.5f + 14 * Paw.Slid);
        SwingPace = FMath::Min3(SwingPace + 2.6f * Seconds, FMath::Clamp((10.5f - Behind) / 4, .02f, 1.f), FMath::Sqrt(2 * 2.6f * Left) + .06f);
        const float Done = Left > 0 ? FMath::Min(1.f, SwingPace * Seconds / Left) : 1;
        Spot += FVector(Sidle * Done, 0); Sidle *= 1 - Done;
        Facing += Swing * Done; Swing *= 1 - Done;
        if (Done >= 1) { Swing = 0; SwingPace = 0; Sidle = FVector2D::ZeroVector; }
        Relay(); bPath = false; Straight = 1;
        return;
    }
    if (!AtMark()) { Drift = 0; return; }
    if (!Crossing.bJump && !Crossing.bToy && Wish.IsZero()) { Crossing = FCrossing(); return; }
    const FVector2D To = Crossing.Mark - FVector2D(Spot);
    const float Angle = FMath::FindDeltaAngleRadians(Facing, Crossing.Heading);
    if (FMath::Abs(Angle) > .8f) { Refuse(Crossing.Clip->Name.ToString(), TEXT("not lined up with the ledge")); Crossing = FCrossing(); NextTry = Clock + 1; return; }
    // He leans into the shift and out of it again, rather than starting at full pace.
    Drift = FMath::Min3(Drift + 40 * Seconds, 15.f, float(FMath::Sqrt(2 * 40 * FMath::Max(To.Size(), double(FMath::Abs(Angle) * 21)))) + .5f);
    Spot += FVector(To.GetClampedToMaxSize(Drift * Seconds), 0);
    Facing += FMath::Clamp(Angle, -Drift / 21 * Seconds, Drift / 21 * Seconds);
    Relay(); bPath = false; Straight = 1;
    if (To.Size() < .3f && FMath::Abs(Angle) < .02f && Steady())
    {
        Drift = 0;
        Want = FWant(); Want.Clip = Crossing.Clip; Want.Word = Crossing.Clip->Name;
        Wish = FVector2D::ZeroVector;
        if (Crossing.bToy) { bSwapped = Hunt.bSwap; Hunt = FHunt(); }
        Next();
        Crossing = FCrossing();
    }
}

/** Run a movement that is not a gait. */
void AStripes::Play(float Seconds)
{
    if (Posture == TEXT("stand") && Now->bLoop && Floor(FVector2D(Spot)) < Spot.Z - 60) { UE_LOG(LogTemp, Warning, TEXT("STRIPES %.2f has no floor under him, starts again"), Clock); Press(TEXT("reset")); return; }
    const bool bAsked = !Wish.IsZero() || !Want.Word.IsNone();
    if (bDone) { if (bAsked) Next(); return; }
    const float Was = At;
    // A leap's crouch goes by quickly, and eases into its own time as he pushes off.
    At += Seconds / FMath::Max(Now->Seconds, .05f) * (Hasten > 1 && !Now->bLoop ? FMath::Lerp(Hasten, 1.f, Smooth((At - HastenTo + .1f) / .1f)) : 1);
    for (const TPair<float, FName>& Event : Now->Events) if (Event.Key > Was && Event.Key <= At || (Now->bLoop && Event.Key + 1 > Was && Event.Key + 1 <= At)) Heard(Event.Value);
    if (!Now->bLoop)
    {
        // Washing goes on lick after lick. Asked for something else he finishes this lick, then puts his paw down.
        if (At < 1 && (!Wish.IsZero() || (!Want.Word.IsNone() && !Want.bOwn)) && Now->Events.Num() > 2 && Now->Events[0].Value == Now->Events.Last().Value)
            for (const TPair<float, FName>& Event : Now->Events)
                if (Event.Key > Was && Event.Key <= At && Event.Key < Now->Events.Last().Key) { At += Now->Events.Last().Key - Event.Key; bBlend = true; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f ends %s after this %s"), Clock, *Now->Name.ToString(), *Event.Value.ToString()); break; }
        // Up on something, his landing runs on into a step or two away from the edge, if there is room.
        const bool bUp = Now->Rise() > 5 && Settled();
        if (bUp && !bOnward && Wish.IsZero() && Want.Word.IsNone() && Beyond() > 40) { bOnward = true; Wish = Dir(Facing); NextLedge = FMath::Max(NextLedge, Clock + 4); }
        if (bUp && Twitch.Alert <= 0) { Twitch.Alert = 9; Twitch.NextEar = Twitch.In(.1f, .5f); NextLook = Twitch.In(.1f, .3f); }
        const float Till = bUp && !Wish.IsZero() ? At : 1;
        if (At < Till) return;
        Spot += FVector(Shift, 0); Facing += ShiftTurn; Shift = FVector2D::ZeroVector; ShiftTurn = 0;
        const FVector4f R = Now->RootAt(Till);
        const FQuat Swung(FVector::UpVector, Facing - PI / 2);
        Spot += Swung.RotateVector(FVector(R.X, R.Y, 0)) + FVector(0, 0, R.Z * RiseScale);
        if (Now->Root.Num() > 1 && Orders.Num()) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f %s moved him %.1f cm forward, to %.1f,%.1f"), Clock, *Now->Name.ToString(), R.Y, Spot.X, Spot.Y);
        Facing += FMath::DegreesToRadians(R.W);
        Relay(); bPath = false; Straight = 1;
        Posture = Now->To; At = 1; bDone = true; Seated = 0;
        if (Now->Toy.Num()) Chain();
        Next();
        return;
    }
    const bool bRound = At >= 1;
    At = FMath::Frac(At);
    if (bRound && Rounds > 0) --Rounds;
    const bool bHolding = Now->Has(TEXT("idle")) || Now->Name.ToString().StartsWith(Posture.ToString());
    if (Posture == TEXT("stand") && (AtMark() || Swing != 0 || (Wish.IsZero() ? !Steady() : Clock < NextTry))) return;
    if ((bAsked || (Rounds == 0 && (!bHolding || bRound))) && MayLeave(Was)) { Rounds = 0; Next(); }
}

/** The path at a distance behind (+) or beyond (-) his nose point. */
AStripes::FStep AStripes::On(float Back) const
{
    if (Back <= 0)
    {
        const float H = Nose.Heading - Bend * Back * .5f;
        return {Nose.Place - FVector2D(FMath::Cos(H), FMath::Sin(H)) * Back, Nose.Heading - Bend * Back};
    }
    const float Fresh = Travelled - Laid;
    if (Back <= Fresh) { const float T = Back / FMath::Max(Fresh, 1e-4f); return {FMath::Lerp(Nose.Place, Trail.Last().Place, T), FMath::Lerp(Nose.Heading, Trail.Last().Heading, T)}; }
    const float Where = FMath::Clamp(Trail.Num() - 1 - (Back - Fresh) / Grain, 0.f, Trail.Num() - 1.001f);
    const FStep& A = Trail[int32(Where)]; const FStep& B = Trail[int32(Where) + 1];
    return {FMath::Lerp(A.Place, B.Place, FMath::Frac(Where)), FMath::Lerp(A.Heading, B.Heading, FMath::Frac(Where))};
}

AStripes::FStep AStripes::Along(float Back) const
{
    const FStep Curved = On(Back);
    if (Straight <= 0) return Curved;
    const FStep Mid = On(Ahead);
    const float T = Smooth(Straight);
    // Headings along the path are continuous. Wrapping them here put a sharp corner in it after a loop, and his tail whipped round it.
    return {FMath::Lerp(Curved.Place, Mid.Place + Dir(Mid.Heading) * (Ahead - Back), T), Mid.Heading + (Curved.Heading - Mid.Heading) * (1 - T)};
}

/** Room before his nose where this movement leaves him, up to 60 cm. */
float AStripes::Beyond()
{
    const FVector4f R = Now->RootAt(At); const FVector Was = Spot; const FVector2D Way = Dir(Facing);
    Spot += FVector(Shift + Way * R.Y, R.Z * RiseScale);
    const float Open = Clear(FVector2D(Spot) + Way * Ahead, Facing, 60);
    Spot = Was; return Open;
}

bool AStripes::Settled() const
{
    if (bDone || Now->bLoop || Now->To != TEXT("stand") || Now->Root.Num() < 2) return false;
    for (int32 p = 0; p < Paws; ++p) if (!Now->Planted[p].Num() || Now->Planted[p].Last().X > At || Now->Planted[p].Last().Y < .99f) return false;
    const FVector4f Is = Now->RootAt(At), End = Now->RootAt(1);
    return FVector2D(End.X - Is.X, End.Y - Is.Y).Size() < 1.2f && FMath::Abs(End.Z - Is.Z) < .5f;
}

void AStripes::Unbend()
{
    const FStep Mid = On(Ahead);
    Spot = FVector(Mid.Place, Spot.Z); Facing = Mid.Heading;
    for (int32 i = 0; i < Bent.Num(); ++i)
    {
        // The same pose, and each joint keeps its speed.
        const FTransform New = Parents[i] < 0 ? Bent[i] : Bent[i].GetRelativeTransform(Bent[Parents[i]]);
        if (Former.IsValidIndex(i)) Former[i] = FTransform(Former[i].GetRotation() * Joints[i].GetRotation().Inverse() * New.GetRotation(), New.GetLocation() + Former[i].GetLocation() - Joints[i].GetLocation(), New.GetScale3D());
        Joints[i] = New;
    }
    Relay(); bPath = false; Straight = 1; bBlend = true;
}

void AStripes::Reface() { Nose = bPath ? Along(0) : FStep{FVector2D(Spot) + Dir(Facing) * Ahead, Facing}; }

void AStripes::Relay()
{
    TArray<FStep> Line;
    const FVector2D Place(Spot);
    if (bPath) for (int32 i = 260; i >= 0; --i) Line.Add(Along(i * Grain));
    else for (int32 i = 260; i >= 0; --i) Line.Add({Place + Dir(Facing) * (Ahead - i * Grain), Facing});
    Trail = MoveTemp(Line);
    Nose = Trail.Last(); Laid = Travelled; Bend = 0; Straight = 0; bPath = true;
}

/** Turn a bone and everything that hangs from it about its own joint. */
void AStripes::Turn(TArray<FTransform>& Bones, int32 Bone, const FQuat& By) const
{
    const FVector Joint = Bones[Bone].GetLocation();
    TArray<bool, TInlineAllocator<64>> In; In.Init(false, Bones.Num());
    for (int32 i = Bone; i < Bones.Num(); ++i)
    {
        In[i] = i == Bone || (Parents[i] >= 0 && In[Parents[i]]);
        if (!In[i]) continue;
        Bones[i].SetLocation(Joint + By.RotateVector(Bones[i].GetLocation() - Joint));
        Bones[i].SetRotation(By * Bones[i].GetRotation());
    }
}

/** Move one paw by bending its leg at the elbow or knee, keeping the paw's own angle. */
void AStripes::Reach(TArray<FTransform>& Bones, int32 Paw, const FVector& By, const FQuat& Held) const
{
    const int32 A = Bone(Limb[Paw][0]), B = Bone(Limb[Paw][1]), C = Bone(Limb[Paw][2]);
    if (A < 0 || B < 0 || C < 0) return;
    const FVector a = Bones[A].GetLocation(), b = Bones[B].GetLocation(), c = Bones[C].GetLocation();
    const float Upper = (b - a).Size(), Lower = (c - b).Size(), Was = (c - a).Size();
    if (Upper < .1f || Lower < .1f || Was < .1f) return;
    const float Long = FMath::Clamp(float((c + By - a).Size()), FMath::Min(Was, FMath::Abs(Upper - Lower) + .5f), FMath::Max(Was, (Upper + Lower) * (bSoft ? .9985f : .985f)));
    auto Angle = [&](float D) { return FMath::Acos(FMath::Clamp((Upper * Upper + Lower * Lower - D * D) / (2 * Upper * Lower), -1.f, 1.f)); };
    const FVector Hinge = ((a - b) ^ (c - b)).GetSafeNormal();
    if (!Hinge.IsZero()) Turn(Bones, B, FQuat(Hinge, Angle(Long) - Angle(Was)));
    Turn(Bones, A, FQuat::FindBetweenVectors(Bones[C].GetLocation() - a, c + By - a));
    Turn(Bones, C, Held * Bones[C].GetRotation().Inverse());
}

/** Planted paws stay where they are. One that ended up in the wrong place takes a small step. */
void AStripes::PlacePaws(TArray<FTransform>& Bones, const FTransform& Here, const FVector* Goals, const FQuat* Held, float Seconds)
{
    static const FVector Points[Paws] = {{3.1, 14.6, .5}, {-3.1, 14.6, .5}, {3.5, -11.2, .5}, {-3.5, -11.2, .5}};
    const bool bResting = Speed <= 0 && (Walking() || Now->bLoop);
    FVector Tips[Paws];
    const float Coming = Swing != 0 ? FMath::Min(1.f, .28f * SwingPace / FMath::Max(Effort(Swing, Sidle), .01f)) : 0;
    // Stepping round, a paw is set down where he will be over it shortly, not where he was when he lifted it.
    auto Soon = [&](const FVector& Goal) { const FVector2D Arm_ = FVector2D(Goal) - FVector2D(Spot); return Coming > 0 ? Goal + FVector(Arm_.GetRotated(FMath::RadiansToDegrees(Swing * Coming)) - Arm_ + Sidle * Coming, 0) : Goal; };
    bool bBusy = false; int32 Worst = INDEX_NONE; float Most = Coming > 0 && Coming < 1 && SwingPace > .3f ? 2.2f : .8f;
    // Carried forward into a leap, a paw left behind takes a quick step of its own, whatever the others do.
    const bool bLeaping = !Now->bLoop && !bDone && Now->Has(TEXT("jump")) && !Shift.IsZero();
    int32 Up_ = 0, Lifted = INDEX_NONE;
    for (int32 p = 0; p < Paws; ++p) if (Feet[p].Step >= 0) { ++Up_; Lifted = p; }
    for (int32 p = 0; p < Paws; ++p)
    {
        const int32 Joint = Bone(Tip[p]);
        if (Joint < 0) return;
        FPaw& Paw = Feet[p];
        // Whatever his body does above it, a paw keeps the angle the movement gives it.
        const int32 End = Bone(Limb[p][2]);
        if (bSoft && End >= 0) Turn(Bones, End, Held[p] * Bones[End].GetRotation().Inverse());
        const FVector Point = Rest[Joint].InverseTransformPosition(Points[p]);
        Tips[p] = Here.TransformPosition(Bones[Joint].TransformPosition(Point));
        Paw.Goal = Goals[p];
        if (bDone || Now->Holds(p, At))
        {
            if (!Paw.bLocked) { Paw.bLocked = true; Paw.Lock = Paw.Goal + (Last.Num() ? Paw.Off : FVector::ZeroVector); Paw.Slid = 0; }
            Paw.Lock.Z = Paw.Goal.Z;
            const float Off = FVector::Dist2D(Paw.Lock, Soon(Paw.Goal)) + (Swing != 0 ? 12 * Paw.Slid : 0);
            // The paw across from one that is about to land may go already.
            bBusy |= Paw.Step >= 0 && !(Coming > 0 && Up_ == 1 && Paw.Step > .45f);
            if (Paw.Step < 0 && (bResting || (Off > 4.5f && Speed < 60)) && Off > Most && (Lifted == INDEX_NONE || Coming <= 0 || p == 3 - Lifted)) { Most = Off; Worst = p; }
            if (bLeaping && Off > 5) { if (Paw.Step < 0) { Paw.Step = 0; Paw.StepFrom = Paw.Lock; } }
            else if (FVector::Dist2D(Paw.Lock, Paw.Goal) > 16) Paw.Lock = Paw.Goal;          // Only after a reset.
            else if (Speed > 60 && Off > 4) Paw.Lock = Paw.Goal + (Paw.Lock - Paw.Goal) * (4 / Off);     // At a run a paw may scuff.
        }
        else if (Paw.bLocked) { Paw.bLocked = false; Paw.Off = Paw.Out - Paw.Goal; Paw.Step = -1; }
    }
    if (!bBusy && Worst != INDEX_NONE) { Feet[Worst].Step = 0; Feet[Worst].StepFrom = Feet[Worst].Lock; }
    for (int32 p = 0; p < Paws; ++p)
    {
        FPaw& Paw = Feet[p];
        if (Paw.Step >= 0)
        {
            Paw.Step += Seconds / (Swing != 0 ? .24f : bLeaping ? .2f : .3f);
            const float T = Smooth(Paw.Step);
            const FVector Set = Soon(Paw.Goal);
            Paw.Out = FMath::Lerp(Paw.StepFrom, Set, T);
            Paw.Out.Z = Paw.Goal.Z + 1.7f * FMath::Sin(PI * FMath::Clamp(Paw.Step, 0.f, 1.f));
            if (Paw.Step >= 1) { Paw.Step = -1; Paw.Lock = Set; Paw.Slid = 0; }
        }
        else if (Paw.bLocked) Paw.Out = Paw.Lock;
        else { Paw.Off *= FMath::Exp(-Seconds * 9); Paw.Out = Paw.Goal + Paw.Off; }
        WorstReach = FMath::Max(WorstReach, float((Paw.Out - Paw.Goal).Size()));
        FVector By = Here.InverseTransformVector(Paw.Out - Tips[p]);
        if (Paw.Lift > 0) { Paw.Lift = FMath::Max(0.f, Paw.Lift - Seconds / .8f); By += FVector(0, -1, 2.6f) * FMath::Sin(PI * Paw.Lift); }
        if (By.SizeSquared() > 1e-4f) Reach(Bones, p, By, Held[p]);
    }
}

void AStripes::Pose(float Seconds)
{
    // Where his body is: along his path, or standing at a spot and moved by the clip.
    FTransform Here;
    if (bPath)
    {
        const FStep Mid = On(Ahead);
        Spot = FVector(Mid.Place, Spot.Z); Facing = Mid.Heading;
        Here = Placed(Mid.Place, Spot.Z, Mid.Heading);
    }
    else
    {
        const float Made = Smooth((At - ShiftFrom) / FMath::Max(ShiftTo - ShiftFrom, .01f));
        const FVector4f R = Now->bLoop || bDone ? FVector4f(0, 0, 0, 0) : Now->RootAt(At);
        Here = FTransform(FQuat(FVector::UpVector, FMath::DegreesToRadians(R.W)), FVector(R.X, R.Y, R.Z * RiseScale)) * Placed(FVector2D(Spot) + Shift * Made, Spot.Z, Facing + ShiftTurn * Made);
    }
    SetActorTransform(Here);

    // The clip's pose, joint by joint. Bones it does not know follow their parent. Between two frames each
    // joint turns on the one before it, so a fast paw swings round in an arc and no bone is cut short.
    if (Other && !(Strides.Contains(Now->Name) && Strides[Now->Name].Contains(Other))) Other = nullptr;
    const FStripesClip* Shown = Other ? Other : Now;
    const int32 Count = Rest.Num(), Known = Shown->Names.Num();
    // Between frames a joint follows a curve through its neighbours, not a straight line from each to the next: a quick flick keeps its swing instead of turning corners.
    TArray<FTransform> Local, Key[4]; for (TArray<FTransform>& Each : Key) Each.SetNum(Count);
    auto Sample = [&](float When, TArray<FTransform>& Into)
    {
    Into.SetNum(Count);
    int32 A, B; const float Part = Shown->Keys(When, A, B);
    const int32 Last_ = Shown->Frames - 1, Of[4] = {A > 0 ? A - 1 : Shown->bLoop ? Last_ : 0, A, B, B < Last_ ? B + 1 : Shown->bLoop ? 0 : Last_};
    for (int32 i = 0; i < Count; ++i)
    {
        const int32 Up = Parents[i], Is = Shown->Map[i];
        FTransform By[4];
        for (int32 k = 0; k < 4; ++k)
        {
            Key[k][i] = Is != INDEX_NONE ? Rest[i] * Shown->Bones[Of[k] * Known + Is] : Up < 0 ? Rest[i] : RestLocal[i] * Key[k][Up];
            By[k] = Up < 0 ? Key[k][i] : Key[k][i].GetRelativeTransform(Key[k][Up]);
        }
        Into[i].Blend(By[1], By[2], Part);
        const float T = Part, T2 = T * T, T3 = T2 * T, W0 = (-T3 + 2 * T2 - T) / 2, W2 = (-3 * T3 + 4 * T2 + T) / 2, W3 = (T3 - T2) / 2;
        const FQuat Mid = By[1].GetRotation(), Un = Mid.Inverse();
        FVector Turned_ = FVector::ZeroVector, Moved = FVector::ZeroVector; bool bFar = false;
        for (const TPair<int32, float>& One : {TPair<int32, float>(0, W0), TPair<int32, float>(2, W2), TPair<int32, float>(3, W3)})
        {
            FQuat Q = Un * By[One.Key].GetRotation(); Q.EnforceShortestArcWith(FQuat::Identity);
            const FVector V = Q.ToRotationVector(); bFar |= V.Size() > 1.4;
            Turned_ += V * One.Value; Moved += (By[One.Key].GetLocation() - By[1].GetLocation()) * One.Value;
        }
        if (!bFar) { Into[i].SetRotation((Mid * FQuat::MakeFromRotationVector(Turned_)).GetNormalized()); Into[i].SetLocation(By[1].GetLocation() + Moved); }
    }
    };
    Sample(At, Local);
    if (bBlend)
    {
        // The pose he was in and its speed die out together over the new movement, which has a speed of its own.
        const float Rate = Now->Travels() ? Speed / FMath::Max(Now->Stride, 1.f) * (Backing > 0 ? -1 : 1) : Now->bLoop || !bDone ? 1 / FMath::Max(Now->Seconds, .05f) : 0;
        auto Ago = [&](float Back) { const float When = At - Rate * Back; return Now->bLoop ? FMath::Frac(When + 1) : FMath::Clamp(When, 0.f, 1.f); };
        TArray<FTransform> Was, Prior; Sample(Ago(Seconds), Was); Sample(Ago(Seconds + Lasted), Prior);
        const bool bKept = bSoft && Former.Num() == Count && Lasted > 0;
        for (int32 i = 0; i < Count; ++i) Seams[i].Begin(Joints[i], bKept ? Former[i] : Joints[i], bSoft ? Was[i] : Local[i], bKept ? Prior[i] : bSoft ? Was[i] : Local[i], bKept ? Lasted : 0);
    }
    Former = Joints; Lasted = Seconds;
    bBlend = false;
    TArray<FTransform> Bones; Bones.SetNum(Count);
    for (int32 i = 0; i < Count; ++i)
    {
        Seams[i].Step(bSoft ? 1.9f : 1.43f, bSoft ? .85f : 1, Seconds);
        Joints[i] = Seams[i].Over(Local[i]);
        Bones[i] = Parents[i] < 0 ? Joints[i] : Joints[i] * Bones[Parents[i]];
    }
    FVector Goals[Paws]; FQuat Held[Paws];
    static const FVector Soles[Paws] = {{3.1, 14.6, .5}, {-3.1, 14.6, .5}, {3.5, -11.2, .5}, {-3.5, -11.2, .5}};
    if (bPath)
    {
        const TArray<FTransform> Flat = Bones;
        for (int32 i = 0; i < Count; ++i)
        {
            const float Y = Parents[i] < 0 ? 0 : Flat[Pivot[i]].GetLocation().Y;
            const FStep Point = Along(Ahead - Y);
            Bones[i] = (Flat[i] * FTransform(FVector(0, -Y, 0)) * Placed(Point.Place, Spot.Z, Point.Heading)).GetRelativeTransform(Here);
        }
        // Each leg keeps its length: it swings from the hip while its paw stays on the path.
        for (int32 p = 0; p < Paws; ++p)
        {
            const int32 Joint = Bone(Tip[p]);
            if (Joint < 0) continue;
            const FVector Flat_ = Flat[Joint].TransformPosition(Rest[Joint].InverseTransformPosition(Soles[p]));
            const FStep Point = Along(Ahead - Flat_.Y);
            Goals[p] = Placed(Point.Place, Spot.Z, Point.Heading).TransformPosition(FVector(Flat_.X, 0, Flat_.Z));
        }
        Bent = Bones;
    }
    for (int32 p = 0; p < Paws; ++p)
    {
        const int32 Joint = Bone(Tip[p]), End = Bone(Limb[p][2]);
        if (End >= 0) Held[p] = Bones[End].GetRotation();
        if (!bPath && Joint >= 0) Goals[p] = Here.TransformPosition(Bones[Joint].TransformPosition(Rest[Joint].InverseTransformPosition(Soles[p])));
    }
    const Soft::FState Felt = Feel();
    // A stride at a run comes as often as a loose tail swings, and would wind it up: the faster he goes, the firmer he carries it.
    Firm = FMath::FInterpTo(Firm, Felt.Work, Seconds, Felt.Work > Firm ? 9 : 2);
    Layer.Tail.HzRoot = 7 + 5 * Firm; Layer.Tail.HzTip = 3.2f + 5 * Firm; Layer.Tail.ZRoot = .75f + .25f * Firm; Layer.Tail.ZTip = .68f + .4f * Firm;
    // The clips hold it out behind him at a trot and a run with a small swing against his hips. His muscles keep it near that line.
    Trails = FMath::FInterpTo(Trails, Walking() || Now->Steps() ? FMath::GetMappedRangeValueClamped(FVector2f(45, 110), FVector2f(0, 1), Speed) : 0.f, Seconds, Speed > 60 ? 6 : 2.5f);
    Keyed = FMath::FInterpTo(Keyed, Now->Toy.Num() && !bDone ? 1.f : 0.f, Seconds, 7);
    Layer.Tail.Held = FMath::Max(Trails, .6f * Keyed);
    Stir(Bones, Seconds);
    if (bSoft) Layer.Under(Bones, Here, Felt, Seconds);
    PlacePaws(Bones, Here, Goals, Held, Seconds);
    Life(Bones, Seconds);
    {
        const bool bRests = (Posture == TEXT("loaf") || Posture == TEXT("lie") || Posture == TEXT("side") || Posture == TEXT("back")) && Now->bLoop;
        // He opens them wide only for a fright, a hunt or a leap.
        const FString Playing = Now->Name.ToString(); bool bWide = Now->Toy.Num() > 0; for (const TCHAR* Word : {TEXT("startle"), TEXT("pounce"), TEXT("stalk"), TEXT("bat_"), TEXT("toy_"), TEXT("jump"), TEXT("crouch"), TEXT("chatter"), TEXT("hiss"), TEXT("react")}) bWide |= Playing.StartsWith(Word);
        Lids.Step(Bones, Rest, [this](const TCHAR* Name) { return Bone(Name); }, bRests ? (Posture == TEXT("loaf") ? 2.f : 1.f) : 0.f, FMath::Min(Petted, 1.f), FMath::Clamp(Annoyed + (Touched < .6f && Petted < .3f ? 1.f : 0.f), 0.f, 1.f), bWide ? 0.f : FMath::GetMappedRangeValueClamped(FVector2f(90, 220), FVector2f(1, .3f), Speed), Seconds);
        FString Made; if (FParse::Value(FCommandLine::Get(), TEXT("-Face="), Made, false)) Pose(Bones, Made);      // -Face=lids,jaw,pitch,slide holds his face for a picture
        if (const int32 Head = Bone(TEXT("head")); Head >= 0) Portrait = Rest[Head].Inverse() * Bones[Head] * Here;
    }
    if (bSoft)
    {
        const int32 End = Layer.M.Tail[8]; const FVector Meant = End < 0 ? FVector::ZeroVector : Bones[End].TransformPosition(Layer.TailTip);
        Layer.Over(Bones, Here, Felt, [this](double X, double Y) { return Slope(FVector2D(X, Y)); }, Seconds);
        float Curl = 0;
        if (End >= 0) { const Soft::FTail& T = Layer.Tail; for (int32 i = 1; i < 9; ++i) Curl += FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float((T.P[i] - T.P[i - 1]).GetSafeNormal() | (T.P[i + 1] - T.P[i]).GetSafeNormal()), -1.f, 1.f))); }
        if (Curl > WorstCurl) { WorstCurl = Curl; CurlAt = FString::Printf(TEXT("%s at %.2f, %.2f s"), *Now->Name.ToString(), At, Clock); }
        // The sigh fills him further than a breath.
        if (Twitch.Sigh >= 0 && Twitch.Sigh < 2.5f) for (const int32 Joint : {Layer.M.Belly, Layer.M.Chest}) if (Joint >= 0) Bones[Joint].SetScale3D(Bones[Joint].GetScale3D() * (1 + .024f * FMath::Square(FMath::Sin(Twitch.Sigh / 2.5f * PI))));
        const float Swung = End < 0 ? 0 : (Bones[End].TransformPosition(Layer.TailTip) - Meant).Size();
        if (Swung > WorstTail) { WorstTail = Swung; TailAt = FString::Printf(TEXT("%s at %.2f, %.2f s"), *Now->Name.ToString(), At, Clock); }
    }
    // His face never touches a ledge: he lifts it over the edge, or draws his head back.
    if (const int32 Head = Bone(TEXT("head")); Head >= 0)
    {
        const FVector Muzzle = Rest[Head].InverseTransformPosition(FVector(0, 30.5f, 29.5f));
        const FVector Side = (Bones[Head].GetRotation() * Rest[Head].GetRotation().Inverse()).RotateVector(FVector::ForwardVector);
        auto Raised = [&](TArray<FTransform>& On_, float Degrees) { for (const TCHAR* Name : {TEXT("neck1"), TEXT("neck2"), TEXT("head")}) if (Bone(Name) >= 0) Turn(On_, Bone(Name), FQuat(Side, FMath::DegreesToRadians(Degrees * (Name[0] == 'h' ? -.1f : .55f)))); };
        float Need = 0;
        if (Into(Here.TransformPosition(Bones[Head].TransformPosition(Muzzle)), 7) > 0)
            for (Need = 6; Need < 48; Need += 6) { TArray<FTransform> Tried = Bones; Raised(Tried, Need); if (Into(Here.TransformPosition(Tried[Head].TransformPosition(Muzzle)), 6) <= 0) break; }
        FaceUp = FMath::FInterpTo(FaceUp, Need, Seconds, Need > FaceUp ? 9 : 2);
        if (FaceUp > .1f) Raised(Bones, FaceUp);
        const float Deep = Into(Here.TransformPosition(Bones[Head].TransformPosition(Muzzle)), 4.2f);
        if (Deep > WorstFace) { WorstFace = Deep; FaceAtLedge = FString::Printf(TEXT("%s at %.2f, %.2f s"), *Now->Name.ToString(), At, Clock); }
    }
    // Last of all, his paws, legs and body are fitted to the ground.
    const FTransform Stands = Plant(Bones, Here, Seconds);
    if (const int32 Head = Bone(TEXT("head")); Head >= 0) Portrait = Rest[Head].Inverse() * Bones[Head] * Stands;
    Measure(Bones, Stands, Seconds);
    if (UStripesAnim* Anim = Cast<UStripesAnim>(Body->GetAnimInstance())) Anim->Pose = MoveTemp(Bones);
}

/** Before his paws are placed: a turn of the head reaches his chest, and he shifts his weight. */
void AStripes::Stir(TArray<FTransform>& Bones, float Seconds)
{
    const bool bAsleep = Posture == TEXT("sleep") && Now->bLoop, bLow = Posture != TEXT("stand") && Posture != TEXT("sit") && Posture != TEXT("crouch");
    const bool bStands = Posture == TEXT("stand");
    Twitch.Step(Seconds, Calm > .45f || bAsleep, bAsleep, bLow, Speed > 0, Posture == TEXT("sit"));
    const float Turned_ = Twitch.Chest.Step((bStands ? .36f : .25f) * Twitch.Yaw.X * Calm * (bLow ? .4f : 1), 1.1f, .9f, Seconds);
    for (const TCHAR* Name : {TEXT("lumbar2"), TEXT("thorax1"), TEXT("thorax2")}) if (Bone(Name) >= 0) Turn(Bones, Bone(Name), FQuat(FVector::UpVector, FMath::DegreesToRadians(Turned_ / 3)));
    // His weight: hips over one leg and then the other, chest after them, the hip he takes it off a little lower. Before a leap it goes back and down.
    const float Loose = bLow ? 0 : Calm; const FVector Over(Twitch.Sway.X * Loose, Twitch.Lean.X * Loose, 0);
    for (FTransform& T : Bones) T.AddToTranslation(Over);
    if (const int32 Hips = Bone(TEXT("pelvis")), Loin = Bone(TEXT("lumbar1")); Hips >= 0 && Loin >= 0)
    {
        Turn(Bones, Hips, FQuat(FVector::RightVector, FMath::DegreesToRadians(-1.6f * Twitch.Sway.X * Loose)));
        Turn(Bones, Loin, FQuat(FVector::UpVector, -(Twitch.Fore.X - Twitch.Sway.X) * Loose / 20) * FQuat(FVector::RightVector, FMath::DegreesToRadians(1.1f * Twitch.Sway.X * Loose)));
    }
    // A sigh: one deep breath, then none for a moment. It begins as a breath does.
    if ((Twitch.NextSigh -= Seconds) < 0 && Layer.Breath.Phase < .05) { Twitch.NextSigh = Twitch.In(60, 180); if (Calm > .8f || bAsleep) { Twitch.Sigh = 0; Twitch.Said = TEXT("sigh"); } }
    if (!Twitch.Said.IsEmpty() && (Orders.Num() || Take.Num())) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f small: %s"), Clock, *Twitch.Said);
    Twitch.Said.Reset();
    if (Twitch.Sigh >= 0) Layer.Breath.Phase = FMath::Min(Twitch.Sigh / 2.5f, .995f);
}

void AStripes::Loosen()
{
    FParse::Bool(FCommandLine::Get(), TEXT("-Soft="), bSoft);
    Soft::FMapping& M = Layer.M;
    Layer.Parents = Parents; Layer.Rest = Rest;
    Twitch.Own.Initialize(Dice().GetCurrentSeed() + 77); Layer.Dice = Twitch.Own;
    Twitch.NextEar = Twitch.In(.8f, 4); Twitch.NextTip = Twitch.In(2, 9); Twitch.NextSway = Twitch.In(.1f, .8f); Twitch.NextRipple = Twitch.In(20, 150); Twitch.NextSigh = Twitch.In(20, 120); NextLook = Twitch.In(.5f, 3);
    auto Set = [this](int32& To, const TCHAR* Name) { To = Bone(Name); };
    Set(M.Pelvis, TEXT("pelvis")); Set(M.Withers, TEXT("withers")); Set(M.Neck1, TEXT("neck1")); Set(M.Neck2, TEXT("neck2")); Set(M.Head, TEXT("head"));
    Set(M.Lumbar1, TEXT("lumbar1")); Set(M.Lumbar2, TEXT("lumbar2")); Set(M.Thorax1, TEXT("thorax1")); Set(M.Thorax2, TEXT("thorax2"));
    Set(M.Belly, TEXT("belly")); Set(M.Chest, TEXT("chest"));
    for (int32 i = 0; i < 9; ++i) Set(M.Tail[i], *FString::Printf(TEXT("tail%d"), i + 1));
    if (M.Pelvis < 0 || M.Withers < 0 || M.Head < 0) { bSoft = false; return; }
    if (M.Tail[8] >= 0) Layer.TailTip = Rest[M.Tail[8]].InverseTransformPosition(2 * Rest[M.Tail[8]].GetLocation() - Rest[M.Tail[7]].GetLocation());
    static const float Thick[9] = {3.8f, 3.6f, 3.4f, 3.1f, 2.7f, 2.6f, 2.4f, 2.2f, 1.9f};      // Half his furred tail.
    for (int32 i = 0; i < 9; ++i) Layer.RadTail[i] = Thick[i];
    for (const TPair<FName, int32>& Each : Index) { Soft::FMapping::FHung Hung; Hung.Bone = Each.Value; if (Soft::Hang(Each.Key.ToString(), Hung)) M.Hung.Add(Hung); }
    for (const TCHAR* Side : {TEXT("l"), TEXT("r")})
    {
        auto Of = [&](const TCHAR* Name) { return Bone(*FString::Printf(TEXT("%s_%s"), Name, Side)); };
        const int32 Thigh = Of(TEXT("thigh")), Shin = Of(TEXT("shin")), Foot = Of(TEXT("foot")), Toes = Of(TEXT("toes"));
        if (Thigh >= 0 && Shin >= 0 && Foot >= 0 && Toes >= 0) { M.Legs.Add({Thigh, Shin, 4.2f}); M.Legs.Add({Shin, Foot, 1.9f}); M.Legs.Add({Foot, Toes, 1.3f}); }
    }
}

/** What the soft layer needs to know of this frame. */
Soft::FState AStripes::Feel() const
{
    Soft::FState S; S.Life = 1 - Keyed;
    for (int32 p = 0; p < Paws; ++p) S.bDown[p] = bDone || Now->Holds(p, At);
    S.Pace = Speed; S.Calm = Calm; S.bAsleep = Posture == TEXT("sleep") && Now->bLoop;
    const FString Name = Now->Name.ToString();
    S.Work = Name.Contains(TEXT("jump")) || Name.Contains(TEXT("pounce")) ? 1.f : FMath::GetMappedRangeValueClamped(FVector2f(0, 226), FVector2f(0, 1), Speed);
    const bool bLow = Posture != TEXT("stand") && Posture != TEXT("sit") && Posture != TEXT("crouch");
    S.Tone = !Now->bLoop ? 1.f : S.bAsleep ? .45f : bLow ? .75f : 1.f;
    return S;
}

/** His face held still, to look at it: how shut his eyes are, degrees of jaw, degrees and mm of tongue. */
void AStripes::Pose(TArray<FTransform>& Bones, const FString& Made)
{
    TArray<FString> V; Made.ParseIntoArray(V, TEXT(",")); V.SetNum(4);
    const int32 Head = Bone(TEXT("head")), Chin = Bone(TEXT("jaw")), Tongue = Bone(TEXT("tongue")); if (Head < 0 || Chin < 0 || Tongue < 0) return;
    const FQuat Is = Bones[Head].GetRotation() * Rest[Head].GetRotation().Inverse();
    auto Down = [](float Degrees, const FVector& About) { return FTransform(-About) * FTransform(FQuat(FVector::ForwardVector, FMath::DegreesToRadians(-Degrees))) * FTransform(About); };
    const FTransform Skull = Rest[Head].Inverse() * Bones[Head], Opened = Down(FCString::Atof(*V[1]), Rest[Chin].GetLocation());
    Bones[Chin] = Rest[Chin] * Opened * Skull; Bones[Tongue] = Rest[Tongue] * Down(FCString::Atof(*V[2]), Rest[Tongue].GetLocation()) * FTransform(FVector(0, FCString::Atof(*V[3]) * .1f, 0)) * Opened * Skull;
    for (const TCHAR* Name : {TEXT("lid_l"), TEXT("lid_r")}) if (const int32 Lid_ = Bone(Name); Lid_ >= 0) Bones[Lid_].SetRotation(Is * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(-FCString::Atof(*V[0]))) * Rest[Lid_].GetRotation());
    FLids Pinned; Pinned.Step(Bones, Rest, [this](const TCHAR* Name) { return Bone(Name); }, 0, 0, 1, 0, 0);
}

/** Small life over any movement: glances, ears, breath, blinks and being touched. */
void AStripes::Life(TArray<FTransform>& Bones, float Seconds)
{
    const bool bAsleep = Posture == TEXT("sleep"), bHold = Now->IsHold() && (Now->Has(TEXT("idle")) || Now->Name.ToString().StartsWith(Posture.ToString()));
    const bool bFree = (bHold || (Walking() && Speed <= 0) || bDone || Settled()) && !bAsleep && Posture != TEXT("back");
    Calm = FMath::FInterpTo(Calm, bFree ? 1.f : 0.f, Seconds, 3);
    Touched += Seconds; Petted = FMath::Max(0.f, Petted - Seconds * .12f); Annoyed = FMath::Max(0.f, Annoyed - Seconds * .1f);
    NextLook -= Seconds; NextBlink -= Seconds; Blink += Seconds;
    const FVector Eye = GetActorTransform().InverseTransformPosition(Camera->GetComponentLocation() - FVector(0, 0, Lean.Z));
    // Where a movement works his ears or his lids itself, chance keeps out of it.
    if (!Now->bLoop && !bDone && Now->bEars) Twitch.NextEar = FMath::Max(Twitch.NextEar, .6f);
    if (!Now->bLoop && !bDone && (Now->bLids || Keyed > .1f)) NextBlink = FMath::Max(NextBlink, .5f);
    if (NextLook < 0)
    {
        // Mostly he shifts his gaze a little, sometimes to somewhere else in the room, often to whoever is watching.
        const bool bLow = Posture != TEXT("stand") && Posture != TEXT("sit");
        const bool bStands = Posture == TEXT("stand");
        NextLook = bStands ? FMath::Clamp(Twitch.Uneven(1.9f, .45f), .8f, 3.4f) : FMath::Clamp(Twitch.Uneven(bLow ? 4.6f : 3.f, .8f), .7f, 23.f);
        const float You = FMath::RadiansToDegrees(FMath::Atan2(-Eye.X, Eye.Y)), Kind = Twitch.Own.FRand();
        if (Twitch.Alert > 0 && bStands) { LookTo = (LookTo > 0 ? -1 : 1) * Twitch.In(22, 46); NodTo = Twitch.In(-10, 9); }        // Somewhere new: he looks round it.
        else if (Kind < .45f) { LookTo = FMath::Clamp(LookTo + Twitch.Side() * Twitch.In(4, 13), -46.f, 46.f); NodTo = FMath::Clamp(NodTo + Twitch.Side() * Twitch.In(1, 5), -13.f, 10.f); }
        else if (Kind < .7f && FMath::Abs(You) < 100) { LookTo = FMath::Clamp(You, -52.f, 52.f); NodTo = Twitch.In(4, 10); }
        else { LookTo = Twitch.In(-46, 46); NodTo = Twitch.In(-12, 8); }
        if (bFilming && LookTo > 0) LookTo *= .35f;      // The film camera is on his left: his face stays in the picture.
    }
    if (NextBlink < 0)
    {
        // Half of them close his eyes only part of the way, slowly.
        NextBlink = FMath::Clamp(Twitch.Uneven(4.5f, .6f), 1.2f, 16.f); Blink = 0;
        const float Kind = Twitch.Own.FRand();
        if (Kind < .45f) { BlinkMuch = Twitch.In(.15f, .4f); BlinkLength = Twitch.In(.13f, .47f); BlinkBack = Twitch.In(.2f, 1); }
        else if (Kind < .62f) { BlinkMuch = 1; BlinkLength = .34f; BlinkBack = .6f; }
        else { BlinkMuch = 1; BlinkLength = .1f; BlinkBack = .18f; }
        // Half blinks come in clusters: about half the time another follows soon. None starts before the last one has opened.
        const float Open = BlinkLength + .06f + BlinkBack;
        NextBlink = Kind < .45f && Twitch.In(0, 1) < .5f ? Open + Twitch.In(.1f, .9f) : FMath::Max(NextBlink, Open + .1f);
    }
    float Aside = LookTo, Up = NodTo, ArchTo = 0, TailTo = 0, Swish = 0;
    if (Touched < (Region == TEXT("tail") ? 2.6f : 1.6f))
    {
        // He answers where he was touched.
        const float Side = TouchSide;
        if (Region == TEXT("head")) { Aside = 16 * Side; Up = 12; }
        else if (Region == TEXT("ear")) { Aside = -14 * Side; Up = -6; }
        else if (Region == TEXT("back")) { ArchTo = Petted > .5f ? 1 : -.6f; TailTo = Petted > .5f ? 1 : 0; Aside = 26 * Side; }
        else if (Region == TEXT("rump")) { ArchTo = .7f; TailTo = 1; }
        else if (Region == TEXT("tail")) { Aside = 78 * Side; Up = -10; Swish = 2.2f; }
        else if (Region == TEXT("belly")) { Aside = 24 * Side; Up = -16; }
        else if (Region == TEXT("paw")) { Aside = 18 * Side; Up = -18; }
        NextLook = FMath::Max(NextLook, .4f);
    }
    // Before a leap he looks up at where he means to land.
    const bool bAims = Crossing.bJump && Crossing.Rise > 0 && ((Crossing.Mark - FVector2D(Spot)) | Dir(Crossing.Heading)) < 45;
    if (bAims) { Aside = FMath::Clamp(FMath::RadiansToDegrees(FMath::FindDeltaAngleRadians(Facing, Crossing.Heading)), -30.f, 30.f); Up = 11; NextLook = FMath::Max(NextLook, 1.f); }
    // His eyes and head are on his toy as he goes for it, and lead any turn on the spot.
    const FVector Quarry = Hunt.bPost ? Post->GetActorLocation() + FVector(0, 0, 45) : Toy ? Toy->Is.Place : FVector::ZeroVector;
    const bool bHunts = Hunt.Clip && (Toy || Hunt.bPost) && FVector::Dist2D(Quarry, Spot) < 150;
    if (bHunts || Swing != 0)
    {
        const FVector To = bHunts ? GetActorTransform().InverseTransformPosition(Quarry) : FVector::ZeroVector;
        const float Where = bHunts ? FMath::RadiansToDegrees(FMath::Atan2(-To.X, To.Y)) : FMath::RadiansToDegrees(Swing);
        Aside = FMath::Abs(Where) > 100 && Swing != 0 ? 46 * FMath::Sign(Swing) : FMath::Clamp(Where, -46.f, 46.f); Up = bHunts ? (Hunt.bPost ? 6 : -13) : -3; NextLook = FMath::Max(NextLook, .4f);
    }
    if (Annoyed > 2) Swish = FMath::Max(Swish, 1.2f);
    Lash = FMath::FInterpTo(Lash, Swish * Calm, Seconds, 3.5f);
    const bool bGoing = (Walking() || Now->Steps()) && Speed > 0;
    // Walking, he still looks about a little.
    Free_ = FMath::FInterpTo(Free_, bAims ? 1.f : bGoing && Speed < 60 ? .4f : Calm, Seconds, 4);
    if (FVector2D::Distance(Regard, FVector2D(Aside, Up)) > .5f) { Regard = FVector2D(Aside, Up); Twitch.Look(Aside, Up, Touched > 2.6f && Twitch.Own.FRand() < .25f + .35f * Tired + (Posture == TEXT("stand") ? .2f : 0)); }
    Lead = FMath::FInterpTo(Lead, bGoing ? FMath::Clamp(FMath::RadiansToDegrees(Bend) * 9, -24.f, 24.f) : 0.f, Seconds, 3.2f);
    // Ears and eyes go first, the head follows, and last a part of the turn passes into his chest.
    const float Looked = Look;
    Look = Lead * (1 - Calm) + Twitch.Head.Step(Twitch.Yaw.X, 5, 1, Seconds) * Free_;
    Gaze = FMath::FInterpTo(Gaze, FMath::Clamp((Aside - Twitch.Yaw.X) * Free_, -16.f, 16.f), Seconds, 22);
    Nod = Twitch.Up.Step(Twitch.Nod.X, 5, 1, Seconds) * Free_;
    // Between glances it is never quite parked.
    if (Posture == TEXT("stand")) { Look += 3.2f * Calm * Soft::Drift(Clock, .3f, 41); Nod += 2.2f * Calm * Soft::Drift(Clock, .34f, 42); }
    // Measuring a leap his head goes up and down while his eyes stay on it.
    const float Listen = FMath::Clamp((Twitch.Yaw.To - Twitch.Yaw.X) * 1.3f * Free_, -34.f, 34.f) - FMath::Clamp((Look - Looked) / FMath::Max(Seconds, .001f) * .03f, -6.f, 6.f);
    Arch = FMath::FInterpTo(Arch, ArchTo * Calm, Seconds, 4); TailUp = FMath::FInterpTo(TailUp, TailTo * Calm, Seconds, 3);
    auto Tilt = [&](const TCHAR* Name, const FVector& Axis, float Degrees) { const int32 Joint = Bone(Name); if (Joint >= 0 && FMath::Abs(Degrees) > .01f) Turn(Bones, Joint, FQuat(Axis, FMath::DegreesToRadians(Degrees))); };
    for (const TCHAR* Name : {TEXT("neck1"), TEXT("neck2"), TEXT("head")}) { Tilt(Name, FVector::UpVector, (Look - Twitch.Chest.X) / 3); Tilt(Name, FVector::ForwardVector, Nod / 3); }
    // His clips hold his face nearly level, which pushes his brow out in front. In photos 36, 53 and 6 his nose hangs well below his eyes. He carries it
    // so whenever his face has nothing to touch and no ledge to clear.
    if (const int32 Skull = Bone(TEXT("head")); Skull >= 0)
    {
        const FQuat Is = Bones[Skull].GetRotation() * Rest[Skull].GetRotation().Inverse();
        const float Level = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(Is.RotateVector(FVector::RightVector).Z), -1.f, 1.f)));
        bool bBusy = bAsleep || Posture == TEXT("back") || Posture == TEXT("side") || Posture == TEXT("toy") || Now->Toy.Num() > 0 || Crossing.Clip;
        for (const TCHAR* Tag : {TEXT("wash"), TEXT("play"), TEXT("toy"), TEXT("post"), TEXT("eat"), TEXT("drink"), TEXT("scratch"), TEXT("affection"), TEXT("jump"), TEXT("climb"), TEXT("roll"), TEXT("yawn")}) bBusy |= Now->Has(Tag);
        Carry = FMath::FInterpTo(Carry, bBusy ? 0.f : FMath::Clamp(Level + 8, 0.f, 10.f), Seconds, 3);
        const FVector Across = Is.RotateVector(FVector::ForwardVector);
        Tilt(TEXT("neck2"), Across, -.3f * Carry); Tilt(TEXT("head"), Across, -.7f * Carry);
        for (const TCHAR* Name : {TEXT("eye_l"), TEXT("eye_r")}) Tilt(Name, Across, .8f * Carry);      // and looks out from under his brow
    }
    // A hand along his back: it rises to meet it, or dips away.
    if (FMath::Abs(Arch) > .01f) for (const TCHAR* Name : {TEXT("belly"), TEXT("lumbar2"), TEXT("thorax1"), TEXT("lumbar1")}) { const int32 Joint = Bone(Name); if (Joint >= 0) Bones[Joint].AddToTranslation(FVector(0, 0, Arch * 1.1f)); }

    const int32 Head = Bone(TEXT("head"));
    const FQuat HeadIs = Head >= 0 ? Bones[Head].GetRotation() * Rest[Head].GetRotation().Inverse() : FQuat::Identity;
    const FVector Above = HeadIs.RotateVector(FVector::UpVector);
    const TCHAR* Ears[] = {TEXT("ear_l"), TEXT("ear_r")};
    for (int32 i = 0; i < 2; ++i)
    {
        Twitch.Lead[i] = FMath::FInterpTo(Twitch.Lead[i], Listen, Seconds, 16);
        const float Flat = FMath::Clamp(Annoyed - 1.5f, 0.f, 1.5f) * 12;
        // However much asks for it at once, an ear only turns so far on its root, and comes to the end of it softly.
        const float Side_ = i ? 1.f : -1.f, Home = Now->bEars ? 14.f : 28.f; float Asked = (Twitch.Ear[i].X + 2 * Soft::Drift(Clock, .5f, 20 + i)) * (1 - Keyed) + Flat + Twitch.Lead[i] * Side_;
        FParse::Value(FCommandLine::Get(), i ? TEXT("-EarR=") : TEXT("-EarL="), Asked);      // holds an ear for a picture
        const float Most = Asked > 0 ? 15.f : 36.f;      // Outward the root opens sooner.
        Tilt(Ears[i], Above, (Home + Most * FMath::Tanh(Asked / Most)) * Side_);
        // They lie back a little: bolt upright, all that shows from above is a thin rim that looks like a shut eye.
        Tilt(Ears[i], HeadIs.RotateVector(FVector::ForwardVector), 15);
    }
    for (const TCHAR* Name : {TEXT("eye_l"), TEXT("eye_r")}) Tilt(Name, Above, Gaze);

    const FQuat Hips = Bone(TEXT("pelvis")) >= 0 ? Bones[Bone(TEXT("pelvis"))].GetRotation() * Rest[Bone(TEXT("pelvis"))].GetRotation().Inverse() : FQuat::Identity;
    for (int32 i = 1; i <= 9; ++i)
    {
        const FString Name = FString::Printf(TEXT("tail%d"), i);
        const float Idle = Walking() && !bSoft ? (1.1f + .55f * i) * FMath::Sin(Clock * 1.15f - .5f * i) * Calm : 0;
        Tilt(*Name, FVector::UpVector, Idle + Lash * (1 + i * .9f) * FMath::Sin(Clock * 5.5f - .55f * i));
        // Only the outer half of his tail flicks. Lying down he lifts it and lets it drop.
        if (i > 4) { Tilt(*Name, FVector::UpVector, Twitch.Tip.X / 5); if (Twitch.Lift.X > .1f && Bone(*Name) >= 0) { const FVector Out = Bones[Bone(*Name)].GetLocation() - Bones[Bone(*FString::Printf(TEXT("tail%d"), i - 1))].GetLocation(); Tilt(*Name, (Out ^ FVector::UpVector).GetSafeNormal(), Twitch.Lift.X * (i == 5 ? .5f : .2f)); } }
        if (TailUp > .01f) Tilt(*Name, Hips.RotateVector(FVector::ForwardVector), TailUp * (i < 4 ? -17 : -3));
    }
    // A ledge behind him: he carries his tail over it instead of through it.
    auto Raise = [&](TArray<FTransform>& On_, float Much) { for (int32 i = 1; i <= 4; ++i) { const int32 Joint = Bone(*FString::Printf(TEXT("tail%d"), i)); if (Joint >= 0) Turn(On_, Joint, FQuat(Hips.RotateVector(FVector::ForwardVector), FMath::DegreesToRadians(-20 * Much))); } };
    float Lift = 1;
    for (const float Try : {0.f, .25f, .5f, .75f})
    {
        TArray<FTransform> Tried = Bones; if (Try > 0) Raise(Tried, Try);
        bool bHits = false;
        for (int32 i = 3; i <= 9 && !bHits; ++i) { const int32 Joint = Bone(*FString::Printf(TEXT("tail%d"), i)); if (Joint < 0) continue; const FVector P = GetActorTransform().TransformPosition(Tried[Joint].GetLocation()); bHits = Ground(FVector2D(P)) > P.Z + 1; }
        if (!bHits) { Lift = Try; break; }
    }
    TailClear = FMath::FInterpTo(TailClear, Lift, Seconds, Lift > TailClear ? 7 : 1.5f);
    if (TailClear > .01f) Raise(Bones, TailClear);

    // Skin that shivers from his shoulders to his rump.
    if (Twitch.Ripples > 0) for (const TCHAR* Name : {TEXT("thorax2"), TEXT("thorax1"), TEXT("lumbar2"), TEXT("lumbar1")}) { const int32 Joint = Bone(Name); if (Joint >= 0) Bones[Joint].AddToTranslation(FVector(0, 0, Twitch.Shaken(10 - Rest[Joint].GetLocation().Y))); }
    // Asleep his paws twitch.
    for (int32 p = 0; p < Paws; ++p) if (FMath::Abs(Twitch.Paw[p].X) > .05f) Tilt(Tip[p], FVector::ForwardVector, Twitch.Paw[p].X);

    const float Breath = .5f - .5f * FMath::Cos(Clock * 2 * PI / (bAsleep ? 3.6f : 2.6f));
    if (!bSoft) for (const TCHAR* Name : {TEXT("belly"), TEXT("chest")}) { const int32 Joint = Bone(Name); if (Joint >= 0) Bones[Joint].SetScale3D(Bones[Joint].GetScale3D() * (1 + .028f * Breath)); }

    // Laying the face of one clip over the body of another.
    auto Wear = [&](const FStripesClip* Clip, float Time, float Weight, bool bLids)
    {
        if (!Clip || Head < 0 || Clip->Map[Head] < 0) return;
        const FTransform Skull = Rest[Head] * Clip->Bone(Time, Clip->Map[Head]);
        for (int32 i = Head + 1; i < Bones.Num(); ++i)
        {
            if (Pivot[i] != Head || Clip->Map[i] < 0 || Index.FindKey(i)->ToString().StartsWith(TEXT("lid")) != bLids) continue;
            if (!bLids && !Clip->bEars && Index.FindKey(i)->ToString().StartsWith(TEXT("ear"))) continue;
            FTransform To = (Rest[i] * Clip->Bone(Time, Clip->Map[i])).GetRelativeTransform(Skull) * Bones[Head];
            FTransform Mix; Mix.Blend(Bones[i], To, Weight); Bones[i] = Mix;
        }
    };
    if (Face)
    {
        const float Was = FaceAt; FaceAt += Seconds / FMath::Max(Face->Seconds, .1f);
        for (const TPair<float, FName>& Event : Face->Events) if (Event.Key >= Was && Event.Key < FaceAt) Heard(Event.Value);
        const float Edge = FMath::Min(FaceAt, 1 - FaceAt) * Face->Seconds / .12f;
        // His head and neck go with the call: how far the clip has moved them, from wherever they are now.
        if (Head >= 0 && Face->Map[Head] >= 0)
        {
            const FQuat Start = Face->Bone(0, Face->Map[Head]).GetRotation(), Then = Face->Bone(FMath::Min(FaceAt, 1.f), Face->Map[Head]).GetRotation();
            const FQuat Third = FQuat::Slerp(FQuat::Identity, HeadIs * Start.Inverse() * Then * HeadIs.Inverse(), Smooth(Edge) / 3);
            for (const TCHAR* Name : {TEXT("neck1"), TEXT("neck2"), TEXT("head")}) if (Bone(Name) >= 0) Turn(Bones, Bone(Name), Third);
        }
        Wear(Face, FaceAt, Smooth(Edge), false); Wear(Face, FaceAt, Smooth(Edge), true);
        if (FaceAt >= 1) Face = nullptr;
    }
    if (Blink < BlinkLength + .06f + BlinkBack && !bAsleep && !Face && Keyed < .9f)
    {
        const float Shut = Blink < BlinkLength ? Smooth(Blink / BlinkLength) : 1 - Smooth((Blink - BlinkLength - .06f) / BlinkBack);
        const TArray<const FStripesClip*> Blinks = Library.All(TEXT("blink")); if (Blinks.Num()) Wear(Blinks[0], .5f, BlinkMuch * Shut * (1 - Keyed), true);
    }
}

/** Numbers for the tests: sliding, stretching, jerks and paws or joints under the floor. */
void AStripes::Measure(const TArray<FTransform>& Bones, const FTransform& Here, float Seconds)
{
    TArray<FVector> Place; Place.SetNum(Bones.Num());
    for (int32 i = 0; i < Bones.Num(); ++i) Place[i] = Here.TransformPosition(Bones[i].GetLocation());
    if (Last.Num() && (Swing != 0 || Orders.Num() || Taps.Num() || Take.Num()))
    {
        static const FVector Points[Paws] = {{3.1, 14.6, .5}, {-3.1, 14.6, .5}, {3.5, -11.2, .5}, {-3.5, -11.2, .5}};
        for (int32 p = 0; p < Paws; ++p)
        {
            const int32 Joint = Bone(Tip[p]);
            const FVector Now_ = Here.TransformPosition(Bones[Joint].TransformPosition(Rest[Joint].InverseTransformPosition(Points[p])));
            if (Feet[p].bLocked && Feet[p].Step < 0 && Feet[p].Lift <= 0) Feet[p].Slid = FMath::Max(Feet[p].Slid, float(FVector::Dist2D(Now_, Feet[p].Lock - Here.TransformVectorNoScale(FVector(0, Holds[p].Back, 0)))));
            if (Feet[p].Slid > WorstSlide + .05f) { WorstSlide = Feet[p].Slid; SlideAt = FString::Printf(TEXT("%s in %s at %.2f, speed %.0f, %.2f s"), Tip[p], *Now->Name.ToString(), At, Speed, Clock); }
            const int32 A = Bone(Limb[p][0]), B = Bone(Limb[p][1]), C = Bone(Limb[p][2]);
            for (const TPair<int32, int32>& L : {TPair<int32, int32>(A, B), TPair<int32, int32>(B, C), TPair<int32, int32>(C, Joint)})
            {
                const float Was = FVector::Dist(Rest[L.Key].GetLocation(), Rest[L.Value].GetLocation()), Off = FMath::Abs(FVector::Dist(Bones[L.Key].GetLocation(), Bones[L.Value].GetLocation()) / Was - 1) * 100;
                if (Off > WorstStretch) { WorstStretch = Off; StretchAt = FString::Printf(TEXT("%s in %s at %.2f"), *Index.FindKey(L.Value)->ToString(), *Now->Name.ToString(), At); }
            }
        }
        for (int32 i = 1; i < Place.Num(); ++i)
        {
            if (Before.Num())
            {
                const float Jolt = (Place[i] - 2 * Last[i] + Before[i]).Size();
                if (Jolt > WorstJolt) { WorstJolt = Jolt; JoltAt = FString::Printf(TEXT("%s in %s at %.2f, %.2f s"), *Index.FindKey(i)->ToString(), *Now->Name.ToString(), At, Clock); }
            }
            if (Counted % 4 == 0 && FMath::Abs(Now->Rise()) < 5)
            {
                const float Under_ = Ground(FVector2D(Place[i])) - float(Place[i].Z);
                if (Under_ > 1.5f && Ground(FVector2D(Place[i])) > Spot.Z + 3)
                {
                    // His side in something that stands beside him: how far it is to the open.
                    float Out = 20;
                    for (int32 k = 0; k < 16; ++k) for (float R = .5f; R < Out; R += .5f) if (Ground(FVector2D(Place[i]) + Dir(k * PI / 8) * R) <= Spot.Z + 3) { Out = R; break; }
                    if (Out > WorstSide) { WorstSide = Out; SideAt = FString::Printf(TEXT("%s in %s, %.2f s"), *Index.FindKey(i)->ToString(), *Now->Name.ToString(), Clock); }
                }
                if (Under_ > Deepest + .1f) { Deepest = Under_; DeepAt = FString::Printf(TEXT("%s in %s at %.0f,%.0f,%.0f, %.2f s"), *Index.FindKey(i)->ToString(), *Now->Name.ToString(), Spot.X, Spot.Y, Spot.Z, Clock); }
            }
        }
    }
    Before = Last; Last = MoveTemp(Place);
}

void AStripes::Report()
{
    UE_LOG(LogTemp, Display, TEXT("STRIPES total %.1f s: %d movements, %d refused, paw slide %.2f cm (%s), paws corrected by up to %.1f cm, leg bones stretched %.1f%% (%s), jolt %.2f cm (%s), face up to %.1f cm into a ledge (%s), off centre by %.2f of the picture (%s), deepest joint off the ledge moves %.1f cm under (%s), tail swings up to %.1f cm (%s) and curls %.0f degrees (%s), ends in %s at %.0f,%.0f,%.0f"),
        Clock, Moves, Refused, WorstSlide, *SlideAt, WorstReach, WorstStretch, *StretchAt, WorstJolt, *JoltAt, WorstFace, *FaceAtLedge, WorstAside, *AsideAt, Deepest, *DeepAt, WorstTail, *TailAt, WorstCurl, *CurlAt, *Posture.ToString(), Spot.X, Spot.Y, Spot.Z);
    UE_LOG(LogTemp, Display, TEXT("STRIPES sides: a joint up to %.1f cm into what stands beside him (%s)"), WorstSide, *SideAt);
    ReportPaws();
    if (Toy) UE_LOG(LogTemp, Display, TEXT("STRIPES toy: lies at %.0f,%.0f,%.0f, out of place by up to %.1f cm when he took hold, pressed up to %.1f cm into its core (%s), pushed %.0f cm by accident"), Toy->Is.Place.X, Toy->Is.Place.Y, Toy->Is.Place.Z, WorstOff, WorstCore, *CoreAt, Toy->Pushed);
}

void AStripes::EndPlay(const EEndPlayReason::Type Reason) { if (Now) Report(); Super::EndPlay(Reason); }

/**
 * Where a camera should look that only makes up for where he goes. He has some room to move in the picture before it stirs, so his
 * steps, nods and breaths pass over a still frame; past that it is drawn along. While he stays in one place it slowly comes to the middle of him.
 */
FVector AStripes::Loosely(const FVector& Middle, float Slack, float SlackUp, float Seconds)
{
    if (!bWatched) { Watched = Middle; bWatched = true; }
    const FVector2D Strayed(Middle - Watched); const float Gone = Strayed.Size(), Climbed = Middle.Z - Watched.Z;
    if (Gone > Slack) Watched += FVector(Strayed * (1 - Slack / Gone), 0);
    Watched.Z += FMath::Sign(Climbed) * FMath::Max(FMath::Abs(Climbed) - SlackUp, 0.f);
    if (Speed <= 0) Watched = FMath::VInterpTo(Watched, Middle, Seconds, .6f);
    return Watched;
}

void AStripes::Watch(float Seconds)
{
    FVector Aim = FVector::ZeroVector; int32 Of = 0;
    for (const TCHAR* Name : {TEXT("pelvis"), TEXT("withers"), TEXT("head")}) if (Bone(Name) >= 0 && Last.Num()) { Aim += Last[Bone(Name)]; ++Of; }
    if (!Of) return;
    // Most of the way it keeps up with him by itself, and trails a little when he sets off or hurries.
    Focus = Follow.Step(Loosely(Aim / Of - FVector(0, 0, 3), 9, 5, Seconds), .6f, 1, Seconds, .6f);
    Brisk = FMath::FInterpTo(Brisk, FMath::Abs(Speed), Seconds, 2);
    const float Far = Distance * (1 + Brisk * .0011f);
    // Room to see him: in front of walls, over the floor and never inside his coat.
    FCollisionQueryParams Query(NAME_None, false, this);
    FVector Eye = Focus; float Lift = 0;
    for (; Lift <= 50; Lift += 6)
    {
        const FVector Way = -FRotator(FMath::Max(Pitch - Lift, -80.f), Yaw, 0).Vector();
        FHitResult Hit;
        const bool bHit = GetWorld()->SweepSingleByChannel(Hit, Focus + FVector(0, 0, 6), Focus + Way * Far, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(4), Query) && !Hit.bStartPenetrating;
        Eye = bHit ? Hit.Location : Focus + Way * Far;
        if (!bHit || Hit.Distance > 60) break;
    }
    Eye.Z = FMath::Max(Eye.Z, double(Top(FVector2D(Eye))) + 5);
    for (int32 Try = 0; Try < 3; ++Try)
        for (const FVector& Joint : Last) { const FVector Off = Eye - Joint; if (Off.Size() < 24) Eye = Joint + (Off + FVector(0, 0, .1f)).GetSafeNormal() * 24; }
    Eye = Focus + Arm.Step(Eye - Focus, 2.9f, 1, Seconds, 0);
    Camera->SetWorldLocationAndRotation(Eye, (Focus - Eye).Rotation());
    // -Portrait=yaw,pitch,distance: a camera that stays with his face, for the pictures. 0 is right before him, 90 on his left.
    // Three more numbers aim it elsewhere on him (x to his left, y ahead, z up, cm, standing). More views, parted by a slash, follow half a second apart after the first second.
    if (FString Near; FParse::Value(FCommandLine::Get(), TEXT("-Portrait="), Near, false))
    {
        TArray<FString> Shots; Near.ParseIntoArray(Shots, TEXT("/")); TArray<FString> V; Shots[FMath::Clamp(FMath::FloorToInt((Clock - 1.f) * 2 + 1.01f), 0, Shots.Num() - 1)].ParseIntoArray(V, TEXT(",")); const bool bAimed = V.Num() > 5; V.SetNum(6); const float Round = FMath::DegreesToRadians(FCString::Atof(*V[0])), High = FMath::DegreesToRadians(FCString::Atof(*V[1]));
        const FVector At_ = Portrait.TransformPosition(bAimed ? FVector(FCString::Atof(*V[3]), FCString::Atof(*V[4]), FCString::Atof(*V[5])) : FVector(0, 28, 31.5)); FVector From = At_ + Portrait.TransformVectorNoScale(FVector(FMath::Sin(Round) * FMath::Cos(High), FMath::Cos(Round) * FMath::Cos(High), FMath::Sin(High))) * FMath::Max(FCString::Atof(*V[2]), 20.f);
        From.Z = FMath::Max(From.Z, double(Ground(FVector2D(From))) + 2);      // he bows his head: not down through the floor
        Camera->SetWorldLocationAndRotation(From, FRotationMatrix::MakeFromXZ(At_ - From, FVector::UpVector).Rotator());
    }
    Framing(Aim / Of - FVector(0, 0, 3));
}

/** Keeps the furthest that his middle strays from the middle of the picture. */
void AStripes::Framing(const FVector& Aim)
{
    const FVector V = Camera->GetComponentTransform().InverseTransformPosition(Aim);
    const float Aside = FMath::Abs(V.Y) / FMath::Max(V.X * FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2)), 1.);
    if (Aside > WorstAside && Clock > .5f) { WorstAside = Aside; AsideAt = FString::Printf(TEXT("%s, %.2f s"), *Now->Name.ToString(), Clock); }
}

void AStripes::Tick(float Seconds)
{
    Super::Tick(Seconds);
    Seconds = FMath::Min(Seconds, .05f);
    Clock += Seconds;
    ReadPlayer(Seconds);
    if (bOnward && (Now->Rise() <= 5 || !Want.Word.IsNone())) { bOnward = false; Wish = FVector2D::ZeroVector; }
    Think(Seconds);
    Seek(Seconds);
    if (Crossing.Clip && !Crossing.bToy && !Crossing.bLined && Speed <= 0 && Posture == TEXT("stand") && Now->bLoop) LineUp();
    if (Crossing.bJump && !Crossing.bToy) { FCrossing Way; if (CanLeap(Way)) Spring(Way); }
    if ((NextHint -= Seconds) < 0) { FCrossing Way; NextHint = .15f; Leapable = CanLeap(Way) ? FMath::Sign(Way.Rise) : 0; }
    if ((Crossing.bJump || Crossing.bToy) && !AtMark() && Backing <= 0) Wish = Dir(Crossing.Heading);
    const bool bStanding = Posture == TEXT("stand");
    if (Backing > 0) BackUp(Seconds);
    else if (bStanding && (Now->Steps() || (Walking() && (Speed > 0 || (!Wish.IsZero() && !AtMark() && Clock > NextTry))))) Advance(Seconds);
    else if (bStanding && Now->bLoop)
    {
        const FStripesClip* Was = Now;
        Still += Seconds;
        if (AtMark() || Swing != 0 || (Wish.IsZero() && (Still > .25f || !Want.Word.IsNone()))) Settle(Seconds);
        if (Now == Was && !Walking()) Play(Seconds);
        else if (Now == Was && Steady() && !Want.Word.IsNone()) Next();
    }
    else Play(Seconds);
    Pose(Seconds);
    Hand(Seconds);
    if (Take.Num()) Shoot(Seconds); else Watch(Seconds);
    Fixed();
    float Quit = 0;
    if (FParse::Value(FCommandLine::Get(), TEXT("-Quit="), Quit) && Clock > Quit) FPlatformMisc::RequestExit(false);
    if (++Counted % 120 == 0)
    {
        const double Real = FPlatformTime::Seconds();
        UE_LOG(LogTemp, Display, TEXT("STRIPES %.1f s, %.1f frames a second, %s %.2f, speed %.0f at %.0f,%.0f,%.0f"), Clock, 120 / (Real - Began), *Now->Name.ToString(), At, Speed, Spot.X, Spot.Y, Spot.Z);
        Began = Real;
    }
}

void AStripesHelp::DrawHUD()
{
    Super::DrawHUD();
    const AStripes* Cat = Cast<AStripes>(GetOwningPawn());
    if (!Cat || !Canvas) return;
    const float Scale = Canvas->SizeY / 520.f, X = 28 * Scale; float Y = 24 * Scale;
    UFont* Font = GEngine->GetMediumFont();
    auto Write = [&](const TCHAR* Text, float Across, const FLinearColor& Colour) { DrawText(Text, Colour, X + Across * Scale, Y, Font, Scale); };
    if (Cat->bFilming) return;
    if (!Cat->bHelp && Cat->bScripted) return;     // Nor over a scripted test.
    if (Cat->Leapable != 0 && !Cat->bHelp) { const float Down = Y; Y = Canvas->SizeY - 44 * Scale; Write(Cat->Leapable > 0 ? TEXT("Space  jump up") : TEXT("Space  jump down"), Canvas->SizeX / Scale / 2 - 78, FLinearColor(1, 1, 1, .75f)); Y = Down; }
    if (!Cat->bHelp) { const float Seen = FMath::Clamp(7 - Cat->Clock, 0.f, 1.f); if (Seen > 0) Write(TEXT("H  show the keys"), 0, FLinearColor(1, 1, 1, .8f * Seen)); return; }
    static const TCHAR* Lines[][2] = {{TEXT("W A S D"), TEXT("walk")}, {TEXT("Shift"), TEXT("run")}, {TEXT("Space"), TEXT("jump, at a ledge")}, {TEXT("Q"), TEXT("sit")}, {TEXT("Z"), TEXT("loaf")}, {TEXT("L"), TEXT("lie down")}, {TEXT("N"), TEXT("nap")}, {TEXT("G"), TEXT("wash")}, {TEXT("T"), TEXT("stretch")}, {TEXT("F"), TEXT("roll over")}, {TEXT("V"), TEXT("poke with a paw")}, {TEXT("P"), TEXT("pounce")}, {TEXT("J"), TEXT("play with his toy")}, {TEXT("K"), TEXT("scratch his post")}, {TEXT("C"), TEXT("crouch")},
        {TEXT("M"), TEXT("meow")}, {TEXT("B  X  Y"), TEXT("trill, hiss, yawn")}, {TEXT("Click him"), TEXT("poke, or hold and stroke")}, {TEXT("Drag, wheel"), TEXT("look around, zoom")}, {TEXT("R"), TEXT("start again")}, {TEXT("H"), TEXT("hide this")}};
    DrawRect(FLinearColor(0, 0, 0, .45f), X - 12 * Scale, Y - 10 * Scale, 330 * Scale, (UE_ARRAY_COUNT(Lines) * 22 + 18) * Scale);
    for (const auto& Line : Lines) { Write(Line[0], 0, FLinearColor(1, .93f, .8f)); Write(Line[1], 118, FLinearColor::White); Y += 22 * Scale; }
}

void UStripesTools::Dye(UGroomAsset* Groom, UMaterialInterface* Material, bool bSteady)
{
    FHairGroupsMaterial Slot; Slot.Material = Material; Slot.SlotName = TEXT("Hair");
    TArray<FHairGroupsMaterial> Slots; Slots.Add(Slot);
    Groom->SetHairGroupsMaterials(Slots);
    TArray<FHairGroupsRendering> Looks = Groom->GetHairGroupsRendering();
    for (FHairGroupsRendering& Look : Looks) { Look.MaterialSlotName = Slot.SlotName; Look.Material = Material; Look.ShadowSettings.HairShadowDensity = .2f; Look.AdvancedSettings.bUseStableRasterization = bSteady; Look.AdvancedSettings.bScatterSceneLighting = true; }
    Groom->SetHairGroupsRendering(Looks);
    Groom->MarkPackageDirty();
}
