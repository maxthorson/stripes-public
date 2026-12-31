#include "Terrain.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

void FUneven::Gather(UWorld* World, float StepUp)
{
    *this = FUneven();
    TArray<AActor*> Actors; UGameplayStatics::GetAllActorsWithTag(World, TEXT("Terrain"), Actors);
    for (AActor* Actor : Actors)
    {
        TArray<UPrimitiveComponent*> Parts; Actor->GetComponents(Parts);
        for (UPrimitiveComponent* Part : Parts)
        {
            // Only his paws and the camera feel it. His way of finding room goes by the floor and by Shut().
            Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            Part->SetCollisionResponseToAllChannels(ECR_Ignore);
            Part->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
            Pieces.Add(Part);
            const FBox B = Part->Bounds.GetBox();
            Box += FVector2D(B.Min); Box += FVector2D(B.Max);
        }
    }
    if (Pieces.IsEmpty()) return;
    Box = Box.ExpandBy(4 * Cell);
    Wide = FMath::CeilToInt(Box.GetSize().X / Cell) + 1; High = FMath::CeilToInt(Box.GetSize().Y / Cell) + 1;
    if (int64(Wide) * High > 1000000) { UE_LOG(LogTemp, Warning, TEXT("STRIPES terrain is too large to check for steep edges: %d by %d"), Wide, High); return; }
    TArray<float> Tall; Tall.Init(0, Wide * High); Steep.Init(0, Wide * High);
    for (int32 y = 0; y < High; ++y) for (int32 x = 0; x < Wide; ++x) { FVector N; Hit(Box.Min + FVector2D(x, y) * Cell, 1000, 0, Tall[y * Wide + x], N); }
    int32 Many = 0;
    for (int32 y = 1; y < High - 1; ++y) for (int32 x = 1; x < Wide - 1; ++x)
    {
        float Most = 0;
        for (int32 j = -1; j <= 1; ++j) for (int32 i = -1; i <= 1; ++i) Most = FMath::Max(Most, FMath::Abs(Tall[(y + j) * Wide + x + i] - Tall[y * Wide + x]));
        if (Most > StepUp) { Steep[y * Wide + x] = 1; ++Many; }
    }
    UE_LOG(LogTemp, Display, TEXT("STRIPES can walk over %d pieces of uneven ground, %d of %d places too steep"), Pieces.Num(), Many, Wide * High);
}

bool FUneven::Hit(const FVector2D& Place, float Top, float Bottom, float& Height, FVector& Normal) const
{
    bool bAny = false;
    for (const TWeakObjectPtr<UPrimitiveComponent>& Weak : Pieces)
    {
        UPrimitiveComponent* Piece = Weak.Get();
        if (!Piece) continue;
        const FBox B = Piece->Bounds.GetBox();
        if (Place.X < B.Min.X || Place.X > B.Max.X || Place.Y < B.Min.Y || Place.Y > B.Max.Y || B.Max.Z < Bottom) continue;
        FHitResult Is; FCollisionQueryParams Query(NAME_None, true);
        if (!Piece->LineTraceComponent(Is, FVector(Place, Top), FVector(Place, Bottom), Query) || Is.bStartPenetrating || (bAny && Is.ImpactPoint.Z <= Height)) continue;
        bAny = true; Height = Is.ImpactPoint.Z; Normal = Is.ImpactNormal;
    }
    return bAny;
}

bool FUneven::Shut(const FVector2D& Place) const
{
    if (Steep.IsEmpty() || !Box.IsInside(Place)) return false;
    const FVector2D At = (Place - Box.Min) / Cell;
    return Steep[FMath::Clamp(FMath::RoundToInt(At.Y), 0, High - 1) * Wide + FMath::Clamp(FMath::RoundToInt(At.X), 0, Wide - 1)] != 0;
}

AStripesCourse::AStripesCourse()
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube")), Ball(TEXT("/Engine/BasicShapes/Sphere"));
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    Tags.Add(TEXT("Terrain"));
    // Along his way, cm: 90 of slope up to 24, 60 of platform, then three 20 cm steps down, 6 at a time. All 90 wide.
    const float Rise = 24, Run = 90, Angle = FMath::Atan2(Rise, Run), Long = FMath::Sqrt(Rise * Rise + Run * Run), Thick = 30;
    Piece(TEXT("Slope"), Cube.Object, FVector(Run / 2, 0, Rise / 2) - FVector(-FMath::Sin(Angle), 0, FMath::Cos(Angle)) * Thick / 2, FVector(Long, 90, Thick), FRotator(FMath::RadiansToDegrees(Angle), 0, 0));
    Piece(TEXT("Platform"), Cube.Object, FVector(120, 0, 12), FVector(60, 90, 24));
    for (int32 i = 0; i < 3; ++i) Piece(*FString::Printf(TEXT("Step%d"), i + 1), Cube.Object, FVector(160 + 20 * i, 0, (18 - 6 * i) / 2.f), FVector(20, 90, 18 - 6 * i));
    // Low rocks to one side: x, y, across, along, how far it stands out of the floor.
    const float Rocks[][5] = {{0, 112, 34, 26, 4.5f}, {27, 98, 24, 30, 3}, {24, 130, 30, 24, 5}, {52, 114, 36, 28, 4}, {50, 142, 26, 24, 3}, {78, 100, 28, 32, 5}, {82, 131, 34, 26, 3.5f}, {108, 114, 30, 34, 4.5f}, {4, 142, 24, 22, 2.5f}, {110, 145, 26, 22, 3}};
    for (int32 i = 0; i < UE_ARRAY_COUNT(Rocks); ++i)
    {
        const float* R = Rocks[i];
        Piece(*FString::Printf(TEXT("Rock%d"), i + 1), Ball.Object, FVector(R[0], R[1], -.6f * R[4]), FVector(R[2], R[3], 3.2f * R[4]), FRotator(0, 37 * i, 0));
    }
}

void AStripesCourse::Piece(const TCHAR* Name, UStaticMesh* Mesh, const FVector& Place, const FVector& Size, const FRotator& Way)
{
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Floor(TEXT("/Game/Stripes/M_Floor"));
    UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
    Part->SetupAttachment(RootComponent);
    Part->SetStaticMesh(Mesh); Part->SetMaterial(0, Floor.Object);
    Part->SetRelativeLocationAndRotation(Place, Way); Part->SetRelativeScale3D(Size / 100);
    Part->SetCollisionProfileName(TEXT("BlockAll"));
}
