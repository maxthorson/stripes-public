// Stripes and his toy: where it lies, how he carries it, and how he goes to it.
#include "Stripes.h"

#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
    constexpr float Ahead = 25.5f;          // As in Stripes.cpp.
    float Smooth_(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
}

/** -Toy=x,y,degrees lays it somewhere else, and -Toy=none leaves it out. */
void AStripes::Fetch()
{
    TArray<AActor*> Posts; UGameplayStatics::GetAllActorsWithTag(this, TEXT("Post"), Posts); Post = Posts.Num() ? Posts[0] : nullptr;
    FVector2D Place(90, -60); float Way = 1.1f; FString Said;
    if (FParse::Value(FCommandLine::Get(), TEXT("-Toy="), Said, false))
    {
        TArray<FString> V; Said.ParseIntoArray(V, TEXT(","));
        if (V.Num() != 3) return;
        Place = FVector2D(FCString::Atof(*V[0]), FCString::Atof(*V[1])); Way = FMath::DegreesToRadians(FCString::Atof(*V[2]));
    }
    else if (Take.Num() || FParse::Param(FCommandLine::Get(), TEXT("Take"))) return;
    Toy = GetWorld()->SpawnActor<AStripesToy>();
    if (!Toy) return;
    Toy->AddTickPrerequisiteActor(this);
    Toy->Put(Place, Ground(Place), Way);
}

/** Where he must stand, and which way he must face, for the first row of the clip to fall on the toy as it lies, turned by what his paws will turn it back by. */
void AStripes::Meet(bool bSwap, FVector2D& Mark, float& Heading) const
{
    if (Hunt.bPost)
    {
        // Square to one side of its foot plate, his chest a forearm's length from the pole. art/motion/post.py says how far.
        Heading = Hunt.Before.Rotator().Yaw * PI / 180 + Hunt.Skew * .35f;
        Mark = FVector2D(Post->GetActorLocation()) - FVector2D(FMath::Cos(Heading), FMath::Sin(Heading)) * 47.05f;
        return;
    }
    FToyPose Row = Hunt.Clip->Toy[0]; if (bSwap) Row = Row.Swapped();
    Row = Row.Under(Hunt.Before);
    auto Along_ = [](const FToyPose& P) { const FVector Y = P.Way.RotateVector(FVector::RightVector); return float(FMath::Atan2(Y.Y, Y.X)); };
    Heading = FRotator::NormalizeAxis(FMath::RadiansToDegrees(PI / 2 + Along_(Toy->Is) + Hunt.Skew - Along_(Row))) * PI / 180;
    Mark = FVector2D(Toy->Is.Place) - FVector2D(Row.Place).GetRotated(FMath::RadiansToDegrees(Heading) - 90);
}

/** The curves that lead from one place and heading to another with bends of one radius: turn, straight on, turn. Six to a side at most, points every 2 cm. */
void AStripes::Bends(const FStep& From, const FStep& To, float Round, TArray<TArray<FStep>>& Out)
{
    auto Left = [](float H) { return FVector2D(-FMath::Sin(H), FMath::Cos(H)); };
    for (const float First : {1.f, -1.f}) for (const float Second : {1.f, -1.f})
    {
        const FVector2D A = From.Place + Left(From.Heading) * First * Round, B = To.Place + Left(To.Heading) * Second * Round, Gap = B - A;
        const float Far = Gap.Size();
        float H = FMath::Atan2(Gap.Y, Gap.X), Straight = Far;
        if (First != Second)
        {
            if (Far < 2 * Round) continue;
            Straight = FMath::Sqrt(Far * Far - 4 * Round * Round);
            H += First * FMath::Asin(2 * Round / Far);
        }
        auto Turns = [](float Angle, float Sign) { float T = FMath::Fmod(Angle * Sign, 2 * PI); if (T < 0) T += 2 * PI; return T > 2 * PI - .01f ? 0.f : T; };
        const float T1 = Turns(H - From.Heading, First), T2 = Turns(To.Heading - H, Second);
        TArray<FStep>& Line = Out.AddDefaulted_GetRef();
        FStep P = From;
        auto Run = [&](float Length, float Bent)
        {
            const int32 N = FMath::CeilToInt(Length / 2); if (N <= 0) return;
            const float D = Length / N;
            for (int32 i = 0; i < N; ++i) { P.Heading += Bent * D / 2; P.Place += FVector2D(FMath::Cos(P.Heading), FMath::Sin(P.Heading)) * D; P.Heading += Bent * D / 2; Line.Add(P); }
        };
        Run(T1 * Round, First / Round); Run(Straight, 0); Run(T2 * Round, Second / Round);
    }
}

