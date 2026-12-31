// What Stripes does next. He finishes one movement before the next begins, a
// held key is honoured when he gets there, and a released one is forgotten.
#include "Stripes.h"

#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

namespace
{
    const FName StandUp(TEXT("stand"));
    const TCHAR* Postures[] = {TEXT("stand"), TEXT("sit"), TEXT("loaf"), TEXT("loaf_paw"), TEXT("lie"), TEXT("prop"), TEXT("side"), TEXT("back"), TEXT("sleep"), TEXT("crouch")};
}

void AStripes::Refuse(const FString& What, const TCHAR* Why)
{
    ++Refused;
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f refuses %s: %s, at %.0f,%.0f,%.0f heading %.0f"), Clock, *What, Why, Nose.Place.X, Nose.Place.Y, Spot.Z, FMath::RadiansToDegrees(Nose.Heading));
}

/** Sounds arrive later. Until then this only notes when he would make one. */
void AStripes::Say(FName Sound)
{
    const FString Folder = TEXT("/Game/Stripes/Sounds/") + Sound.ToString();
    TArray<FString> Can;
    for (int32 i = 1; i <= 8; ++i) { const FString Path = Folder + FString::FromInt(i); if (FPackageName::DoesPackageExist(Path)) Can.Add(Path); else break; }
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f sound %s%s"), Clock, *Sound.ToString(), Can.Num() ? TEXT("") : TEXT(" (none yet)"));
    if (!Can.Num()) return;
    const FString Path = Can[Dice().RandRange(0, Can.Num() - 1)];
    if (USoundBase* Wave = LoadObject<USoundBase>(nullptr, *(Path + TEXT(".") + FPackageName::GetShortName(Path))))
        UGameplayStatics::PlaySoundAtLocation(this, Wave, GetActorLocation() + FVector(0, 0, 25), .6f, Dice().FRandRange(.95f, 1.06f));
}

void AStripes::Heard(FName Event)
{
    UE_LOG(LogTemp, Verbose, TEXT("STRIPES %.2f event %s"), Clock, *Event.ToString());
    for (const TCHAR* Voice : {TEXT("meow"), TEXT("chatter"), TEXT("hiss"), TEXT("yawn"), TEXT("purr"), TEXT("trill"), TEXT("lick"), TEXT("land")})
        if (Event == Voice) Say(Event);
}

void AStripes::Begin(const FStripesClip* Clip, float From, bool bJoins)
{
    if (!Clip) return;
    if (Now != Clip || !Clip->bLoop) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f %s -> %s (%s to %s)"), Clock, Now ? *Now->Name.ToString() : TEXT("nothing"), *Clip->Name.ToString(), *Clip->From.ToString(), *Clip->To.ToString());
    ++Moves;
    Now = Clip; At = From; bBlend = bBlend || !bJoins; bDone = false;
    Clip->Used = Clock;
    RiseScale = 1;
    if (!Clip->bLoop) Did.Add(Clip->To, Clock);
}

bool AStripes::Fits(const FStripesClip* Clip) const
{
    if (Clip->Root.Num() < 2) return true;
    const FQuat Turned_(FVector::UpVector, Facing - PI / 2);
    FCollisionQueryParams Query(NAME_None, false, this);
    for (int32 i = 1; i <= 6; ++i)
    {
        const FVector4f R = Clip->RootAt(i / 6.f);
        if (FVector2D(R.X, R.Y).Size() < 4) continue;
        const FQuat Way = Turned_ * FQuat(FVector::UpVector, FMath::DegreesToRadians(R.W));
        const FVector Middle = Spot + Turned_.RotateVector(FVector(R.X, R.Y, 0));
        for (const FVector& At_ : {FVector(6, 17, 0), FVector(-6, 17, 0), FVector(6, -14, 0), FVector(-6, -14, 0)}) if (FMath::Abs(Ground(FVector2D(Middle + Way.RotateVector(At_))) - Spot.Z) > 3) return false;
        if (GetWorld()->OverlapAnyTestByChannel(Middle + FVector(0, 0, 16), Way, ECC_WorldStatic, FCollisionShape::MakeBox(FVector(7, 24, 10)), Query)) return false;
    }
    return true;
}

