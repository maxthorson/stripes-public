#pragma once

#include "CoreMinimal.h"
#include "Toy.h"

/** His own dice, so a seeded run repeats exactly whatever else the engine rolls. */
FRandomStream& Dice();

/** The four paws, in the order the motion files name them. */
enum EPaw { FrontLeft, FrontRight, HindLeft, HindRight, Paws };

/** One movement: how every bone leaves the standing pose, frame by frame. See docs/motion-contract.md. */
struct FStripesClip
{
    FName Name, From = TEXT("stand"), To = TEXT("stand");
    bool bLoop = false;
    int32 Frames = 0;
    float Stride = 0, Seconds = 1;
    TArray<FName> Names, Tags;
    TArray<FTransform> Bones;               // Frames by bones, component space, cm.
    TArray<FVector4f> Root;                 // x, y, z, yaw from where he started.
    TArray<FVector2f> Planted[Paws];        // Fractions when a paw carries weight.
    TArray<float> Exits;
    TArray<TPair<float, FName>> Events;
    TArray<int32> Map;                      // Mesh bone -> bone in this clip.
    float FromPhase = -1, ToPhase = -1;     // Where in the stride a start or stop joins the walk.
    float Edge = 0;                         // How far ahead of his start a ledge's edge must be.
    bool bEars = false;                     // It moves his ears itself.
    bool bLids = false;                     // And his eyelids.
    TArray<FToyPose> Toy;                   // Where his toy is, frame by frame, if he has it. In the clip's own space.
    mutable float Used = -1e4f;             // When he last did this.

    bool Load(const FString& Folder, const FString& File);
    float Keys(float At, int32& A, int32& B) const;     // The two frames either side, and how far between them.
    FTransform Bone(float At, int32 Index) const;
    FVector4f RootAt(float At) const;
    FToyPose ToyAt(float At) const;
    bool Holds(int32 Paw, float At) const;
    bool Has(const TCHAR* Tag) const { return Tags.Contains(FName(Tag)); }
    float Rise() const { return Root.Num() ? Root.Last().Z : 0; }
    /** The steps between two gaits, or between a gait and standing. */
    bool Steps() const { auto Goes = [](FName Way) { return Way == TEXT("walk") || Way == TEXT("trot") || Way == TEXT("run"); }; return !bLoop && (Goes(From) || Goes(To)); }
    bool Travels() const { return bLoop && Stride > 0; }
    FVector Paw(int32 Paw, float At) const; // Where a paw is, from where he started.
    bool IsHold() const { return bLoop && From == To && Stride <= 0; }
    float Pace() const { return Stride / FMath::Max(Seconds, .05f); }
};

/** Everything he can do, and how he gets from one posture to another. */
struct FStripesLibrary
{
    TArray<TSharedPtr<FStripesClip>> Clips;

    void Load(const TArray<FName>& Skeleton);
    const FStripesClip* Find(FName Name) const;
    /** Clips whose name starts with, or that are tagged with, a word. */
    TArray<const FStripesClip*> All(const TCHAR* Word) const;
    /** The shortest chain of clips between two postures. False when there is none. */
    bool Route(FName From, FName To, TArray<const FStripesClip*>& Out) const;
    /** How many clips lie between two postures, or -1. */
    int32 Hops(FName From, FName To) const;
    /** Something he can keep doing in a posture. */
    const FStripesClip* Hold(FName Posture, const FStripesClip* Last) const;
};