/** How far askew the toy may lie for a movement: he draws it straight as he takes hold of it, and one that he spins round anyway may lie more askew. */
float AStripes::Askew(const FStripesClip* Clip)
{
    float Spun = 0;
    for (const FToyPose& Row : Clip->Toy) Spun = FMath::Max(Spun, float(Row.Way.AngularDistance(Clip->Toy[0].Way)));
    return FMath::DegreesToRadians(Spun > 1 ? 40 : 25);
}

/** How long he takes to step round and over by so much on the spot, at his full pace. */
float AStripes::Effort(float Turn_, const FVector2D& Over) { return FMath::Max(FMath::Abs(Turn_) / .85f, float(Over.Size()) / 13); }

/** Nothing in the way of that, and floor under every paw. Paws set down on his toy count against it, in seconds. */
bool AStripes::StepsRound(float Turn_, const FVector2D& Over, float& Worse) const
{
    FCollisionQueryParams Query(NAME_None, false, this);
    const int32 N = FMath::Max(2, FMath::CeilToInt(Effort(Turn_, Over) / .3f));
    for (int32 i = 1; i <= N; ++i)
    {
        const float T = float(i) / N;
        const FVector Place = Spot + FVector(Over * T, 0);
        const FQuat Way(FVector::UpVector, Facing + Turn_ * T);
        if (GetWorld()->OverlapAnyTestByChannel(Place + Way.RotateVector(FVector(4, 0, 0)) + FVector(0, 0, 16), Way, ECC_WorldStatic, FCollisionShape::MakeBox(FVector(25, 7, 10)), Query)) return false;
        if (Into(Place + Way.RotateVector(FVector(Ahead + 8.5f, 0, 29)), 5) > 0) return false;
        for (const FVector& Paw : {FVector(15, 4, 0), FVector(15, -4, 0), FVector(-12, 4, 0), FVector(-12, -4, 0)})
        {
            const FVector2D P(Place + Way.RotateVector(Paw));
            if (FMath::Abs(Ground(P) - Spot.Z) > 3) return false;
            if (Toy) for (const float S : {-9.f, 0.f, 9.f}) if (FVector2D::Distance(P, FVector2D(Toy->Is.At(S))) < 7) { Worse += .35f; break; }
        }
    }
    return true;
}