bool AStripes::Footing(const FStripesClip* Clip) const
{
    // He lies down only where the ground under him is even, sloping or not, and is less particular about sitting.
    if (Clip->To != TEXT("stand") && Rough() > (Clip->To == TEXT("sit") || Clip->To == TEXT("crouch") ? 3.5f : 1.5f)) return false;
    const FQuat Turned_(FVector::UpVector, Facing - PI / 2);
    for (int32 i = 0; i <= 20; ++i)
    {
        const float T = i / 20.f;
        if (Clip->Root.Num() > 1) for (int32 p = 0; p < Paws; ++p)
            if (Clip->Holds(p, T) && FMath::Abs(Ground(FVector2D(Spot + Turned_.RotateVector(Clip->Paw(p, T)))) - Spot.Z) > 3) return false;
        // Nor may his tail or anything else end up inside a ledge beside him.
        const FVector4f R = Clip->RootAt(T);
        for (int32 b = 0; b < Rest.Num(); ++b)
        {
            int32 By = b;
            while (By >= 0 && Clip->Map[By] == INDEX_NONE) By = Parents[By];        // His eyes go where his head goes.
            if (By < 0) continue;
            const FVector Joint = Spot + Turned_.RotateVector(Clip->Bone(T, Clip->Map[By]).TransformPosition(Rest[b].GetLocation()) + FVector(R.X, R.Y, 0));
            const float Top = Ground(FVector2D(Joint));
            if (Top > Spot.Z + 3 && Joint.Z < Top) return false;
        }
    }
    return true;
}

/** Square, straight and with every paw where it belongs. */
bool AStripes::Steady() const
{
    if (bPath) return false;
    for (const FPaw& Paw : Feet) if (Paw.Step >= 0 || (Paw.bLocked && FVector::Dist2D(Paw.Lock, Paw.Out) > .5f)) return false;
    return Straight >= 1;
}

void AStripes::Stand()
{
    Posture = StandUp;
    if (const FStripesClip* Hold = Library.Hold(StandUp, Now)) Begin(Hold, 0);
    else if (!Walking() && Gaits.Num()) Begin(Gaits[0], Gaits[0]->Exits.Num() ? Gaits[0]->Exits[0] : 0);
}

/** Whether a loop has just passed a moment he can leave it at. */
bool AStripes::MayLeave(float Earlier) const
{
    if (!Now->bLoop) return At >= 1;
    if (Now->IsHold() && Now->Has(TEXT("idle")) && (!Wish.IsZero() || !Want.Word.IsNone())) return true;     // Only breathing: he can go from any moment.
    if (!Now->Exits.Num()) return Now->Has(TEXT("idle")) || FMath::Frac(Earlier) > FMath::Frac(At);
    const float A = FMath::Frac(Earlier), B = FMath::Frac(At);
    for (const float Exit : Now->Exits) if (A <= B ? (Exit > A && Exit <= B) : (Exit > A || Exit <= B)) return true;
    return false;
}

