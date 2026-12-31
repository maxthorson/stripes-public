#pragma once
// The small things a cat does without meaning to, at uneven times: ears, glances, tail tip, skin, sighs, sleep.
// Sizes and times were read off filmed cats. Degrees and cm. Its own dice, so they never change what he decides to do.
#include "Softness.h"

struct FTwitches
{
    /** A value sent through a few moves in turn, each starting from wherever it is by then. */
    struct FMove { float To, Over, Hold; };
    struct FTrack
    {
        float X = 0, From = 0, T = 0; TArray<FMove> Line;
        void Play(std::initializer_list<FMove> Moves) { Line = TArray<FMove>(Moves); From = X; T = 0; }
        void Then(const FMove& Move) { if (Line.IsEmpty()) { From = X; T = 0; } Line.Add(Move); }
        void Step(float Dt)
        {
            T += Dt;
            while (Line.Num())
            {
                const FMove M = Line[0]; const float U = FMath::Clamp(T / FMath::Max(M.Over, .01f), 0.f, 1.f);
                X = From + (M.To - From) * U * U * (3 - 2 * U);
                if (T < M.Over + M.Hold) return;
                T -= M.Over + M.Hold; X = From = M.To; Line.RemoveAt(0);
            }
        }
    };
    /** A head turn as cats make them: most of it at once and a slow creep after, or a lazy swing. */
    struct FAim
    {
        float X = 0, From = 0, To = 0, T = 9, Over = .5f; bool bLazy = false;
        void Send(float Goal, float Time, bool bSlow, float Wait) { From = X; To = Goal; T = -Wait; Over = Time; bLazy = bSlow; }
        void Step(float Dt)
        {
            static const float Quick[11] = {0, .20f, .53f, .70f, .795f, .85f, .885f, .92f, .95f, .985f, 1}, Slow[11] = {0, .015f, .05f, .18f, .33f, .47f, .62f, .76f, .87f, .95f, 1};
            T += Dt; if (T <= 0) return;
            const float U = FMath::Clamp(T / Over, 0.f, 1.f) * 10; const int32 I = FMath::Min(int32(U), 9); const float* Row = bLazy ? Slow : Quick;
            X = From + (To - From) * FMath::Lerp(Row[I], Row[I + 1], U - I);
        }
    };

    FRandomStream Own;
    FTrack Ear[2], Tip, Lift, Sway, Fore, Lean, Paw[4]; FAim Yaw, Nod;    // Sway: hips to a side; Fore: chest to a side; Lean: along him, all cm.
    Soft::TFollow<float> Chest, Head, Up; float Lead[2] = {0, 0}, Eyes = 0, Clock = 0;
    FString Said;   // What he just did, for the log.
    float NextEar = 2, NextTip = 5, NextRipple = 60, NextSigh = 70, NextSway = 1, NextDream = 6, Alert = 0, Rippled = 9, Sigh = -1, Skin = 0; int32 Ripples = 0;

    float Uneven(float Median, float Spread) { const float A = FMath::Max(Own.FRand(), 1e-4f), B = Own.FRand(); return Median * FMath::Exp(Spread * FMath::Sqrt(-2 * FMath::Loge(A)) * FMath::Cos(2 * PI * B)); }
    float In(float A, float B) { return Own.FRandRange(A, B); }
    float Side() { return Own.FRand() < .5f ? -1.f : 1.f; }

    void Flick(int32 i, float Much) { const float Home = Ear[i].Line.Num() ? 0 : Ear[i].X; Ear[i].Play({{Home + Much, .13f, .02f}, {Home, In(.38f, .55f), 0}}); }
    void Ripple(int32 Times) { Ripples = Times; Rippled = 0; Said = TEXT("skin"); }

