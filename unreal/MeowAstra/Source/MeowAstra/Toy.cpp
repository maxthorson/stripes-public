#include "Toy.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Stripes.h"

namespace
{
    constexpr float Soft_ = 2.9f;           // Half the length round its waist that takes the bend.
    constexpr float Thick = .65f;           // Shag pressed flat between the core and whatever it lies on.

    float Share(float Along) { const float T = FMath::Clamp(Along / Soft_, -1.f, 1.f); return .5f * T * (1.5f - .5f * T * T); }
    /** How its middle line is turned at a distance along it, in its own space. */
    FQuat Bend(const FToyPose& P, float Along) { const float S = Share(Along); return FQuat(FVector::UpVector, FMath::DegreesToRadians(P.Turn * S)) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(P.Fold * S)); }
    FVector Line(const FToyPose& P, float Along)
    {
        FVector Out = FVector::ZeroVector; constexpr int32 Parts = 8;
        for (int32 i = 0; i < Parts; ++i) Out += Bend(P, Along * (i + .5f) / Parts).RotateVector(FVector(0, Along / Parts, 0));
        return Out;
    }
}

FVector FToyPose::At(float Along) const { return Place + Way.RotateVector(Line(*this, Along)); }

AStripesToy::AStripesToy()
{
    Core = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Core"));
    RootComponent = Core;
    Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Core->SetAnimInstanceClass(UStripesAnim::StaticClass());
    Core->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Core->SetBoundsScale(2);
    PrimaryActorTick.bCanEverTick = false;
    Shag = CreateDefaultSubobject<UGroomComponent>(TEXT("Shag"));
    Shag->SetupAttachment(Core);
}

void AStripesToy::BeginPlay()
{
    Super::BeginPlay();
    USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Stripes/Toy.Toy"));
    if (!Mesh) { UE_LOG(LogTemp, Warning, TEXT("STRIPES his toy has not been imported, see unreal/toy.sh")); return; }
    Core->SetSkeletalMesh(Mesh);
    Core->SetAnimInstanceClass(UStripesAnim::StaticClass());
    if (!FParse::Param(FCommandLine::Get(), TEXT("Bare"))) Shag->SetGroomAsset(LoadObject<UGroomAsset>(nullptr, TEXT("/Game/Stripes/ToyShag.ToyShag")), LoadObject<UGroomBindingAsset>(nullptr, TEXT("/Game/Stripes/ToyShag_Binding.ToyShag_Binding")));
    const FReferenceSkeleton& Bones = Mesh->GetRefSkeleton();
    for (int32 i = 0; i < Bones.GetNum(); ++i) { const int32 Up = Bones.GetParentIndex(i); Rest.Add(Up < 0 ? Bones.GetRefBonePose()[i] : Bones.GetRefBonePose()[i] * Rest[Up]); }
    Given.Init(FVector::ZeroVector, Rest.Num());
}

void AStripesToy::Put(const FVector2D& Place, float Floor, float Heading)
{
    Is = FToyPose(); Is.Place = FVector(Place, Floor + Lies); Is.Way = FQuat(FVector::UpVector, Heading - PI / 2); bHeld = false; Fall = 0;
}

