// One unbroken take for the camera. He does everything through his ordinary movements;
// this only asks for the next one once the last is really over, and moves a film camera.
#include "Stripes.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
    constexpr float Warm = 2;       // Seconds drawn before the first frame that is kept, so light and fur have settled.

    /** How he is framed: degrees off his nose on his left, distance, degrees above him. */
    struct FFraming { const TCHAR* Word; float Round, Far, Up; };
    const FFraming Framings[] = {{TEXT("walk"), 62, 108, 8}, {TEXT("run"), 72, 126, 7}, {TEXT("jump"), 60, 122, 8}, {TEXT("sit"), 54, 114, 5}, {TEXT("wash"), 46, 112, 5}, {TEXT("prop"), 48, 92, 10}, {TEXT("stretch"), 66, 152, 5}, {TEXT("lie"), 52, 122, 10}, {TEXT("loaf"), 32, 92, 5}, {TEXT("toy"), 50, 125, 16}, {TEXT("sleep"), 50, 104, 34}, {TEXT("post"), 82, 165, 6}};
    // At the ledge the camera stands in line with its edge, square to his path, so that the gap before his face and chest is seen.
    constexpr float LipFar = 140, LipHigh = 30, LipSoon = 170;

    /** Moves a value towards a goal that may itself be moving, without lag, overshoot or a sudden start. */
    template <class T> void Ease(T& Value, T& Rate, const T& Goal, const T& GoalRate, float Quick, float Seconds)
    {
        const int32 Parts = 4;
        for (int32 i = 0; i < Parts; ++i) { const float S = Seconds / Parts; Rate += ((Goal - Value) * Quick * Quick + (GoalRate - Rate) * 2 * Quick) * S; Value += Rate * S; }
    }
}

/** -Take="walk:90/run:ledge/jump/still:.6/..." : a word, then centimetres, seconds or "ledge". -Shoot=first,count keeps only those frames. */
void AStripes::Rehearse()
{
    const TCHAR* Line = FCommandLine::Get();
    FString Script;
    FString Kept;
    if (FParse::Value(Line, TEXT("-Shoot="), Kept, false))
    {
        FString First, Count; Kept.Split(TEXT(","), &First, &Count);
        ShootFrom = FCString::Atoi(*First); ShootCount = FCString::Atoi(*Count);
        GIsDumpingMovie = 0;
    }
    if (!FParse::Value(Line, TEXT("-Take="), Script, false)) return;
    TArray<FString> Parts; Script.ParseIntoArray(Parts, TEXT("/"));
    for (const FString& Part : Parts)
    {
        FCue Cue; FString Much;
        if (!Part.Split(TEXT(":"), &Cue.Word, &Much)) Cue.Word = Part;
        Cue.bLedge = Much == TEXT("ledge"); Cue.Much = Cue.bLedge ? 0 : FCString::Atof(*Much);
        // "wash@prop" is any wash he knows in that posture, one of his face for choice. What he has not learned yet is left out.
        FString Kind, From;
        if (Cue.Word.Split(TEXT("@"), &Kind, &From))
        {
            const FStripesClip* Best = nullptr; int32 Most = -1;
            for (const FStripesClip* Clip : Library.All(*Kind))
            {
                const FString Name = Clip->Name.ToString();
                const int32 Suits = (Name.Contains(TEXT("face")) ? 4 : Name.Contains(TEXT("paw")) ? 2 : 0) + (Name.EndsWith(TEXT("_r")) ? 0 : 1);     // The camera is on his left.
                if (!Clip->bLoop && Clip->From == FName(*From) && Clip->To == Clip->From && Suits > Most) { Best = Clip; Most = Suits; }
            }
            if (!Best) { UE_LOG(LogTemp, Display, TEXT("STRIPES take leaves out %s, he has no such movement yet"), *Cue.Word); continue; }
            Cue.Word = Best->Name.ToString(); Cue.Shot = From == TEXT("sit") ? Kind : From;
        }
        else
        {
            // A wash asked for by its name is framed for the way he lies in it.
            Cue.Shot = Cue.Word;
            for (const TSharedPtr<FStripesClip>& Clip : Library.Clips) if (Clip->Name == FName(*Cue.Word) && Clip->From == FName(TEXT("prop")) && Clip->To == Clip->From) Cue.Shot = TEXT("prop");
        }
        Take.Add(Cue);
    }
    bAlone = false; bFilming = true; TakeWay = Facing;
}