/** Called only when a movement is over or may be left. */
void AStripes::Next()
{
    const bool bWish = !Wish.IsZero();
    TArray<const FStripesClip*> Way;
    if (bWish)
    {
        if (!Want.bOwn && !Want.Word.IsNone()) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f drops %s to walk"), Clock, *Want.Word.ToString());
        Want = FWant();
        if (Posture == StandUp)
        {
            // Start the stride at the moment that suits where his paws already are.
            const FStripesClip* Gait = Gaits.Num() ? Gaits[0] : nullptr;
            if (!Gait || Walking()) return;
            // Is there room for his first steps? If not he backs away, and a ledge needs a run-up of its own.
            float Need = 0, Room = 0;
            FCrossing Over;
            const FVector2D Way_(FMath::Cos(Facing), FMath::Sin(Facing));
            if (!Crossing.Clip && Wander <= 0 && !Hunt.Clip && Clock > NextLedge && FMath::Abs(FMath::FindDeltaAngleRadians(Facing, FMath::Atan2(Wish.Y, Wish.X))) < .8f && FindCrossing(FVector2D(Spot) + Way_ * 15, Facing, 90, false, Over))
            {
                // Close to it and askew, he squares up to the part abreast of him instead of walking on to where his nose points.
                FCrossing Abreast; const FVector2D Square(FMath::Cos(Over.Heading), FMath::Sin(Over.Heading));
                if (FindCrossing(FVector2D(Spot) + Square * 15, Over.Heading, 80, false, Abreast) && Abreast.Clip == Over.Clip && ((Abreast.Mark - FVector2D(Spot)) | Square) < 13) Over = Abreast;
                const float Gap = (Over.Mark - FVector2D(Spot)) | (Over.Clip == Abreast.Clip && Over.Mark == Abreast.Mark ? Square : Way_);
                // His first and last steps together cover about 21 cm, so a shorter gap wants a step back first.
                if (Gap < (Over.Rise > 0 ? -TooNear : -12)) Need = -Gap; else if (Gap > 13 && Gap < 23) Need = 24 - Gap; else { Crossing = Over; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f lines up to %s"), Clock, *Over.Clip->Name.ToString()); if (AtMark()) { if (!Now->IsHold()) Stand(); return; } }
            }
            if (!Crossing.Clip && Need <= 0)
            {
                const FStep Kept = Nose;
                Reface();      // Look from where his nose is now, half straightened or not, as that is where he sets off from.
                Bend = 0; Turned = FMath::FindDeltaAngleRadians(Facing, FMath::Atan2(Wish.Y, Wish.X)) < 0 ? -1 : 1;
                Choose(FMath::Clamp(FMath::FindDeltaAngleRadians(Facing, FMath::Atan2(Wish.Y, Wish.X)) * .075f, -1 / 24.f, 1 / 24.f), 48, Room);
                Nose = Kept;
                if (Room < 40) Need = 24;
            }
            if (Need > 0)
            {
                const float Behind = Clear(FVector2D(Spot) - Way_ * 14, Facing + PI, Need + 14, false);
                if (Behind < Need + 12 && FindSwing(FMath::Atan2(Wish.Y, Wish.X), Swing, Sidle, Stuck > 1)) { if (FMath::Abs(Swing) < .06f && FindCrossing(FVector2D(Spot) + Way_ * 15, Facing, 60, true, Over) && Over.Rise < 0) { Swing = 0; Sidle = FVector2D::ZeroVector; Crossing = Over; UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f can only go down from here"), Clock); if (!Now->IsHold()) Stand(); return; } UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f steps round %.0f degrees"), Clock, FMath::RadiansToDegrees(Swing)); if (!Now->IsHold()) Stand(); return; }
                if (Behind < Need + 12) { Refuse(TEXT("walk"), TEXT("no room in front or behind")); NextTry = Clock + 1.5f; ++Stuck; if (!Now->IsHold()) Stand(); return; }
                Stuck = 0;
                UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f backs up %.0f cm"), Clock, Need);
                Backing = Need;
            }
            Relay();
            if (Backing <= 0) for (const FStripesClip* Clip : Library.All(TEXT("walk_start"))) if (Clip->Steps() && Clip->From == StandUp) { Speed = 0; Begin(Clip); return; }
            const float Best = Match(Gait);
            Speed = 0;
            Begin(Gait, Best);
            return;
        }
        if (Library.Route(Posture, StandUp, Way)) { Begin(Way[0]); return; }
        Refuse(TEXT("walk"), TEXT("knows no way to stand from here, so he is eased up"));
        Stand();
        return;
    }
    else if (!Want.Word.IsNone())
    {
        const FName To = Want.Clip ? Want.Clip->From : Want.Posture;
        if (Posture == To && Want.Clip)
        {
            const FStripesClip* Clip = Want.Clip;
            if (!Crossing.Clip && !(Fits(Clip) && Footing(Clip))) { Refuse(Clip->Name.ToString(), TEXT("no room for it here")); Want = FWant(); if (!Now->IsHold()) Stand(); return; }
            Rounds = Clip->bLoop ? Dice().RandRange(2, 5) : 0;
            Did.Add(Want.Word, Clock);
            const float Rise = Crossing.Rise;
            Want = FWant();
            Begin(Clip);
            if (FMath::Abs(Clip->Rise()) > 5) RiseScale = Rise / Clip->Rise();
            return;
        }
        if (Posture == To) { Did.Add(Want.Word, Clock); Want = FWant(); }
        else if (Library.Route(Posture, To, Way))
        {
            // Sitting shifts him back a little, and lying down swings his tail round. Both ways must be clear, as getting up again is never refused.
            const FStripesClip* First = Way[0];
            TArray<const FStripesClip*> Up;
            if (To != StandUp && !Crossing.Clip && Library.Route(To, StandUp, Up)) Way.Append(Up);
            if (To == StandUp || Crossing.Clip || !Way.ContainsByPredicate([this](const FStripesClip* Clip) { return !Footing(Clip); })) { Begin(First); return; }
            Refuse(Want.Word.ToString(), TEXT("no room for it here")); Want = FWant();
        }
        else { Refuse(Want.Word.ToString(), TEXT("knows no way there from here")); Want = FWant(); }
    }
    // Nothing pressing: keep the posture he is in.
    if (Now->IsHold() && Now->From == Posture && Rounds > 0) return;
    const FStripesClip* Hold = Library.Hold(Posture, Now);
    if (Hold) { if (Hold != Now) Begin(Hold); }
    else if (Posture == StandUp) Stand();
    // Otherwise he keeps the last frame of what brought him here.
}