void AStripesToy::Step(float Seconds, const TArray<FVector4>& Balls, TFunctionRef<float(const FVector2D&)> Floor)
{
    if (!bHeld)
    {
        // Limp and light: it drops, comes to lie flat, and slides out of the way of whatever pushes it.
        const float Low = Floor(FVector2D(Is.Place)) + Lies;
        if (Is.Place.Z > Low + .01f) { Fall += 981 * Seconds; Is.Place.Z = FMath::Max(double(Low), Is.Place.Z - Fall * Seconds); }
        else { Fall = 0; Is.Place.Z += (Low - Is.Place.Z) * (1 - FMath::Exp(-12 * Seconds)); }
        if (Is.Place.Z < Low + 6)
        {
            const FVector Long = Is.Way.RotateVector(FVector::RightVector), Flat = FVector(Long.X, Long.Y, 0).GetSafeNormal();
            if (!Flat.IsZero()) Is.Way = FQuat::Slerp(Is.Way, FQuat::FindBetweenNormals(Long, Flat) * Is.Way, 1 - FMath::Exp(-9 * Seconds));
            Is.Fold *= FMath::Exp(-7 * Seconds);
        }
        const FToyPose Was = Is;
        for (const FVector4& Ball : Balls)
        {
            const FVector C(Ball); const FVector A = Is.At(-Half + 2), M = Is.Place, B = Is.At(Half - 2);
            const FVector N1 = FMath::ClosestPointOnSegment(C, A, M), N2 = FMath::ClosestPointOnSegment(C, M, B), Near = FVector::DistSquared(C, N1) < FVector::DistSquared(C, N2) ? N1 : N2;
            const float Reach = Ball.W + 2.2f, High = FMath::Abs(C.Z - Near.Z);
            if (High >= Reach) continue;
            const float Wide = FMath::Sqrt(Reach * Reach - High * High); FVector2D Out(Near - C);
            const float Gap = Out.Size(); if (Gap >= Wide) continue;
            Out = Gap > .05f ? Out / Gap : FVector2D(Is.Way.RotateVector(FVector::ForwardVector)).GetSafeNormal();
            const FVector2D By = Out * FMath::Min(Wide - Gap, 90 * Seconds), Arm(Near - Is.Place);
            // Pushed at one end it swings round as well as sliding.
            Is.Place += FVector(By, 0) * (1 - .55f * FMath::Min(1., Arm.Size() / Half));
            Is.Way = FQuat(FVector::UpVector, FMath::Clamp((Arm.X * By.Y - Arm.Y * By.X) / 70, -.12, .12)) * Is.Way;
        }
        for (const float Along : {-Half, 0.f, Half}) if (FMath::Abs(Floor(FVector2D(Is.At(Along))) + Lies - Low) > 3 && FMath::Abs(Floor(FVector2D(Was.At(Along))) + Lies - Low) <= 3) { Is.Place = Was.Place; Is.Way = Was.Way; break; }
        Pushed += FVector::Dist2D(Is.Place, Was.Place);
    }
    bHeld = false;
    SetActorLocationAndRotation(Is.Place, Is.Way);
    if (Rest.IsEmpty()) return;

    Deep = 0;
    for (const FVector4& Ball : Balls)
        for (float Along = -Half + 1.5f; Along <= Half - 1.5f; Along += 1.5f) Deep = FMath::Max(Deep, float(Ball.W + .9f - FVector::Dist(FVector(Ball), Is.At(Along))));     // Pressed flat it is still this thick.

    // Its skin: each ring turned with the bend, then pressed in by the floor and by him.
    TArray<FTransform> Pose = Rest;
    const FTransform Here(Is.Way, Is.Place);
    for (int32 i = 1; i < Rest.Num(); ++i)
    {
        const FVector At = Rest[i].GetLocation(); const FQuat Turned = Bend(Is, At.Y);
        const FVector Middle = Line(Is, At.Y), Skin = Middle + Turned.RotateVector(FVector(At.X, 0, At.Z));
        const FVector World = Here.TransformPosition(Skin), Inner = Here.TransformPosition(Middle);
        FVector Press = FVector::ZeroVector;
        const float Under = Floor(FVector2D(World)) + Thick - World.Z;
        if (Under > 0 && Under < 9) Press.Z += Under;
        for (const FVector4& Ball : Balls)
        {
            const FVector Off = World + Press - FVector(Ball); const float D = Off.Size(), Reach = Ball.W + .35f;
            if (D < Reach) Press += ((D > .1f ? Off / D : FVector::UpVector) * .5f + (Inner - World).GetSafeNormal() * .5f) * FMath::Min(Reach - D, 2.6f);
        }
        Given[i] += (Press.GetClampedToMaxSize(4.5) - Given[i]) * (1 - FMath::Exp(-22 * Seconds));
        Pose[i] = FTransform(Turned * Rest[i].GetRotation(), Skin + Here.InverseTransformVectorNoScale(Given[i]));
    }
    if (UStripesAnim* Anim = Cast<UStripesAnim>(Core->GetAnimInstance())) Anim->Pose = MoveTemp(Pose);
}