/** Ask for the next thing when the last is finished. */
void AStripes::Direct(FVector2D& Move)
{
    const bool bIdle = !Hunt.Clip && Want.Word.IsNone() && !Crossing.Clip && Now->IsHold() && Now->From == Posture && Rounds == 0 && Speed <= 0;
    while (Take.IsValidIndex(Cued))
    {
        FCue& Cue = Take[Cued];
        const bool bGait = Cue.Word == TEXT("walk") || Cue.Word == TEXT("run"), bLooks = Cue.Word == TEXT("look"), bStill = bLooks || Cue.Word == TEXT("still") || Cue.Word == TEXT("pause");
        if (Cue.From < 0)
        {
            Cue.From = Clock; Cue.Place = FVector2D(Spot); Cue.Height = Spot.Z; Cue.Moves = Moves;
            UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f cue %s"), Clock, *Cue.Word);
            if (!bGait && !bStill) { Press(Cue.Word); return; }
        }
        const float Age = Clock - Cue.From;
        // "look" is a look to one side and then the other once he stands. "pause" is a rest in which his ears and tail are not still.
        if (bStill && Cue.Doing < 0 && bIdle && Cue.Word != TEXT("still"))
        {
            Cue.Doing = Clock;
            if (bLooks) { NextLook = Cue.Much + 1; Twitch.Look(-38, 4, false); } else { Twitch.NextEar = .7f; Twitch.NextTip = 1.5f; }
        }
        if (bLooks && Cue.Doing > 0 && Cue.Doing < 1e6f && Clock - Cue.Doing > Cue.Much * .45f) { Cue.Doing = 1e6f; Cue.Mid = Clock; Twitch.Look(20, 9, true); }
        bool bOver;
        if (bGait)
        {
            Move = FVector2D(FMath::Cos(TakeWay), FMath::Sin(TakeWay)); bHurry = Cue.Word == TEXT("run");
            bOver = Cue.bLedge ? Crossing.Clip != nullptr : (FVector2D(Spot) - Cue.Place).Size() >= Cue.Much;
        }
        else if (bLooks) bOver = bIdle && Cue.Mid > 0 && Clock - Cue.Mid >= Cue.Much * .55f;
        else if (bStill) bOver = bIdle && Age >= Cue.Much && (Cue.Word == TEXT("still") || Clock - Cue.Doing >= Cue.Much);
        else if (Cue.Word == TEXT("jump")) bHurry = Crossing.Clip != nullptr, bOver = bIdle && Moves > Cue.Moves && FMath::Abs(Spot.Z - Cue.Height) > 5;
        else if (Cue.Word == TEXT("post")) { if (Now->Name == TEXT("sharpen") && Cue.Doing < 0) Cue.Doing = Clock; bOver = bIdle && Cue.Doing >= 0; }
        else if (Cue.Word == TEXT("toy")) { if (Now->Toy.Num() && Cue.Doing < 0) Cue.Doing = Clock; bOver = bIdle && Cue.Doing >= 0; }
        else if (Library.Clips.ContainsByPredicate([&Cue](const TSharedPtr<FStripesClip>& Clip) { return Clip->From == FName(*Cue.Word); })) bOver = bIdle && Posture == FName(*Cue.Word);
        else
        {
            // A movement with a time to it is ended early by the next cue, at a moment that suits him.
            const bool bDoing = Now->Name.ToString().StartsWith(Cue.Word);
            if (bDoing && Cue.Doing < 0) Cue.Doing = Clock;
            bOver = Cue.Doing >= 0 && (bIdle || (Cue.Much > 0 && Clock - Cue.Doing >= Cue.Much));
        }
        if (!bOver && Age > 40) { UE_LOG(LogTemp, Error, TEXT("STRIPES %.2f take stuck at %s"), Clock, *Cue.Word); bOver = true; }
        if (!bOver) return;
        if (++Cued == Take.Num()) UE_LOG(LogTemp, Display, TEXT("STRIPES take ends at frame %d"), Counted);
    }
}

