// Uneven ground he may walk over. Anything in the level with the actor tag "Terrain" counts.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Terrain.generated.h"

class UPrimitiveComponent;

/**
 * To the rest of the game he still walks on a flat floor. This knows how high the real ground is above it,
 * and which places are too steep to step onto, so that he goes round them as he goes round a drop.
 */
struct FUneven
{
    void Gather(UWorld* World, float StepUp);
    bool Near(const FVector2D& Place, float Within) const { return Pieces.Num() && Box.ExpandBy(Within).IsInside(Place); }
    /** The highest ground between two heights. */
    bool Hit(const FVector2D& Place, float Top, float Bottom, float& Height, FVector& Normal) const;
    bool Shut(const FVector2D& Place) const;

private:
    static constexpr float Cell = 2;
    TArray<TWeakObjectPtr<UPrimitiveComponent>> Pieces;
    TArray<uint8> Steep;
    FBox2D Box = FBox2D(ForceInit);
    int32 Wide = 0, High = 0;
};

/** The test course: a slope up to a platform, stairs down, and a patch of low rocks. The game puts one down if the level has none. */
UCLASS()
class AStripesCourse : public AActor
{
    GENERATED_BODY()

public:
    AStripesCourse();

private:
    void Piece(const TCHAR* Name, UStaticMesh* Mesh, const FVector& Place, const FVector& Size, const FRotator& Way = FRotator::ZeroRotator);
};