/** Of all his movements with it, either end of it, and the ways to get there (stepping round, a turn on the spot and a few strides, a curve) the one that is soonest. */
bool AStripes::Pick()
{
    const bool bStands = Speed <= 0 && !bPath;
    const FStep Is = bPath ? On(Ahead) : FStep{FVector2D(Spot), Facing};
    const FVector Stood = Spot; const float Faced = Facing, Pace = Gaits.Num() ? FMath::Max(Gaits[0]->Pace(), 10.f) : 25.f;
    const FHunt Was = Hunt; FHunt Best = Hunt; Best.Way.Reset(); float Least = 1e9f;
    for (const FHunt::FWay& Has : Was.Ways) for (const bool bSwap : {false, true}) for (const float Part : {0.f, -.5f, .5f, -1.f, 1.f})
    {
        Hunt.Clip = Has.Clip; Hunt.Before = Has.Before; Hunt.bSwap = bSwap; Hunt.Skew = Part * Askew(Has.Clip);
        const float Extra = Has.Cost + .5f * FMath::Abs(Hunt.Skew);
        FVector2D Mark; float H; Meet(bSwap, Mark, H);
        const FVector2D Way(FMath::Cos(H), FMath::Sin(H)), To = Mark - Is.Place;
        if (Extra + To.Size() / 45 >= Least || FMath::Abs(Ground(Mark) - Stood.Z) > 3) continue;
        Spot = FVector(Mark, Stood.Z); Facing = H;
        const bool bRoom = Fits(Hunt.Clip) && Footing(Hunt.Clip);
        Spot = Stood; Facing = Faced;
        if (!bRoom) continue;
        const float Turn_ = FMath::FindDeltaAngleRadians(Is.Heading, H);
        if (Speed <= 0 && To.Size() < 50)
        {
            float Cost = Extra + .4f + Effort(Turn_, To);
            if (Cost < Least && StepsRound(Turn_, To, Cost) && Cost < Least) { Least = Cost; Best = Hunt; Best.Way.Reset(); Best.First = 0; }
        }
        if (Part != 0 && !bStands && FMath::Abs(Hunt.Skew - Was.Skew) > .01f) continue;
        for (const float First : {0.f, -.6f, .6f, -1.2f, 1.2f, -1.8f, 1.8f, -2.4f, 2.4f, 3.1f})
        {
            if (First != 0 && !bStands) break;
            const float Turning = First != 0 ? .5f + Effort(First, FVector2D::ZeroVector) : 0;
            if (Extra + Turning + 1.5f + (To.Size() - 25) / Pace >= Least) continue;
            float Worse = 0;
            if (First != 0 && !StepsRound(First, FVector2D::ZeroVector, Worse)) continue;
            const float H0 = Faced + First;
            const FStep Begins = bPath ? Nose : FStep{FVector2D(Stood) + FVector2D(FMath::Cos(H0), FMath::Sin(H0)) * Ahead, H0};
            for (const float Run : {45.f, 65.f, 90.f}) for (const float Round : {32.f, 44.f, 60.f})
            {
                // The straight stretch up to it needs the same room beside him as the way there.
                bool bStretch = true;
                for (float D = 0; D <= Run && bStretch; D += 6) for (const float S : {-14.f, 14.f}) bStretch &= FMath::Abs(Ground(Mark + Way * (Ahead - 25 - Run + D) + FVector2D(-Way.Y, Way.X) * S) - Stood.Z) < 3;
                if (!bStretch) continue;
                TArray<TArray<FStep>> Lines;
                Bends(Begins, {Mark + Way * (Ahead - Run), H}, Round, Lines);
                for (TArray<FStep>& Line : Lines)
                {
                    float Cost = Extra + Turning + Worse + 1.5f + (2 * Line.Num() + Run + 400 / Round) / Pace; bool bOpen = true;
                    for (int32 i = 0; i < Line.Num() && bOpen && Cost < Least; i += 3)
                    {
                        const FStep& P = Line[i]; const FVector2D Side(-FMath::Sin(P.Heading), FMath::Cos(P.Heading));
                        for (const float S : {-14.f, 14.f}) bOpen &= FMath::Abs(Ground(P.Place + Side * S) - Stood.Z) < 3;
                        // Round his toy, not over it.
                        if (Hunt.bPost) { for (const float S : {-14.f, 14.f}) bOpen &= FVector2D::Distance(P.Place + Side * S, FVector2D(Post->GetActorLocation())) > 17; }
                        else for (const float S : {-9.f, 0.f, 9.f}) Cost += .3f * FMath::Max(0.f, 20 - float(FVector2D::Distance(P.Place, FVector2D(Toy->Is.At(S)))));
                    }
                    if (!bOpen || Cost >= Least) continue;
                    for (float D = 2; D <= Run; D += 2) Line.Add({Mark + Way * (Ahead - Run + D), H});
                    Least = Cost; Best = Hunt; Best.First = First; Best.Way = MoveTemp(Line);
                }
            }
        }
    }
    Hunt = MoveTemp(Best); Hunt.Reached = 0;
    return Least < 1e9f;
}