    /** Look somewhere: his eyes and ears go first, his head follows, then his chest. */
    void Look(float To, float High, bool bLazy)
    {
        // Something a little to the side he looks at mostly with his eyes.
        const float Share = FMath::GetMappedRangeValueClamped(FVector2f(6, 32), FVector2f(.35f, .76f), FMath::Abs(To)), Far = FMath::Abs(To * Share - Yaw.X) + FMath::Abs(High - Nod.X) * .6f;
        const float Time = bLazy ? In(.9f, 1.5f) : FMath::GetMappedRangeValueClamped(FVector2f(2, 40), FVector2f(.32f, .85f), Far), Wait = Far > 9 ? .24f : .06f;
        Said = FString::Printf(TEXT("look %.0f %.0f"), To, High);
        Yaw.Send(To * Share, Time, bLazy, Wait); Nod.Send(High, Time * 1.15f, bLazy, Wait * .8f);
    }

    /** On his feet he never rests on all four alike for long: his hips go over one leg, his chest follows, and back. */
    void Shift(bool bSits)
    {
        const float Way = (Sway.X > 0 ? -1 : 1) * (Own.FRand() < .2f ? -1.f : 1.f), Time = In(.8f, 1.4f), Much = Way * In(.65f, 1.15f) * (bSits ? .5f : 1);
        Sway.Play({{Much, Time, 0}}); Fore.Play({{Fore.X, In(.1f, .35f), 0}, {Much * In(.3f, 1.1f), Time * 1.1f, 0}}); Lean.Play({{In(-.5f, .5f) * (bSits ? .4f : 1), Time * 1.2f, 0}});
        NextSway = bSits ? In(5, 14) : Time + In(.1f, 1.f); Said = TEXT("weight");
    }
    /** bRest: nothing else has hold of him. bLow: he lies or loafs. */
    void Step(float Dt, bool bRest, bool bAsleep, bool bLow, bool bMoving, bool bSits)
    {
        Clock += Dt; Alert = FMath::Max(0.f, Alert - Dt);
        for (FTrack* Track : {&Ear[0], &Ear[1], &Tip, &Lift, &Sway, &Fore, &Lean, &Paw[0], &Paw[1], &Paw[2], &Paw[3]}) Track->Step(Dt);
        Yaw.Step(Dt); Nod.Step(Dt);
        if ((NextEar -= Dt) < 0 && !bAsleep)
        {
            NextEar = FMath::Clamp(Uneven(bLow ? 9.f : Alert > 0 ? 1.7f : 6.f, Alert > 0 ? .6f : 1.f), .5f, 40.f);
            Said = TEXT("ear");
            const float Kind = Own.FRand(); const int32 One = Own.FRand() < .5f; const bool bBoth = Own.FRand() < .15f;
            for (int32 i = 0; i < 2; ++i)
            {
                if (i != One && !bBoth) continue;
                if (Kind < .5f) { Flick(i, Own.FRand() < .3f ? In(18, 28) : In(8, 15)); if (Own.FRand() < .3f) { Ear[i].Then({In(9, 18), .14f, .02f}); Ear[i].Then({0, In(.35f, .5f), 0}); } }
                else if (Kind < .8f) Ear[i].Play({{In(30, 46), In(.3f, .38f), In(.3f, .87f)}, {0, In(.35f, .5f), 0}});
                else { const float Way = In(10, 18) * (Own.FRand() < .7f ? 1 : -1); Ear[i].Play({{Way * .6f, .42f, .5f}, {Way, .28f, .9f}, {0, .9f, 0}}); }
            }
        }
        if ((NextTip -= Dt) < 0)
        {
            // Two or three flicks of the outer half, then stillness.
            NextTip = FMath::Clamp(Uneven(13, .7f), 4.5f, 60.f) * (bAsleep ? 2 : 1);
            if (bRest && !bMoving)
            {
                Said = TEXT("tail tip");
                const int32 Times = 1 + int32(Own.FRand() * 2.99f); float Way = Side(); FTrack& Which = bLow ? Lift : Tip; Which.Play({});
                for (int32 i = 0; i < Times; ++i, Way = -Way)
                {
                    const float Much = In(16, bLow ? 34 : 46) * (bAsleep ? .5f : 1);
                    Which.Then({bLow ? Much : Much * Way, In(.25f, .45f), In(.06f, .2f)});
                    if (bLow || i == Times - 1) Which.Then({0, bLow ? In(.26f, .4f) : In(.4f, .7f), In(.1f, .8f)});
                }
            }
        }
        if ((NextSway -= Dt) < 0) { if (bRest && !bMoving && !bLow) Shift(bSits); else NextSway = .3f; }
        if ((NextRipple -= Dt) < 0) { NextRipple = FMath::Clamp(Uneven(150, .6f), 40.f, 500.f); if (bRest) Ripple(1 + (Own.FRand() < .4f)); }
        Rippled += Dt; if (Ripples > 1 && Rippled > .62f) { --Ripples; Rippled = 0; }
        if (Sigh >= 0 && (Sigh += Dt) > 3.5f) Sigh = -1;
        if (bAsleep && (NextDream -= Dt) < 0)
        {
            Said = TEXT("dream");
            // Dreaming: a cluster of small jerks in one paw or an ear.
            NextDream = In(10, 40); const int32 Which = int32(Own.FRand() * 5.99f), Times = 3 + int32(Own.FRand() * 7.99f); FTrack& T = Which < 4 ? Paw[Which] : Ear[Which - 4]; T.Play({});
            for (int32 i = 0; i < Times; ++i) { T.Then({In(4, 9), In(.1f, .15f), 0}); T.Then({0, In(.14f, .22f), Own.FRand() < .3f ? In(.2f, .7f) : In(.02f, .1f)}); }
        }
    }
    /** How far the skin over a place this far behind his shoulders is shaken now, cm. */
    float Shaken(float Behind) const
    {
        const float T = Rippled - Behind / 100;
        return Ripples < 1 || T < 0 || T > .5f ? 0 : .32f * (T < .15f ? FMath::Sin(T / .15f * PI / 2) : .5f + .5f * FMath::Cos((T - .15f) / .35f * PI));
    }
};