/** The film camera, and which frames are drawn and kept. */
void AStripes::Shoot(float Seconds)
{
    FVector Aim = FVector::ZeroVector; int32 Of = 0;
    for (const TCHAR* Name : {TEXT("pelvis"), TEXT("withers"), TEXT("head")}) if (Bone(Name) >= 0 && Last.Num()) { Aim += Last[Bone(Name)]; ++Of; }
    if (!Of) return;
    Aim /= Of;
    // The middle of him from his paws to his ears, not the middle of his back.
    double Low = Aim.Z; for (const FVector& Joint : Last) Low = FMath::Min(Low, Joint.Z);
    Aim.Z -= .26 * (Aim.Z - Low);
    // Sitting up, his ears are what needs the room.
    constexpr double Ears = 9;
    const double Crown = Last[Bone(TEXT("head"))].Z + Ears;
    Aim.Z = FMath::Max(Aim.Z, (Low + Crown) / 2);
    Aim -= FVector(FMath::Cos(TakeWay), FMath::Sin(TakeWay), 0) * 5;     // And his tail behind him.
    // Standing still he is framed as for what he just did, or at first for what comes next.
    auto Suits = [this](int32 i) { for (const FFraming& One : Framings) if (Take[i].Shot.StartsWith(One.Word)) { Framed = FVector(One.Round, One.Far, One.Up); return true; } return false; };
    int32 Cue = FMath::Min(Cued, Take.Num() - 1);
    while (Cue >= 0 && !Suits(Cue)) --Cue;
    for (Cue = 0; Framed.IsZero() && Cue < Take.Num(); ++Cue) Suits(Cue);
    // The ledge he is making for, and whether this part of the take is played at it.
    const FCue& Is = Take[FMath::Min(Cued, Take.Num() - 1)];
    if (Lip.IsZero() && (Is.bLedge || Is.Shot == TEXT("jump")))
    {
        FCrossing Ahead_;
        if (FindCrossing(FVector2D(Spot) + FVector2D(FMath::Cos(TakeWay), FMath::Sin(TakeWay)) * 15, TakeWay, 900, true, Ahead_)) Lip = FVector(Ahead_.Mark, Spot.Z) + FVector(FMath::Cos(Ahead_.Heading), FMath::Sin(Ahead_.Heading), 0) * Ahead_.Clip->Edge;
    }
    int32 Of_ = FMath::Min(Cued, Take.Num() - 1);
    while (Of_ > 0 && (Take[Of_].Shot == TEXT("still") || Take[Of_].Shot == TEXT("pause"))) --Of_;
    // Once he is up and walks on, the camera comes round to his face.
    const bool bAtLip = !Lip.IsZero() && Spot.Z < Lip.Z + 5 && FVector::Dist2D(Lip, Aim) < LipSoon && (Take[Of_].bLedge || Take[Of_].Shot == TEXT("jump"));
    // For a leap up the camera draws back and looks up a little beforehand, so that he stays whole in the picture.
    const bool bUp = Now->Rise() > 5, bSoon = Crossing.bJump || (bUp && At < .4f);
    Ease(Wider, WiderRate, bSoon || (bUp && At < .5f) ? 1.f : 0.f, 0.f, bSoon ? 2.6f : 1.1f, Seconds);
    if (bSoon) Aim.Z += bUp ? 25 : 4;
    const FVector Whole = Aim; Aim = Loosely(Aim, 7, 4, Seconds);      // The picture stays put under his steps and only goes where he goes.
    if (Aimed.IsZero()) { Focus = Aim; Frame = Framed; Aimed = Aim; }
    FVector Rate = (Aim - Aimed) / Seconds; Aimed = Aim;
    if (Now->Steps() && Speed > 0)
    {
        // A change of pace is known beforehand, so the camera sets off with him instead of after him.
        const float Ahead_ = .3f / Now->Seconds, To = FMath::Min(At + Ahead_, 1.f), From = FMath::Max(To - .05f, 0.f);
        Rate = FVector(FMath::Cos(Nose.Heading), FMath::Sin(Nose.Heading), 0) * (Now->RootAt(To).Y - Now->RootAt(From).Y) / ((To - From) * Now->Seconds);
    }
    Rate.Z = 0; Ease(AimRate, AimRateRate, Rate, FVector::ZeroVector, 7.f, Seconds);
    Ease(Focus, FocusRate, Aim, AimRate, 3 + .03f * AimRate.Size2D(), Seconds);     // The faster he goes, the closer it keeps to him.
    Ease(Frame, FrameRate_, Framed, FVector::ZeroVector, .95f, Seconds);
    const float Round = TakeWay - FMath::DegreesToRadians(Frame.X), Up = FMath::DegreesToRadians(Frame.Z);
    FVector Eye = Focus + FVector(FMath::Cos(Round) * FMath::Cos(Up), FMath::Sin(Round) * FMath::Cos(Up), FMath::Sin(Up)) * Frame.Y;
    Ease(Beside, BesideRate, bAtLip ? 1.f : 0.f, 0.f, bAtLip ? 1.5f : 1.1f, Seconds);
    if (!Lip.IsZero()) Eye = FMath::Lerp(Eye, Lip + FVector(FMath::Sin(TakeWay), -FMath::Cos(TakeWay), 0) * (LipFar + 38 * Wider) + FVector(0, 0, LipHigh), Beside);
    Eye.Z = FMath::Max(Eye.Z, double(Ground(FVector2D(Eye))) + 12);
    const FRotator Way = (Focus - Eye).Rotation();
    Camera->SetWorldLocationAndRotation(Eye, Way);
    Framing(Whole);

    // How near any joint comes to the edge of the picture: 1 is the edge.
    float Edge = 0; const float Half = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2));
    for (const FVector& Joint : Last) { const FVector V = Way.UnrotateVector(Joint - Eye); Edge = FMath::Max3(Edge, float(FMath::Abs(V.Y) / (V.X * Half)), float(FMath::Abs(V.Z) / (V.X * Half * .625))); }
    { const FVector V = Way.UnrotateVector(Last[Bone(TEXT("head"))] + FVector(0, 0, Ears) - Eye); Edge = FMath::Max(Edge, float(FMath::Abs(V.Z) / (V.X * Half * .625))); }
    FString Where;
    for (const TCHAR* Name : {TEXT("pelvis"), TEXT("withers"), TEXT("head"), TEXT("tail9"), TEXT("toes_l"), TEXT("toes_r"), TEXT("fingers_l"), TEXT("fingers_r"), TEXT("tail1"), TEXT("tail5")}) if (Bone(Name) >= 0) { const FVector& V = Last[Bone(Name)]; Where += FString::Printf(TEXT(" %.3f %.3f %.3f"), V.X, V.Y, V.Z); }
    UE_LOG(LogTemp, Display, TEXT("FILM %d %s %.4f %.1f %.3f %.3f %.3f %.3f %.3f %.3f%s"), Counted, *Now->Name.ToString(), At, Speed, Eye.X, Eye.Y, Eye.Z, Way.Yaw, Way.Pitch, Edge, *Where);

    if (!Shoot() && Cued >= Take.Num()) FPlatformMisc::RequestExit(false);
}

/** Keep only the frames asked for. */
bool AStripes::Shoot()
{
    if (ShootCount <= 0 || !GEngine->GameViewport) return false;
    GEngine->GameViewport->bDisableWorldRendering = Counted < ShootFrom - Warm * 30;
    if (Counted == ShootFrom) GIsDumpingMovie = ShootCount;
    if (Counted > ShootFrom + ShootCount + 3) FPlatformMisc::RequestExit(false);
    return true;
}