bool AStripes::Sharpen(bool bOwn)
{
    auto No = [&](const TCHAR* Why) { if (!bOwn) Refuse(TEXT("post"), Why); return false; };
    const TArray<const FStripesClip*> Known = Library.All(TEXT("sharpen"));
    if (!Post || Known.IsEmpty()) return No(TEXT("he has no scratching post here"));
    if (!NearPost(400)) return No(TEXT("it is too far away"));
    if (Hunt.Clip || (Now == Known[0] && !bDone)) return true;
    if (Library.Hops(Posture, TEXT("stand")) < 0) return No(TEXT("could not get up"));
    FHunt New; New.bOwn = bOwn; New.bPost = true; New.Clip = Known[0];
    // From three sides: its ball on a string hangs on the fourth, and would be between him and the pole.
    for (const int32 i : {0, 1, 3}) { FHunt::FWay& One = New.Ways.AddDefaulted_GetRef(); One.Clip = Known[0]; One.Before = FTransform(FRotator(0, Post->GetActorRotation().Yaw + 90 * i, 0)); }
    New.Before = New.Ways[0].Before;
    Hunt = New;
    if (!Pick()) { Hunt = FHunt(); return No(TEXT("no room beside it")); }
    Want = FWant(); Crossing = FCrossing(); Wander = 0;
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f goes to scratch his post, %.0f cm away"), Clock, FVector::Dist2D(Post->GetActorLocation(), Spot));
    return true;
}

bool AStripes::Go(bool bOwn)
{
    auto No = [&](const TCHAR* Why) { if (!bOwn) Refuse(TEXT("toy"), Why); return false; };
    if (!Toy) return No(TEXT("he has no toy here"));
    if (Hunt.Clip || (Now->Toy.Num() && !bDone)) { UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f already plays"), Clock); return true; }
    if (Library.Hops(Posture, TEXT("stand")) < 0) return No(TEXT("could not get up"));
    FHunt New; New.bOwn = bOwn;
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips)
    {
        if (Clip->Toy.IsEmpty() || Clip->bLoop || (Clip->From != TEXT("stand") && Clip->From != TEXT("crouch"))) continue;
        TArray<const FStripesClip*> Way;
        if (!Library.Route(TEXT("stand"), Clip->From, Way)) continue;
        // What he did lately he likes less, by up to a second or two of going there.
        FHunt::FWay& One_ = New.Ways.AddDefaulted_GetRef();
        One_.Clip = Clip.Get(); One_.Cost = 1.6f * FMath::Exp((Clip->Used - Clock) / 90) + Dice().FRand() * .6f;
        // Going down into a crouch first may carry him on a little.
        for (const FStripesClip* One : Way) { const FVector4f R = One->RootAt(1); One_.Before = FTransform(FQuat(FVector::UpVector, FMath::DegreesToRadians(R.W)), FVector(R.X, R.Y, 0)) * One_.Before; }
    }
    if (New.Ways.IsEmpty()) return No(TEXT("has no such movement yet"));
    New.Clip = New.Ways[0].Clip; New.Before = New.Ways[0].Before;
    if (FMath::Abs(Toy->Is.Place.Z - AStripesToy::Lies - Spot.Z) > 4) return No(TEXT("it lies on another floor"));
    Hunt = New;
    if (!Pick()) { Hunt = FHunt(); return No(TEXT("no room beside it")); }
    Want = FWant(); Crossing = FCrossing(); Wander = 0;
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f goes to his toy for %s, %.0f cm away"), Clock, *Hunt.Clip->Name.ToString(), FVector::Dist2D(Toy->Is.Place, Spot));
    return true;
}

