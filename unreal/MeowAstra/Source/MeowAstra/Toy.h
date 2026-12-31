#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Toy.generated.h"

class UGroomComponent;
class USkeletalMeshComponent;

/** Where the toy is and how it is bent. Long axis y, up z, the middle of its waist at the origin. */
struct FToyPose
{
    FVector Place = FVector::ZeroVector;
    FQuat Way = FQuat::Identity;
    float Turn = 0, Fold = 0;               // Degrees at the waist: sideways about its own z, up and down about its own x.

    static FToyPose Mix(const FToyPose& A, const FToyPose& B, float T) { return {FMath::Lerp(A.Place, B.Place, T), FQuat::Slerp(A.Way, B.Way, T), FMath::Lerp(A.Turn, B.Turn, T), FMath::Lerp(A.Fold, B.Fold, T)}; }
    FToyPose Under(const FTransform& Here) const { return {Here.TransformPosition(Place), Here.GetRotation() * Way, Turn, Fold}; }
    /** The same lie with its two ends changed over. */
    FToyPose Swapped() const { return {Place, Way * FQuat(FVector::UpVector, PI), -Turn, Fold}; }
    FVector At(float Along) const;          // A point of its middle line, in the same space.
};

/**
 * Stripes' toy: a limp stuffed tube with a waist and a long sage green shag. A
 * movement carries it (Hold). Let go it falls, lies on the floor and slides when a paw
 * or his body pushes it. Its core gives under the floor and under his paws.
 */
UCLASS()
class AStripesToy : public AActor
{
    GENERATED_BODY()

public:
    AStripesToy();
    virtual void BeginPlay() override;

    static constexpr float Lies = 2.5f;     // Its middle above the floor.
    static constexpr float Half = 11.2f;    // Half its core.

    FToyPose Is;                            // In the world.
    bool bHeld = false;

    void Put(const FVector2D& Place, float Floor, float Heading);
    void Hold(const FToyPose& Where) { Is = Where; bHeld = true; Fall = 0; }
    /** Once a frame, after he is posed. Balls are the parts of him that may press it: middle and radius. */
    void Step(float Seconds, const TArray<FVector4>& Balls, TFunctionRef<float(const FVector2D&)> Floor);
    float Deep = 0;                         // How far something of him is inside its stuffing now, cm.
    float Pushed = 0;                       // How far he has shoved it without a movement for it, cm.

private:
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Core;
    UPROPERTY() TObjectPtr<UGroomComponent> Shag;
    TArray<FTransform> Rest;
    TArray<FVector> Given;                  // How far each place on its skin is pressed in now, world.
    float Fall = 0;
};