/** His lids. A clip or a blink turns lid_l and lid_r by one degree for a shut eye; the skin hangs on shut1..3 and under,
 *  which slide over the ball in thirds. The travels are those of art/motion/face.py. When he rests they sink by themselves. */
struct FLids
{
    float Droop = 0, Seen[2] = {0, 0}, Clock = 0;
    /** Rest: 1 lying content, 0 up and about. Pleased: 0 to 1, being stroked. Alarm: something has his attention. Calm: 1 awake with nothing to hunt. */
    template <typename TBone> void Step(TArray<FTransform>& Bones, const TArray<FTransform>& Rest, TBone Bone, float Rested, float Pleased, float Alarm, float Calm, float Dt)
    {
        const int32 Head = Bone(TEXT("head")); if (Head < 0) return;
        Clock += Dt;
        // Sleepy and trusting: he sinks to about half, slower than he opens again, and never holds one width for long.
        const float Drift = .5f + .5f * Soft::Drift(Clock, .07f, 51), Goal = FMath::Clamp(FMath::Max3(Calm * FMath::Lerp(.02f, .13f, Drift), Rested > 1 ? FMath::Lerp(.56f, .92f, Drift) : Rested * FMath::Lerp(.22f, .45f, Drift), Pleased * .62f) * (1 - Alarm), 0.f, .92f);      // loafing they hang half to all the way shut, as in his photos; awake he looks the way his calm photos show: the lid's own rest already covers the top of the iris, and a band of iris shows under the pupil
        Droop = Clock <= Dt ? Goal : FMath::FInterpTo(Droop, Goal, Dt, Goal > Droop ? .7f : Alarm > .5f ? 11.f : 5.f);
        const FQuat Is = Bones[Head].GetRotation() * Rest[Head].GetRotation().Inverse();
        for (int32 i = 0; i < 2; ++i)
        {
            const TCHAR* Side = i ? TEXT("r") : TEXT("l"); const int32 Lid = Bone(*FString::Printf(TEXT("lid_%s"), Side)); if (Lid < 0) continue;
            const FQuat By = Is.Inverse() * Bones[Lid].GetRotation() * Rest[Lid].GetRotation().Inverse();
            const float Asked = FMath::Clamp(FMath::RadiansToDegrees(2 * FMath::Asin(FMath::Min(1., FVector(By.X, By.Y, By.Z).Size()))), 0., 1.);
            const float Shut = Seen[i] = Asked + (1 - Asked) * Droop;
            auto Set = [&](const TCHAR* Name, float Degrees, const FVector& Slide, const FQuat& Lean = FQuat::Identity)
            {
                const int32 Joint = Bone(*FString::Printf(TEXT("%s_%s"), Name, Side)); if (Joint < 0) return;
                FTransform At = Rest[Joint].GetRelativeTransform(Rest[Head]) * Bones[Head];
                At.SetRotation(Is * Lean * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Degrees)) * Rest[Joint].GetRotation()); At.AddToTranslation(Is.RotateVector(Lean.RotateVector(Slide))); Bones[Joint] = At;
            };
            const FVector Lift = FVector(i ? -.09f : .09f, .075f, 0) * Shut;
            // His eye rises toward its outer corner, and the lid comes down along that slant: half shut it runs straight down to his nose, unimpressed, as in his photos 38, 54 and 60. Halfway it leans in a little more than the corners do. FROWN in face.py.
            const float Tilt = 0, Roll = -7 * FMath::Sin(PI * Shut);
            const FQuat Whole(FVector::RightVector, FMath::DegreesToRadians(i ? -Tilt : Tilt)), Lean(FVector::RightVector, FMath::DegreesToRadians(i ? -Roll : Roll));
            Set(TEXT("shut1"), -56 * Shut / 3, Lift, Lean); Set(TEXT("shut2"), -56 * Shut * 2 / 3, Lift, Lean); Set(TEXT("shut3"), -56 * Shut, Lift, Lean); Set(TEXT("under"), 13 * FMath::Pow(Shut, .6f), FVector::ZeroVector, Whole); Set(TEXT("lid"), 0, FVector::ZeroVector, Whole);
            // Real cats draw the ball back a little as they shut it.
            const int32 Ball = Bone(i ? TEXT("eye_r") : TEXT("eye_l")); if (Ball >= 0) Bones[Ball].AddToTranslation(Is.RotateVector(FVector(0, -.05f * Shut, 0)));
        }
        // His tongue: a clip slides and tips it in the jaw. On its way out it rises over his lower lip, and its tip bends down past it.
        const int32 Jaw = Bone(TEXT("jaw")), Tongue = Bone(TEXT("tongue")), Tip = Bone(TEXT("lick")); if (Jaw < 0 || Tongue < 0 || Tip < 0) return;
        const FQuat Turned = Is.Inverse() * Bones[Jaw].GetRotation() * Rest[Jaw].GetRotation().Inverse();
        auto About = [](const FQuat& Q) { return float(FMath::RadiansToDegrees(-2 * FMath::Atan2(Q.X, Q.W))); };
        auto Down = [](float Degrees, const FVector& At) { return FTransform(-At) * FTransform(FQuat(FVector::ForwardVector, FMath::DegreesToRadians(-Degrees))) * FTransform(At); };
        const FTransform In = Rest[Tongue].Inverse() * Bones[Tongue] * (Rest[Jaw].Inverse() * Bones[Jaw]).Inverse();
        // Past 22 degrees his jaw opens less and less: his chin comes to rest on his throat, not in it.
        const float Gape = FMath::UnwindDegrees(About(Turned)); if (Gape > 22) Bones[Jaw] = Rest[Jaw] * Down(22 + 16 * (1 - FMath::Exp((22 - Gape) / 16)), Rest[Jaw].GetLocation()) * Rest[Head].Inverse() * Bones[Head];
        const FTransform Open = Rest[Jaw].Inverse() * Bones[Jaw];
        const FVector Root = Rest[Tongue].GetLocation(); const float Wide = FMath::Max(FMath::UnwindDegrees(About(Turned)), 0.f), Pitch = FMath::UnwindDegrees(About(In.GetRotation())), Slide = FMath::Clamp(float((In.TransformPosition(Root) - Root).Y), 0.f, Wide * .13f);
        const float U = FMath::Clamp(Slide / .7f, 0.f, 1.f), Far = U * U * (3 - 2 * U);
        const FTransform Whole = Down(.25f * Pitch, Root) * FTransform(FVector(0, Slide, .64f * Far)) * Open;
        Bones[Tongue] = Rest[Tongue] * Whole; Bones[Tip] = Rest[Tip] * Down(1.1f * Pitch + 24 * Far, Rest[Tip].GetLocation()) * Whole;
    }
};