/** Remember one wish at a time. Returns false when he cannot do it. */
/** Every pose that he can rest in is a posture, whichever clips bring it. */
bool AStripes::IsPosture(const FString& Word) const
{
    for (const TCHAR* P : Postures) if (Word == P) return true;
    const FName Is(*Word);
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips) if (!Clip->Steps() && (Clip->From == Is || Clip->To == Is)) return true;
    return false;
}

bool AStripes::Wants(bool bOwn, const FString& Asked)
{
    FString Word = Asked;
    if (Word == TEXT("loaf") && Posture == TEXT("loaf") && Library.Hops(Posture, TEXT("loaf_paw")) > 0) Word = TEXT("loaf_paw");
    FWant New; New.Word = FName(*Word); New.bOwn = bOwn;
    if (IsPosture(Word))
    {
        New.Posture = New.Word;
        if (Posture == New.Word && !Walking()) { if (!bOwn) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f already %s"), Clock, *Word); return true; }
        if (Library.Hops(New.Word, StandUp) < 0) { Refuse(Word, TEXT("could not get up again")); return false; }
        if (Library.Hops(Posture, New.Word) < 0) { Refuse(Word, TEXT("knows no way there from here")); return false; }
    }
    else
    {
        // Of the ways to do it, prefer the nearest posture, then the one he did longest ago.
        float Least = 1e9f;
        for (const FStripesClip* Clip : Library.All(Word == TEXT("poke") && Library.All(TEXT("play")).Num() ? TEXT("play") : *Word))
        {
            if (Clip->Travels() || Clip->Steps() || FMath::Abs(Clip->Rise()) > 5 || (Clip->Toy.Num() && !Word.StartsWith(TEXT("toy")))) continue;
            const int32 Far = Library.Hops(Posture, Clip->From);
            if (Far < 0 || Library.Hops(Clip->To, StandUp) < 0 || (Word == TEXT("idle") && (Clip->bLoop || Far > 0))) continue;
            const float Cost = Far * 100 + 60 * FMath::Exp((Clip->Used - Clock) / 60) + Dice().FRand() * 8;
            if (Cost < Least) { Least = Cost; New.Clip = Clip; }
        }
        if (!New.Clip) { if (!bOwn) Refuse(Word, TEXT("has no such movement yet")); return false; }
    }
    if (!bOwn) UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f asked to %s while in %s"), Clock, *Word, Now ? *Now->Name.ToString() : TEXT("nothing"));
    Want = New;
    Crossing = FCrossing();
    return true;
}

/** Left alone he picks what to do: rarely the same thing twice running, lazier as he tires. */
void AStripes::Think(float Seconds)
{
    if (!Want.Word.IsNone() && (Want.Age += Now && !Now->bLoop ? 0 : Seconds) > 12) { if (!Want.bOwn) Refuse(Want.Word.ToString(), TEXT("waited too long")); Want = FWant(); }
    const bool bResting = Posture != StandUp && Posture != TEXT("sit") && Posture != TEXT("crouch");     // Lying down one way or another.
    Tired = FMath::Clamp(Tired + Seconds * (Posture == TEXT("sleep") ? -1 / 70.f : bResting ? 1 / 200.f : Speed > 0 ? 1 / 90.f : 1 / 140.f), 0.f, 1.f);
    Seated += Seconds;
    if (!bAlone) return;

    if (Wander > 0)
    {
        if (Posture == StandUp) Wander -= Seconds;
        const FVector2D To = WanderTo - Nose.Place;
        if (Wander <= 0 || To.Size() < 12) Wander = 0; else Wish = To.GetSafeNormal();
        if (Wander <= 0) { Alone = 0; Patience = Dice().FRandRange(3.f, 8.f); }
        return;
    }
    if (!Wish.IsZero() || !Want.Word.IsNone() || Hunt.Clip || !Now || (!Now->IsHold() && !(Walking() && Speed <= 0)) || Rounds > 0) { Alone = 0; return; }
    Alone += Seconds;
    if (Alone < Patience) return;

    if (bKeen)
    {
        bKeen = false;
        if (Toy && FMath::Abs(Toy->Is.Place.Z - Spot.Z) < 8 && FVector::Dist2D(Toy->Is.Place, Spot) < 260 && Go(true)) { Did.Add(TEXT("toy"), Clock); UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f goes back to his toy, time %d"), Clock, Bouts); Alone = 0; return; }
        Bouts = 0;
    }
    struct FChoice { FString Word; float Weight; };
    TArray<FChoice> Can;
    const bool bUp = Posture == StandUp, bSit = Posture == TEXT("sit");
    if (Posture == TEXT("sleep")) { if (Tired < .15f) Can = {{TEXT("loaf"), 2}, {TEXT("lie"), 2}, {TEXT("yawn"), 2}, {TEXT("stretch"), 1}}; }
    else if (bUp) Can = {{TEXT("sit"), 5}, {TEXT("loaf"), 2 + 3 * Tired}, {TEXT("lie"), 2 + 3 * Tired}, {TEXT("wash"), 1.5f}, {TEXT("stretch"), Seated > 40 ? 3.f : .6f}, {TEXT("wander"), 3 * (1 - Tired)}, {TEXT("look"), 2}, {TEXT("sniff"), 1.2f}, {TEXT("look_up"), .8f}, {TEXT("crouch"), .3f}, {TEXT("poke"), .4f}, {TEXT("pounce"), .3f * (1 - Tired)}, {TEXT("meow"), .4f}, {TEXT("trill"), .3f}, {TEXT("roll"), .5f}, {TEXT("shake"), .5f}, {TEXT("scratch"), .5f}};
    else if (bSit) Can = {{TEXT("wash"), 5}, {TEXT("loaf"), 2 + 3 * Tired}, {TEXT("lie"), 1.5f + 2 * Tired}, {TEXT("yawn"), 1 + Tired}, {TEXT("stand"), 1.2f * (1 - Tired)}, {TEXT("look"), 2}, {TEXT("look_back"), 1}, {TEXT("poke"), .7f}, {TEXT("scratch"), 1}, {TEXT("meow"), .4f}, {TEXT("chatter"), .2f}, {TEXT("wander"), 2 * (1 - Tired)}};
    else Can = {{TEXT("sleep"), 1 + 6 * Tired}, {TEXT("knead"), 1 - Tired}, {TEXT("wash"), 1.2f}, {TEXT("yawn"), 1.4f}, {TEXT("loaf"), 1}, {TEXT("loaf_paw"), 1}, {TEXT("lie"), 1}, {TEXT("side"), 1}, {TEXT("back"), .4f}, {TEXT("roll"), .6f}, {TEXT("sit"), 1.4f * (1 - Tired)}, {TEXT("stretch"), Seated > 60 ? 2.f : .2f}, {TEXT("wander"), Seated > 25 ? 4 * (1 - Tired) : 0.f}};
    if (Posture != TEXT("sleep"))
    {
        // Small things to do where he is, and any other way of resting that he has learned.
        Can.Add({TEXT("idle"), 2.5f});
        if (bResting) for (const TSharedPtr<FStripesClip>& Clip : Library.Clips)
        {
            const FString To = Clip->To.ToString();
            if (!Clip->bLoop && !Clip->Steps() && Clip->Toy.IsEmpty() && Clip->To != StandUp && Clip->To != TEXT("crouch") && !Can.ContainsByPredicate([&](const FChoice& C) { return C.Word == To; })) Can.Add({To, 1});
        }
    }
    // His post, most of all when he has slept, and his toy, if they are somewhere near.
    if (Posture != TEXT("sleep") && NearPost(260)) Can.Add({TEXT("post"), Seated > 40 ? 3.f : 1.4f});
    if (Toy && Posture != TEXT("sleep") && FMath::Abs(Toy->Is.Place.Z - Spot.Z) < 8 && FVector::Dist2D(Toy->Is.Place, Spot) < 260) Can.Add({TEXT("toy"), 3 * (1 - Tired)});
    auto Way = [this](const FString& Word)
    {
        if (IsPosture(Word)) return Library.Hops(Posture, FName(*Word));
        int32 Least = 9;
        for (const FStripesClip* Clip : Library.All(*Word)) if (!Clip->Travels() && !Clip->Steps() && !(Word == TEXT("idle") && (Clip->bLoop || Clip->From != Posture))) { const int32 Far = Library.Hops(Posture, Clip->From); if (Far >= 0) Least = FMath::Min(Least, Far + 1); }
        return Least;
    };
    float Sum = 0;
    for (FChoice& C : Can)
    {
        if (FName(C.Word) == Posture) C.Weight = 0;
        if (C.Word == TEXT("idle") && Way(C.Word) > 1) C.Weight = 0;
        if (const float* When = Did.Find(FName(C.Word))) C.Weight *= 1 - .97f * FMath::Exp((*When - Clock) / 110);
        // He would rather shift where he lies than get all the way up for it.
        if (!bUp && FName(C.Word) != TEXT("wander") && Way(C.Word) > 1) C.Weight *= FMath::Pow(.45f, float(Way(C.Word) - 1));
        Sum += C.Weight;
    }
    for (int32 Try = 0; Try < 6 && Sum > 0; ++Try)
    {
        float Pick = Dice().FRand() * Sum; int32 i = 0;
        while (i < Can.Num() - 1 && (Pick -= Can[i].Weight) > 0) ++i;
        const FString Word = Can[i].Word;
        bool bChosen = false;
        if (Word == TEXT("look")) { Did.Add(TEXT("look"), Clock); NextLook = 0; bChosen = true; }
        else if (Word == TEXT("wander"))
        {
            const float H = Nose.Heading + Dice().FRandRange(-1.7f, 1.7f);
            if (Gaits.Num() && Clear(Nose.Place, H, 70) >= 70)
            {
                WanderTo = Nose.Place + FVector2D(FMath::Cos(H), FMath::Sin(H)) * Dice().FRandRange(45.f, 110.f);
                if (WanderTo.Size() > 200) WanderTo *= .3f;     // Drift back towards where he started.
                Wander = 7; Did.Add(TEXT("wander"), Clock); bChosen = true;
            }
        }
        else if (Word == TEXT("meow") || Word == TEXT("trill") || Word == TEXT("chatter")) { Press(Word); Did.Add(FName(*Word), Clock); bChosen = true; }
        else if (Word == TEXT("post")) { bChosen = Sharpen(true); if (bChosen) Did.Add(TEXT("post"), Clock); }
        else if (Word == TEXT("toy")) { bChosen = Go(true); if (bChosen) Did.Add(TEXT("toy"), Clock); }
        else bChosen = Wants(true, Word);
        if (bChosen) { UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f chooses %s from %s, tired %.2f"), Clock, *Word, *Posture.ToString(), Tired); break; }
        Sum -= Can[i].Weight; Can[i].Weight = 0;
    }
    Alone = 0;
    Patience = Posture == TEXT("sleep") ? Dice().FRandRange(15.f, 40.f) : bResting ? Dice().FRandRange(9.f, 26.f) : Dice().FRandRange(4.f, 12.f);
}

/** The joint of his that a line passes through or close by. */
int32 AStripes::Under(const FVector& From, const FVector& Way) const
{
    int32 Best = INDEX_NONE; float Nearest = 1e9f;
    for (int32 i = 1; i < Last.Num(); ++i)
    {
        const FString Name = Index.FindKey(i)->ToString();
        const float Size = Name.StartsWith(TEXT("tail")) ? 2.6f : Name.StartsWith(TEXT("ear")) ? 2.4f : (Name == TEXT("belly") || Name.StartsWith(TEXT("lumbar")) || Name.StartsWith(TEXT("thorax")) || Name == TEXT("pelvis")) ? 9.f : Name == TEXT("head") ? 6.f : Name.StartsWith(TEXT("eye")) ? 0.f : 4.f;
        if (Size <= 0 || FMath::PointDistToLine(Last[i], Way, From) > Size) continue;
        const float Depth = ((Last[i] - From) | Way) - Size;
        if (Depth > 0 && Depth < Nearest) { Nearest = Depth; Best = i; }
    }
    return Best;
}

void AStripes::Touch(int32 Joint, bool bStroke)
{
    if (!Last.IsValidIndex(Joint)) return;
    const FString Name = Index.FindKey(Joint)->ToString();
    const FName Prior = Region;
    Region = Name.StartsWith(TEXT("ear")) ? TEXT("ear") : (Name == TEXT("head") || Name.StartsWith(TEXT("neck"))) ? TEXT("head") : Name.StartsWith(TEXT("tail")) ? TEXT("tail")
        : (Name == TEXT("belly") || Name == TEXT("chest")) ? TEXT("belly") : (Name.StartsWith(TEXT("hand")) || Name.StartsWith(TEXT("fingers")) || Name.StartsWith(TEXT("foot")) || Name.StartsWith(TEXT("toes")) || Name.StartsWith(TEXT("forearm")) || Name.StartsWith(TEXT("shin"))) ? TEXT("paw") : Name == TEXT("pelvis") ? TEXT("rump") : TEXT("back");
    TouchSide = Name.EndsWith(TEXT("_l")) ? -1 : Name.EndsWith(TEXT("_r")) ? 1 : (((GetActorTransform().InverseTransformPosition(Focus - FRotator(Pitch, Yaw, 0).Vector() * Distance)).X > 0) ? -1.f : 1.f);
    Touched = 0; Alone = 0;
    if (bStroke)
    {
        if (Region == TEXT("tail") || Region == TEXT("paw") || (Region == TEXT("belly") && Posture != TEXT("back"))) Annoyed += .25f;
        else { if (Petted < 1 && Petted + .34f >= 1) Say(TEXT("purr")); Petted = FMath::Min(Petted + .34f, 3.f); Annoyed = FMath::Max(0.f, Annoyed - .2f); }
    }
    else Annoyed += Region == TEXT("head") || Region == TEXT("back") ? .5f : 1.f;
    UE_LOG(LogTemp, Display, TEXT("STRIPES %.2f %s on the %s (%s), petted %.1f, annoyed %.1f"), Clock, bStroke ? TEXT("stroked") : TEXT("poked"), *Region.ToString(), *Name, Petted, Annoyed);
    if (Region == TEXT("ear")) Twitch.Flick(TouchSide > 0, 24);
    if (Region == TEXT("back") && (!bStroke || Twitch.Own.FRand() < .15f)) Twitch.Ripple(2);
    if (Region == TEXT("paw"))
    {
        const int32 Paw = (Name.StartsWith(TEXT("foot")) || Name.StartsWith(TEXT("toes")) || Name.StartsWith(TEXT("shin")) ? 2 : 0) + (TouchSide > 0);
        if (Speed <= 0 && Now && (Posture == StandUp || (Posture == TEXT("sit") && Paw < 2)) && Now->bLoop) Feet[Paw].Lift = 1;
    }
    if (!Want.Word.IsNone() || !Wish.IsZero()) return;

    // Being bothered enough makes him do something about it.
    if (Annoyed > 4) { Annoyed = 1; Say(TEXT("hiss")); if (Posture != StandUp) Wants(true, TEXT("stand")); else { const float H = Nose.Heading + TouchSide * -.7f; WanderTo = Nose.Place + FVector2D(FMath::Cos(H), FMath::Sin(H)) * 90; Wander = 5; } return; }
    if (Posture == TEXT("sleep")) { Tired = FMath::Min(Tired, .5f); Wants(true, Library.Hops(Posture, TEXT("loaf")) > 0 ? TEXT("loaf") : TEXT("lie")); return; }
    // A movement made for this touch, if one starts from the posture he is in. A real fright only when he has had enough.
    const FString Kind = bStroke ? TEXT("pet_") : TEXT("react_"), Any = bStroke ? TEXT("affection") : TEXT("startle"), Where = Region == TEXT("ear") ? FString(TEXT("head")) : Region.ToString(), Wrong = TouchSide > 0 ? TEXT("_l") : TEXT("_r");
    if (bStroke && Petted <= .9f) return;
    TArray<FString> Look_For = {Kind + Where, Any};
    if (!bStroke && Annoyed > 2.5f) Swap(Look_For[0], Look_For[1]);
    for (const FString& Word : Look_For)
        for (const bool bEither : {false, true})
            for (const FStripesClip* Clip : Library.All(*Word))
                if (!Clip->bLoop && !Clip->Travels() && Clip->From == Posture && (bEither || !Clip->Name.ToString().EndsWith(Wrong)) && Clock - Clip->Used > (Prior == Region ? 6 : 2)) { Want = FWant(); Want.Word = Clip->Name; Want.Clip = Clip; Want.bOwn = true; return; }
}

/** Is there a ledge ahead that he can climb, step down from or jump? */
bool AStripes::FindCrossing(const FVector2D& From, float Heading, float Far, bool bJump, FCrossing& Out) const
{
    const FVector2D Way(FMath::Cos(Heading), FMath::Sin(Heading));
    const float Floor = Spot.Z;
    FCollisionQueryParams Query(NAME_None, false, this);
    FHitResult Hit;
    float Rise = 0;
    // Up: the face of something in front. Down: the face he is standing above.
    if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(From, Floor + 4), FVector(From + Way * Far, Floor + 4), ECC_WorldStatic, Query))
    {
        Rise = Ground(FVector2D(Hit.ImpactPoint - Hit.ImpactNormal * 6)) - Floor;
        if (Rise < 0) return false;      // a thin thing with the drop behind it, like an armrest
    }
    else
    {
        float D = 0;
        while (D < Far && Ground(From + Way * D) > Floor - 3) D += 3;
        if (D >= Far) return false;
        for (float E = 0; E < D; E += 3) for (const float S : {-7.f, 0.f, 7.f}) if (Ground(From + Way * E + FVector2D(-Way.Y, Way.X) * S) > Floor + 3) return false;     // not through an armrest
        const FVector2D Over = From + Way * D;
        Rise = Ground(Over) - Floor;
        if (Rise < -400 || !GetWorld()->LineTraceSingleByChannel(Hit, FVector(Over, Floor - 2), FVector(Over - Way * 12, Floor - 2), ECC_WorldStatic, Query)) return false;
        Hit.ImpactNormal *= -1;
    }
    if (FMath::Abs(Rise) < 5) return false;
    const FVector2D In = -FVector2D(Hit.ImpactNormal).GetSafeNormal(), Edge(Hit.ImpactPoint);
    if (In.IsZero() || (In | Way) < .55f) return false;     // Only when he means to go that way.

    // A careful climb or step when he can reach, a jump when asked or when he cannot.
    float Least = 1e9f;
    for (const TSharedPtr<FStripesClip>& Clip : Library.Clips)
    {
        const float Knows = Clip->Rise();
        if (Clip->From != StandUp || Clip->bLoop || Knows * Rise <= 0 || FMath::Abs(Knows) < 5) continue;
        const float Ratio = Rise / Knows;
        const bool bLeap = Clip->Name.ToString().Contains(TEXT("jump")) || Clip->Has(TEXT("jump"));
        if (Ratio < (bLeap ? .5f : .75f) || Ratio > (bLeap ? 1.5f : 1.25f)) continue;
        const float Cost = (bLeap == bJump ? 0 : bJump ? 200 : 100) + FMath::Abs(Ratio - 1) * 20 + Dice().FRand();
        if (Cost < Least) { Least = Cost; Out.Clip = Clip.Get(); }
    }
    if (!Out.Clip) return false;
    // All four paws need somewhere to land, and nothing in the way.
    Out.Rise = Rise; Out.Heading = FMath::Atan2(In.Y, In.X); Out.Mark = Edge - In * Out.Clip->Edge;
    const FVector4f End = Out.Clip->Root.Last();
    const FVector2D Land = Out.Mark + In * End.Y, Side(-In.Y, In.X);
    for (const float A : {-15.f, 0.f, 18.f}) for (const float B : {-6.f, 6.f}) if (FMath::Abs(Ground(Land + In * A + Side * B) - Floor - Rise) > 2) return false;
    const FVector Middle(Land, Floor + Rise + 18);
    return !GetWorld()->OverlapAnyTestByChannel(Middle, FRotator(0, FMath::RadiansToDegrees(Out.Heading), 0).Quaternion(), ECC_WorldStatic, FCollisionShape::MakeBox(FVector(26, 7, 10)), Query);
}
