// The last thing done to his pose: his paws, legs and body fitted to the ground under him.
// Everything before this believes the floor is flat. On a flat floor this changes nothing at all.
#include "Stripes.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
    const TCHAR* Limb_[Paws][3] = {{TEXT("upperarm_l"), TEXT("forearm_l"), TEXT("hand_l")}, {TEXT("upperarm_r"), TEXT("forearm_r"), TEXT("hand_r")}, {TEXT("thigh_l"), TEXT("shin_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("shin_r"), TEXT("foot_r")}};
    const TCHAR* Tip_[Paws] = {TEXT("fingers_l"), TEXT("fingers_r"), TEXT("toes_l"), TEXT("toes_r")};
    const FVector Sole_[Paws] = {{3.1, 14.6, .5}, {-3.1, 14.6, .5}, {3.5, -11.2, .5}, {-3.5, -11.2, .5}};
    constexpr float Middle = 2;             // Halfway between his front and hind paws.
    constexpr float Pad = 2.4f;             // How far his toes reach past the middle of the paw.
    constexpr float Heel = 2.8f;            // And its joint behind it.
    float Ease(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
}

/** The test course, unless the level has uneven ground of its own or a film is being made. Then finds out where he can step. */
void AStripes::Survey()
{
    bool bHas = false; for (TActorIterator<AActor> It(GetWorld()); It && !bHas; ++It) bHas = It->ActorHasTag(TEXT("Terrain"));
    if (!bHas && !FParse::Param(FCommandLine::Get(), TEXT("NoCourse")) && !FCString::Strifind(FCommandLine::Get(), TEXT("-Take")))
        GetWorld()->SpawnActor<AStripesCourse>(FVector(-90, 0, 0), FRotator(0, 180, 0));
    Uneven.Gather(GetWorld(), StepUp);
}

/** How far the ground at a place is above the flat floor he believes in. Around is the height to look near. */
float AStripes::Bump(const FVector2D& Place, float Around, FVector* Normal) const
{
    float Z; FVector N;
    if (Normal) *Normal = FVector::UpVector;
    if (!Uneven.Hit(Place, Spot.Z + Around + TraceLength, Spot.Z + FMath::Max(Around - TraceLength, -1.f), Z, N) || Z <= Spot.Z) return 0;
    if (Normal) *Normal = N;
    return Z - Spot.Z;
}

/** The slope his body stands at, at a place on the flat floor. */
float AStripes::Tilted(const FVector2D& Place) const
{
    const FVector2D Off = Place - FVector2D(Spot), Way(FMath::Cos(Facing), FMath::Sin(Facing));
    return Lean.Z + Lean.X * (Off | FVector2D(Way.Y, -Way.X)) + Lean.Y * ((Off | Way) - Middle);
}

/** How far the ground under him strays from one even slope. */
float AStripes::Rough() const
{
    if (!Uneven.Near(FVector2D(Spot), 40)) return 0;
    const FVector2D Way(FMath::Cos(Facing), FMath::Sin(Facing)), Side(Way.Y, -Way.X);
    double S = 0, Sx = 0, Sy = 0, Xx = 0, Yy = 0; TArray<FVector, TInlineAllocator<21>> All;
    for (int32 i = -1; i <= 1; ++i) for (int32 j = -3; j <= 3; ++j)
    {
        const double X = i * 6, Y = j * 5, Z = Bump(FVector2D(Spot) + Side * X + Way * (Y + Middle), Lean.Z);
        All.Add(FVector(X, Y, Z)); S += Z; Sx += X * Z; Sy += Y * Z; Xx += X * X; Yy += Y * Y;
    }
    float Most = 0; for (const FVector& P : All) Most = FMath::Max(Most, float(FMath::Abs(P.Z - S / All.Num() - Sx / Xx * P.X - Sy / Yy * P.Y)));
    return Most;
}

FTransform AStripes::Plant(TArray<FTransform>& Bones, const FTransform& Here, float Seconds)
{
    const bool bNear = Uneven.Near(FVector2D(Here.GetLocation()), 60);
    if (!bNear)
    {
        bool bIdle = Lean.IsNearlyZero(.001) && Drop < .001f;
        for (const FFoothold& Hold : Holds) bIdle &= FMath::Abs(Hold.Rise) < .001f;
        if (bIdle)
        {
            Lean = LeanRate = FVector::ZeroVector; bLeaning = false; Drop = 0; for (FFoothold& Hold : Holds) Hold = FFoothold();
            Body->SetRelativeLocation(FVector::ZeroVector);
            return Here;
        }
    }
    const float Amount = FMath::Clamp(PawAlpha, 0.f, 1.f);
    const bool bLow = Posture != TEXT("stand") || Now->To != TEXT("stand"), bAir = Now->Has(TEXT("jump")) || FMath::Abs(Now->Rise()) > 5;
    auto Toward = [Seconds](float Rate) { return 1 - FMath::Exp(-FMath::Max(Rate, 0.f) * Seconds); };
    Planting = FMath::Lerp(Planting, bAir ? 0.f : FMath::GetMappedRangeValueClamped(FVector2f(60, 130), FVector2f(1, RunAlpha), Speed), Toward(PawInterpSpeed));
    Lying = FMath::Lerp(Lying, bLow ? 1.f : 0.f, Toward(4));
    Steadied = FMath::Lerp(Steadied, !bLow && Now->bLoop ? 1.f : 0.f, Toward(4));

    // Each paw: the ground where it is, and what it is about to meet.
    struct FLeg { int32 A, B, C, T; FVector Local, Sole, Spoke; FQuat Hand, Toe; float High, Weight; } Legs[Paws];
    const FVector Forward = Here.TransformVectorNoScale(FVector(0, 1, 0));
    FVector Point[Paws]; float Under_[Paws];
    for (int32 p = 0; p < Paws; ++p)
    {
        FLeg& L = Legs[p]; FFoothold& Hold = Holds[p];
        L.A = Bone(Limb_[p][0]); L.B = Bone(Limb_[p][1]); L.C = Bone(Limb_[p][2]); L.T = Bone(Tip_[p]);
        if (L.A < 0 || L.B < 0 || L.C < 0 || L.T < 0) return Here;
        L.Local = Rest[L.T].InverseTransformPosition(Sole_[p]);
        L.Sole = Bones[L.T].TransformPosition(L.Local); L.Hand = Bones[L.C].GetRotation(); L.Toe = Bones[L.T].GetRotation();
        L.Spoke = L.Hand.UnrotateVector(Bones[L.T].GetLocation() - Bones[L.C].GetLocation());
        const FVector World = Here.TransformPosition(L.Sole); const FVector2D P(World);
        L.High = World.Z - Spot.Z; L.Weight = 1 - Ease((L.High - 5) / 6);       // A paw he has raised to his mouth goes with his body.
        const FVector2D Moved = Hold.bKnown ? P - Hold.Was : FVector2D::ZeroVector;
        if (Moved.Size() > 12) Hold.bKnown = false;      // He was put somewhere else.
        const float Around = Tilted(P);
        FVector N; const float Flat = Bump(P, Around, &N);
        const FVector2D Grade = N.Z > .5 ? FVector2D(-N.X, -N.Y) / N.Z : FVector2D::ZeroVector;
        const bool bHeld = Feet[p].bLocked && Feet[p].Step < 0;
        float Goal = Flat, Back = 0;
        // Swinging, it rises before it gets to a step, not in it.
        if (!bHeld && Hold.bKnown && Seconds > 0 && Moved.Size() > .05)
        {
            const FVector2D Way = Moved.GetSafeNormal(); const float Far = FMath::Min(8.f, float(Moved.Size()) / Seconds * .1f) + Pad;
            for (float D = 1; D <= Far; D += 1) Goal = FMath::Max(Goal, Bump(P + Way * D, Around) - float(Grade | Way) * D);
        }
        // Coming down off a step its heel clears the edge before it sinks.
        if (!bHeld) for (float D = .5f; D <= Heel; D += .5f) Goal = FMath::Max(Goal, Bump(P - FVector2D(Forward) * D, Around) + float(Grade | FVector2D(Forward)) * D);
        // Set down with its toes or its heel in the face of a step, it is moved clear of it.
        for (float D = .4f; D < Heel; D += .4f) if (Bump(P - FVector2D(Forward) * D, Around) + (Grade | FVector2D(Forward)) * D > Flat + 1.2f) { Back = D - Heel; break; }
        for (float D = .4f; D < Pad; D += .4f) if (Bump(P + FVector2D(Forward) * D, Around) - (Grade | FVector2D(Forward)) * D > Flat + 1.2f) { Back = Pad - D; break; }
        if (!Hold.bKnown) { Hold.Rise = Goal; Hold.Normal = N; Hold.Back = Back; Hold.bKnown = true; }
        else
        {
            const float Part = Toward(PawInterpSpeed);
            Hold.Rise += Grade | Moved.GetClampedToMaxSize(6);
            Hold.Rise += (Goal - Hold.Rise) * Part; Hold.Back += (Back - Hold.Back) * Part;
            Hold.Normal = FMath::Lerp(Hold.Normal, N, Part).GetSafeNormal();
        }
        Hold.Was = P; Hold.Flat = Flat; Hold.Settled_ = bHeld ? Hold.Settled_ + Seconds : 0;
        Point[p] = L.Sole; Under_[p] = Goal;
        if (bLow)       // Sitting or lying, what counts is the ground under him, wherever his paws are.
        {
            Point[p] = FVector(p % 2 ? -5 : 5, p < 2 ? 15 : -11, 0);
            Under_[p] = Bump(FVector2D(Here.TransformPosition(Point[p])), Lean.Z);
        }
    }
    // The slope that best fits all four, less willing to roll than to pitch: his legs are close together and give first.
    FVector Mean = FVector::ZeroVector; for (int32 p = 0; p < Paws; ++p) Mean += FVector(Point[p].X, Point[p].Y, Under_[p]) / double(Paws);
    double Xx = bLow ? 1 : 45, Yy = 60, Xy = 0, Xz = 0, Yz = 0; if (bLow) Yy = 1;
    for (int32 p = 0; p < Paws; ++p) { const FVector D = FVector(Point[p].X, Point[p].Y, Under_[p]) - Mean; Xx += D.X * D.X; Yy += D.Y * D.Y; Xy += D.X * D.Y; Xz += D.X * D.Z; Yz += D.Y * D.Z; }
    const double Det = FMath::Max(Xx * Yy - Xy * Xy, 1.), Most = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(MaxBodyTilt, 0.f, 45.f)));
    const float Leans = Amount * (bAir ? 0.f : 1.f);
    FVector Aim(FMath::Clamp((Xz * Yy - Yz * Xy) / Det, -Most, Most), FMath::Clamp((Yz * Xx - Xz * Xy) / Det, -Most, Most), 0);
    Aim.Z = Mean.Z - Aim.X * Mean.X + Aim.Y * (Middle - Mean.Y); Aim.X *= Leans; Aim.Y *= Leans;
    const FVector2D Place(Here.GetLocation());
    if (!bLeaning) { Lean = Aim; LeanRate = FVector::ZeroVector; bLeaning = true; }
    else
    {
        const FVector Gone = Here.InverseTransformVectorNoScale(FVector((Place - StoodAt).GetClampedToMaxSize(12), 0));
        Lean.Z += Lean.X * Gone.X + Lean.Y * Gone.Y;
        // A spring that never overshoots, so that he starts to rise as gently as he stops.
        const double Pull = 2 * FMath::Max(BodyInterpSpeed + .06f * Speed, 0.f), Left = FMath::Exp(-Pull * Seconds);
        const FVector Off = Lean - Aim, Step = (LeanRate + Off * Pull) * Seconds;
        LeanRate = (LeanRate - Step * Pull) * Left; Lean = Aim + (Off + Step) * Left;
    }
    StoodAt = Place;
    FTransform Up = Here; Up.AddToTranslation(FVector(0, 0, Lean.Z));
    Body->SetRelativeLocation(FVector(0, 0, Lean.Z));

    // Standing, his trunk tips about its own middle and his legs stay upright under it. Lying, all of him tips with the ground.
    const FQuat Tip = FQuat::FindBetweenNormals(FVector::UpVector, FVector(-Lean.X, -Lean.Y, 1).GetSafeNormal());
    const FVector Hub(0, Middle, FMath::Lerp(16.f, 0.f, Ease(Lying)));
    for (FTransform& T : Bones) { T.SetLocation(Hub + Tip.RotateVector(T.GetLocation() - Hub)); T.SetRotation(Tip * T.GetRotation()); }

    // Where each paw goes, and how far he must sink for his legs to get there.
    FVector To[Paws]; FQuat Hand[Paws], Toe[Paws]; float Sink = 0;
    for (int32 p = 0; p < Paws; ++p)
    {
        const FLeg& L = Legs[p]; const FFoothold& Hold = Holds[p];
        const FVector Is = Bones[L.T].TransformPosition(L.Local);
        const float Plane = Lean.X * L.Sole.X + Lean.Y * (L.Sole.Y - Middle);
        const FVector Want_(L.Sole.X, L.Sole.Y - Hold.Back, L.Sole.Z + Plane + FMath::Clamp(Hold.Rise - Lean.Z - Plane, -MaxPawOffset, MaxPawOffset));
        // At a run he does not feel for the ground, but no paw goes through it either.
        const float Part = L.Weight * Amount * (Want_.Z > Is.Z && !bAir ? 1.f : Planting);
        FQuat Level = FQuat::FindBetweenNormals(FVector::UpVector, Here.InverseTransformVectorNoScale(Hold.Normal).GetSafeNormal());
        if (const float Angle = Level.GetAngle(); Angle > FMath::DegreesToRadians(MaxPawTilt)) Level = FQuat(Level.GetRotationAxis(), FMath::DegreesToRadians(MaxPawTilt));
        Toe[p] = FQuat::Slerp(Tip * L.Toe, Level * L.Toe, Part);
        Hand[p] = FQuat::Slerp(Tip * L.Hand, FQuat::Slerp(FQuat::Identity, Level, .5f) * L.Hand, Part);
        To[p] = FMath::Lerp(Is, Want_, Part) - Toe[p].RotateVector(L.Local * Bones[L.T].GetScale3D()) - Hand[p].RotateVector(L.Spoke);
        const FVector a = Bones[L.A].GetLocation(); const float Long = .985f * float(FVector::Dist(a, Bones[L.B].GetLocation()) + FVector::Dist(Bones[L.B].GetLocation(), Bones[L.C].GetLocation()));
        if (Part > .5f && !bAir) Sink = FMath::Max(Sink, float(a.Z - To[p].Z) - FMath::Sqrt(FMath::Max(0.f, Long * Long - float(FVector::DistSquared2D(a, To[p])))));
    }
    // A leg that is already straight in the clip itself asks for nothing.
    Drop = FMath::Lerp(Drop, Rises() ? FMath::Min(Sink, MaxPawOffset) : 0.f, Toward(BodyInterpSpeed * 1.5f));
    for (FTransform& T : Bones) T.AddToTranslation(FVector(0, 0, -Drop));
    for (int32 p = 0; p < Paws; ++p)
    {
        const FLeg& L = Legs[p];
        Reach(Bones, p, To[p] - Bones[L.C].GetLocation(), Hand[p]);
        Turn(Bones, L.T, Toe[p] * Bones[L.T].GetRotation().Inverse());
    }
    // On his feet he keeps his head nearer level than his back.
    if (const float Nod_ = -.5f * FMath::Atan(Lean.Y) * Steadied; FMath::Abs(Nod_) > 1e-4f)
        for (const TCHAR* Name : {TEXT("neck1"), TEXT("neck2")}) if (Bone(Name) >= 0) Turn(Bones, Bone(Name), FQuat(FVector::ForwardVector, Nod_ / 2));

    // What the tests read.
    if (Clock > .5f && !bAir)
    {
        auto Where = [&](const TCHAR* Name) { return FString::Printf(TEXT("%s in %s at %.0f,%.0f, %.2f s"), Name, *Now->Name.ToString(), Spot.X, Spot.Y, Clock); };
        for (int32 p = 0; p < Paws; ++p)
        {
            const FVector Is = Up.TransformPosition(Bones[Legs[p].T].TransformPosition(Legs[p].Local));
            const float Gap = Is.Z - Spot.Z - Bump(FVector2D(Is), Lean.Z) - Legs[p].High;
            if (Holds[p].Settled_ > .12f && Legs[p].Weight > .9f)
            {
                if (Gap > Floats) { Floats = Gap; FloatsAt = Where(Tip_[p]); }
                if (-Gap > Sinks) { Sinks = -Gap; SinksAt = Where(Tip_[p]); }
                GapSum += FMath::Abs(Gap); ++GapCount;
                if (Holds[p].Settled_ > .3f && Speed > 0 && Holds[p].Settled_ - Seconds > .3f) Shakes = FMath::Max(Shakes, float((Is - FVector(0, 0, Legs[p].High) - Holds[p].Prior).Size()));
            }
            Holds[p].Prior = Is - FVector(0, 0, Legs[p].High);
        }
        for (int32 i = 1; i < Bones.Num(); ++i) if (Parents[i] > 0)      // not the root, which is only a mark on the floor
        {
            const FVector P = Up.TransformPosition(Bones[i].GetLocation());
            const float Deep = Bump(FVector2D(P), Lean.Z) - float(P.Z - Spot.Z);
            if (Bump(FVector2D(P), Lean.Z) > .1f && Deep > Buried) { Buried = Deep; BuriedAt = Where(*Index.FindKey(i)->ToString()); }
        }
        const float Rides = Lean.Z - Drop; if (Clock > .7f) Bobs = FMath::Max(Bobs, FMath::Abs(Rides - Rode - RodeBy)); RodeBy = Rides - Rode; Rode = Rides;
        Pitched = FMath::Max(Pitched, FMath::RadiansToDegrees(FMath::Atan(float(FMath::Abs(Lean.Y))))); Rolled = FMath::Max(Rolled, FMath::RadiansToDegrees(FMath::Atan(float(FMath::Abs(Lean.X)))));
        Highest = FMath::Max(Highest, float(Lean.Z)); Dropped = FMath::Max(Dropped, Drop);
    }
    return Up;
}

/** Whether any of the ground under him is above the floor. */
bool AStripes::Rises() const
{
    for (const FFoothold& Hold : Holds) if (Hold.Rise > .01f) return true;
    return Lean.Z > .01f;
}

void AStripes::ReportPaws() const
{
    if (Highest > .1f) UE_LOG(LogTemp, Display, TEXT("STRIPES uneven ground: climbed %.1f cm, planted paws off it by %.2f cm on average, up to %.2f above (%s) and %.2f under (%s), planted paw moves up to %.2f cm a frame, body changes pace by up to %.2f cm a frame, pitched %.0f and rolled %.0f degrees and lowered %.1f cm, deepest joint %.1f cm under (%s)"),
        Highest, GapSum / FMath::Max(GapCount, 1), Floats, *FloatsAt, Sinks, *SinksAt, Shakes, Bobs, Pitched, Rolled, Dropped, Buried, *BuriedAt);
}