void AStripes::Seek(float Seconds)
{
    // A post is a wall to him, except when he means to go right up to it.
    const bool bUpTo = Post && ((Hunt.bPost && NearPost(110)) || (Now->Name == TEXT("sharpen") && !bDone));
    if (bUpTo != bPostOpen) { bPostOpen = bUpTo; TArray<AActor*> Solids; UGameplayStatics::GetAllActorsWithTag(this, TEXT("Post solid"), Solids); for (AActor* One : Solids) One->SetActorEnableCollision(!bUpTo); }
    if (!Hunt.Clip) return;
    auto Leave = [this](const TCHAR* Why) { UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f leaves his toy: %s"), Clock, Why); if (Crossing.bToy) Crossing = FCrossing(); Hunt = FHunt(); };
    const bool bGetsUp = Want.bOwn && Want.Word == TEXT("stand");
    if (!Wish.IsZero() && !bOnward) { Leave(TEXT("led away")); return; }
    if ((!Want.Word.IsNone() && !bGetsUp) || (Crossing.Clip && !Crossing.bToy)) { Leave(TEXT("asked for something else")); return; }
    if ((Hunt.Age += Seconds) > 45 || Hunt.Tries > 6) { Refuse(TEXT("toy"), TEXT("could not line himself up with it")); Leave(TEXT("gave up")); return; }
    bOnward = false; Alone = 0;
    if (Posture != TEXT("stand")) { if (Want.Word.IsNone()) Wants(true, TEXT("stand")); return; }
    if (!Now->bLoop && !Now->Steps()) return;
    if (bGetsUp) Want = FWant();
    if (Swing != 0 || Backing > 0) return;

    const FStep Is = bPath ? On(Ahead) : FStep{FVector2D(Spot), Facing};
    FVector2D Mark; float H; Meet(Hunt.bSwap, Mark, H);
    const FVector2D Way(FMath::Cos(H), FMath::Sin(H)), Side(-Way.Y, Way.X), To = Mark - Is.Place;
    const float Short = To | Way, Out = -(To | Side), Turn_ = FMath::FindDeltaAngleRadians(Is.Heading, H);
    const bool bStill = Speed <= 0 && Now->bLoop;
    auto Close = [&]() { Crossing = FCrossing(); Crossing.Clip = Hunt.Clip; Crossing.Mark = Mark; Crossing.Heading = H; Crossing.bToy = true; Crossing.bLined = true; };
    if (bStill)
    {
        // Up from wherever he lay he looks again how best to get at it.
        if (!Hunt.bLooked && !bPath)
        {
            Hunt.bLooked = true;
            if (!Pick()) { Leave(TEXT("no room beside it")); return; }
            UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f means to take it with %s, %.0f degrees askew: turns %.0f, then %d cm"), Clock, *Hunt.Clip->Name.ToString(), FMath::RadiansToDegrees(Hunt.Skew), FMath::RadiansToDegrees(Hunt.First), 2 * Hunt.Way.Num());
            return;
        }
        if (To.Size() <= (Crossing.bToy ? 12.5f : 2.5f) && FMath::Abs(Turn_) < (Crossing.bToy ? .5f : .1f)) { Close(); return; }
        float Worse = 0;
        const bool bNear = To.Size() < 50 && (Hunt.Way.IsEmpty() || To.Size() < 26);
        if (bNear && StepsRound(Turn_, To, Worse))
        {
            Crossing = FCrossing();
            if (Walking()) Stand();
            if (bPath && Still < 2.5f) return;      // He straightens first.
            if (!bPath) { ++Hunt.Tries; Swing = FMath::Abs(Turn_) < .02f ? .02f : Turn_; Sidle = To; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f steps round to his toy, %.0f cm and %.0f degrees"), Clock, To.Size(), FMath::RadiansToDegrees(Turn_)); return; }
        }
        if (Hunt.First != 0 && !bPath) { Swing = Hunt.First; Sidle = FVector2D::ZeroVector; Hunt.First = 0; return; }
        if (Crossing.bToy && Short < 20) { Crossing = FCrossing(); Hunt.Way.Reset(); }
    }
    if (Crossing.bToy) { Crossing.Mark = Mark; Crossing.Heading = H; return; }
    if (Hunt.bHalts) { if (!bStill) return; Hunt.bHalts = false; }

    // Along the line he chose. If he has strayed from it, or the toy has moved, he chooses again.
    const FVector2D Tip = bPath ? Nose.Place : FVector2D(Spot) + FVector2D(FMath::Cos(Facing), FMath::Sin(Facing)) * Ahead;
    TArray<FStep>& Line = Hunt.Way;
    while (Line.IsValidIndex(Hunt.Reached + 1) && FVector2D::DistSquared(Line[Hunt.Reached + 1].Place, Tip) <= FVector2D::DistSquared(Line[Hunt.Reached].Place, Tip)) ++Hunt.Reached;
    if (Line.IsEmpty() || FVector2D::Distance(Line.Last().Place, Mark + Way * Ahead) > 3 || FVector2D::Distance(Line[Hunt.Reached].Place, Tip) > 14 || Hunt.Reached > Line.Num() - 12)
    {
        ++Hunt.Tries;
        // With no way on at a walk he stops, and looks again from where he stands.
        if (!Pick()) { if (bStill) Leave(TEXT("no room beside it")); else { Wish = FVector2D::ZeroVector; Hunt.Way.Reset(); Hunt.bLooked = false; Hunt.bHalts = true; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f stops to look again"), Clock); } return; }
        UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f chooses his way to it, %d cm"), Clock, 2 * Line.Num());
        if (Line.IsEmpty()) return;
    }
    if (Short > 0 && Short < 95 && FMath::Abs(Out) < 5 && FMath::Abs(Turn_) < .25f && FMath::Abs((Tip - Mark) | Side) < 4 && FMath::Abs(FMath::FindDeltaAngleRadians(bPath ? Nose.Heading : Facing, H)) < .25f) { Close(); return; }
    const FVector2D Next_ = Hunt.Reached + 13 < Line.Num() ? Line[Hunt.Reached + 13].Place : Line.Last().Place + Way * 26;
    Wish = (Next_ - Tip).GetSafeNormal();
}

void AStripes::Chain()
{
    if (!Want.Word.IsNone() || !Wish.IsZero() || Posture == TEXT("stand") || Posture == TEXT("crouch")) return;
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips)
        if (Clip->Toy.Num() && !Clip->bLoop && Clip->From == Posture && Clip.Get() != Now) { Want.Clip = Clip.Get(); Want.Word = Clip->Name; Want.bOwn = true; return; }
}

void AStripes::Hand(float Seconds)
{
    if (!Toy) return;
    const FStripesClip* Has = Now->Toy.Num() && !bDone ? Now : nullptr;
    if (Has)
    {
        FToyPose Row = Has->ToyAt(At); if (bSwapped) Row = Row.Swapped();
        Row = Row.Under(GetActorTransform());
        if (Has != ToyIn)
        {
            Astray = {Toy->Is.Place - Row.Place, Toy->Is.Way * Row.Way.Inverse(), Toy->Is.Turn - Row.Turn, Toy->Is.Fold - Row.Fold}; Astray.Way.EnforceShortestArcWith(FQuat::Identity); AstrayFor = 0;
            // It lies still until the movement first stirs it, and is drawn straight from then on.
            AstrayFrom = 0;
            for (const FToyPose& One : Has->Toy) { if (FVector::Dist(One.Place, Has->Toy[0].Place) > .3f || One.Way.AngularDistance(Has->Toy[0].Way) > .035f) break; AstrayFrom += Has->Seconds / FMath::Max(1, Has->Toy.Num() - 1); }
            if (AstrayFrom >= Has->Seconds) AstrayFrom = 0;
            WorstOff = FMath::Max(WorstOff, float(Astray.Place.Size()));
            UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f takes his toy in %s at %.2f,%.2f heading %.2f, frame %d, %.1f cm and %.0f degrees out of place"), Clock, *Has->Name.ToString(), Spot.X, Spot.Y, FMath::RadiansToDegrees(Facing), Counted, Astray.Place.Size(), FMath::RadiansToDegrees(Astray.Way.GetAngle()));
        }
        AstrayFor += Seconds;
        const float Left = 1 - Smooth_((AstrayFor - AstrayFrom) / .6f);
        Row.Place += Astray.Place * Left; Row.Way = FQuat::Slerp(FQuat::Identity, Astray.Way, Left) * Row.Way; Row.Turn += Astray.Turn * Left; Row.Fold += Astray.Fold * Left;
        Toy->Hold(Row);
    }
    else if (ToyIn && bAlone)
    {
        // Let go, he often has another go at it after a moment, less often each time and the more tired he is.
        bKeen = Dice().FRand() < .75f * FMath::Pow(.6f, float(Bouts)) * (1 - .7f * Tired);
        if (bKeen) { ++Bouts; Alone = 0; Patience = Dice().FRandRange(1.2f, 4.f); } else Bouts = 0;
        UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f lets go of his toy%s"), Clock, bKeen ? TEXT(", but is not done with it") : TEXT(""));
    }
    ToyIn = Has;
    // What of him can press it: middle and radius, his coat pushed flat.
    static const TPair<const TCHAR*, float> Parts[] = {{TEXT("fingers_l"), 1.5f}, {TEXT("fingers_r"), 1.5f}, {TEXT("hand_l"), 1.5f}, {TEXT("hand_r"), 1.5f}, {TEXT("toes_l"), 1.6f}, {TEXT("toes_r"), 1.6f}, {TEXT("foot_l"), 1.6f}, {TEXT("foot_r"), 1.6f}, {TEXT("forearm_l"), 2}, {TEXT("forearm_r"), 2}, {TEXT("shin_l"), 2.2f}, {TEXT("shin_r"), 2.2f}, {TEXT("head"), 4}, {TEXT("chest"), 5}, {TEXT("belly"), 6}, {TEXT("pelvis"), 5}};
    TArray<FVector4> Balls;
    for (const auto& Part : Parts) if (const int32 Joint = Bone(Part.Key); Last.IsValidIndex(Joint)) Balls.Add(FVector4(Last[Joint], Part.Value));
    Toy->Step(Seconds, Balls, [this](const FVector2D& P) { return Top(P); });
    if (Has && Toy->Deep > WorstCore) { WorstCore = Toy->Deep; CoreAt = FString::Printf(TEXT("%s at %.2f, %.2f s"), *Has->Name.ToString(), At, Clock); }
}

/** -Eye=x,y,z,yaw,pitch,roll,degrees across: a camera that stays where it is put. */
bool AStripes::Fixed()
{
    static TArray<double> Eye; static bool bRead = false;
    if (!bRead)
    {
        bRead = true; FString Said; TArray<FString> V;
        if (FParse::Value(FCommandLine::Get(), TEXT("-Eye="), Said, false)) Said.ParseIntoArray(V, TEXT(","));
        if (V.Num() == 7) for (const FString& One : V) Eye.Add(FCString::Atod(*One));
    }
    if (Eye.IsEmpty()) return false;
    Camera->SetWorldLocationAndRotation(FVector(Eye[0], Eye[1], Eye[2]), FRotator(Eye[4], Eye[3], Eye[5]));
    Camera->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);     // Across, also in an upright picture.
    Camera->bOverrideAspectRatioAxisConstraint = true;
    Camera->SetFieldOfView(Eye[6]);
    if (!bFilming) Shoot();
    return true;
}
