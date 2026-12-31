#pragma once
// Weight on top of any movement: tail, belly, flesh, sinking, ears, breath, small noise, glances and seams.
// Units cm, seconds, radians unless a name says Degrees.
// Every rule is exact for its spring or runs at a fixed 240 Hz inside, so 20 to 120 frames a second look the same.
#include "CoreMinimal.h"

namespace Soft
{
constexpr float TwoPi = 6.28318531f;

/** One damped spring about zero, advanced exactly. X'' = -W^2 X - 2 Z W X'. Good for any step and any Z. */
template <class T> inline void Ring(T& X, T& V, float Hz, float Z, float Dt)
{
    const float W = TwoPi * Hz, D = Z * W, E = FMath::Exp(-D * Dt);
    float S, C;                                             // sin(wd t)/wd and cos(wd t), or their hyperbolic twins
    const float Q = W * W - D * D;
    if (Q > 1e-4f) { const float N = FMath::Sqrt(Q); S = FMath::Sin(N * Dt) / N; C = FMath::Cos(N * Dt); }
    else if (Q < -1e-4f) { const float N = FMath::Sqrt(-Q), P = FMath::Exp(N * Dt), M = 1 / P; S = (P - M) / (2 * N); C = (P + M) / 2; }
    else { S = Dt; C = 1; }
    const T X0 = X, V0 = V;
    X = (X0 * (C + D * S) + V0 * S) * E;
    V = (V0 * (C - D * S) - X0 * (W * W * S)) * E;
}
/** A spring that follows a target which moves in a straight line during the step. Lead 1 = no lag at steady speed. */
template <class T> struct TFollow
{
    T X{}, V{}, Last{}; bool bOn = false;
    T Step(const T& To, float Hz, float Z, float Dt, float Lead = 0)
    {
        if (!bOn || Dt <= 0) { if (!bOn) { X = Last = To; V = T{}; bOn = true; } return X; }
        const T U = (To - Last) / Dt; Last = To;
        const float W = TwoPi * Hz; const T Lag = U * (2 * Z * (1 - Lead) / W);   // where it trails when the target runs at U
        T R = X - (To - U * Dt) + Lag, S = V - U;
        Ring(R, S, Hz, Z, Dt); X = To + R - Lag; V = S + U; return X;
    }
};
inline float Hash(int32 I, int32 Seed) { uint32 H = uint32(I) * 374761393u + uint32(Seed) * 668265263u; H = (H ^ (H >> 13)) * 1274126177u; return float((H ^ (H >> 16)) & 0xffffff) / float(0xffffff) * 2 - 1; }
/** Smooth noise that never repeats, about -1 to 1, `Hz` bumps a second. */
inline float Noise(double Time, float Hz, int32 Seed)
{
    const double P = Time * Hz + Seed * 17.37; const int32 I = int32(FMath::FloorToDouble(P)); const float F = float(P - I), U = F * F * F * (10 - 15 * F + 6 * F * F);
    const float A = Hash(I, Seed) * F, B = Hash(I + 1, Seed) * (F - 1);
    return (A + (B - A) * U) * 2.2f;
}
/** Two octaves whose rates do not divide each other. */
inline float Drift(double Time, float Hz, int32 Seed) { return .72f * Noise(Time, Hz, Seed) + .28f * Noise(Time, Hz * 2.63f, Seed + 101); }

/** Flesh hung from a bone: it lags when its bone is jerked, in the bone's world motion. */
struct FFlesh
{
    FVector Off = FVector::ZeroVector, Rate = FVector::ZeroVector, Was = FVector::ZeroVector, Speed = FVector::ZeroVector, Low = FVector::ZeroVector; bool bOn = false;
    /** At: rest place of the flesh in the world now. Sag: where its weight settles from there in this pose; it swings to a new one. Returns how far it hangs, never past Most. */
    FVector Step(const FVector& At, const FVector& Sag, float Hz, float Z, float Gain, float Most, float Dt)
    {
        if (!bOn || Dt <= 0 || (At - Was).Size() > 60) { if (!bOn || Dt > 0) { Was = At; Low = Sag; Speed = Off = Rate = FVector::ZeroVector; bOn = true; } return Off + Low; }
        const FVector Now = (At - Was) / Dt; Rate -= (Now - Speed) * Gain; Was = At; Speed = Now; Off -= Sag - Low; Low = Sag;
        Ring(Off, Rate, Hz, Z, Dt);
        const FVector All = Off + Low; const float L = All.Size(); if (L < 1e-5f) return All;
        return All * (Most * FMath::Tanh(L / Most) / L);
    }
};

/** Something the tail must go round: a haunch, a shin, a foot. World, cm. */
struct FCapsule
{
    FVector A, B; float R = 0;
    FVector Near(const FVector& P) const { const FVector D = B - A; return A + D * FMath::Clamp(((P - A) | D) / FMath::Max(D | D, 1e-6), 0., 1.); }
};

/** The tail as nine links with weight. It aims at the clip's tail, each link softer than the one before. */
struct FTail
{
    static constexpr int32 N = 9;
    FVector P[N + 1], V[N + 1], Prev[N + 1]; bool bOn = false; double Owed = 0; FVector FromP0 = FVector::ZeroVector, RootV = FVector::ZeroVector; FVector FromDir[N];
    float HzRoot = 7.f, HzTip = 3.2f, ZRoot = .75f, ZTip = .68f, Limp = .10f, Carry = .85f, Brace = .75f, Held = 0;      // Held: 1 while he carries it out behind him at speed, near the line the clip draws. Brace: share of the rump's own speeding up that his tail muscles pass straight on, so a leap trails the tail and does not fold it
    /** Root and Dir[i]: where the clip puts the tail's root and each link's direction, world. Floor(x,y) = height. Radius per link. */
    template <class F> void Step(const FVector& Root, const FVector* Dir, const float* Len, const float* Radius, float Tone, F&& Floor, float Dt, const FCapsule* Around = nullptr, int32 Count = 0, const float* Room = nullptr)
    {
        auto Lay = [&]() { P[0] = Root; for (int32 i = 0; i < N; ++i) P[i + 1] = P[i] + Dir[i] * Len[i]; for (int32 i = 0; i <= N; ++i) { V[i] = FVector::ZeroVector; Prev[i] = P[i]; } FromP0 = Root; RootV = FVector::ZeroVector; for (int32 i = 0; i < N; ++i) FromDir[i] = Dir[i]; Owed = 0; bOn = true; };
        if (!bOn || (Root - FromP0).Size() > 60) { Lay(); return; }
        if (Dt <= 0) return;
        const FVector Pace = (Root - FromP0) / Dt; for (int32 i = 1; i <= N; ++i) V[i] += (Pace - RootV) * (Brace + (1 - Brace) * .9f * Held); RootV = Pace;
        const double H = 1. / 240; const double Start = Owed; Owed += Dt; const int32 Steps = FMath::Min(int32(Owed / H), 24); 
        for (int32 s = 1; s <= Steps; ++s)
        {
            const float A = FMath::Clamp(float((s * H - Start) / Dt), 0.f, 1.f);        // where in this frame the small step falls
            for (int32 i = 0; i <= N; ++i) Prev[i] = P[i];
            const FVector R = FromP0 + (Root - FromP0) * A, Vr = (Root - FromP0) / Dt; V[0] = Vr; P[0] = R;
            FQuat Bend = FQuat::Identity;
            for (int32 i = 0; i < N; ++i)
            {
                const FVector Want = (FromDir[i] + (Dir[i] - FromDir[i]) * A).GetSafeNormal(); const float U = float(i) / (N - 1);
                const float Hz = (HzRoot + (HzTip - HzRoot) * FMath::Sqrt(U)) * (.35f + .65f * Tone), Z = ZRoot + (ZTip - ZRoot) * U, W = TwoPi * Hz;
                const FVector Aim = P[i] + Bend.RotateVector(Want) * Len[i];
                const FVector Drag = V[i + 1] - V[i];                                  // damping against the link before, not against the air
                FVector Acc = (Aim - P[i + 1]) * (W * W) - Drag * (2 * Z * W) - (V[i + 1] - Vr) * .8f; // His muscles already carry the tail where the clip shows it, so weight only counts once it has left that line.
                const FVector Weight(0, 0, -981 * Limp * U); Acc += Weight - (Weight - Want * (Weight | Want)); Acc.Z -= 981 * (1 - Tone) * .6f * U;
                V[i + 1] += Acc * float(H); FVector Q = P[i + 1] + V[i + 1] * float(H);
                Q = P[i] + (Q - P[i]).GetSafeNormal() * Len[i];
                if (Held > .01f) Q = P[i] + ((Q - P[i]) / Len[i] + (Want - (Q - P[i]) / Len[i]) * (1 - FMath::Exp(-float(H) * Held * (110 - 75 * U)))).GetSafeNormal() * Len[i];      // drawn back towards the clip's line, the tip later than the root
                FVector Lift = FVector::ZeroVector;                                   // moved aside by a leg: a shift, not a kick
                for (int32 k = 0; k < Count; ++k)                                      // Room[i*Count+k]: how close the clip itself comes, never pushed past that
                {
                    const FVector N0 = Around[k].Near(Q), Out = Q - N0; const float Gap = float(Out.Size()), Min = Room[i * Count + k];
                    if (Gap < Min && Gap > 1e-3f) { const FVector Q1 = P[i] + (N0 + Out * (Min / Gap) - P[i]).GetSafeNormal() * Len[i], Q2 = P[i] + (Q + (Q1 - Q).GetClampedToMaxSize(.5) - P[i]).GetSafeNormal() * Len[i]; Lift += Q2 - Q; Q = Q2; }     // game: no faster than 120 cm/s, or a link in line with a leg is thrown across it
                }
                const float Low = Floor(Q.X, Q.Y) + Radius[i];
                if (Low - Q.Z > 4)                                                     // beside a ledge, not above it: a wall does not lift him, it stops the swing
                {
                    const FVector Back(Prev[i + 1].X - P[i].X, Prev[i + 1].Y - P[i].Y, Q.Z - P[i].Z); Q = P[i] + Back.GetSafeNormal() * Len[i];
                }
                else if (Q.Z < Low)
                {   // it lies down and rubs: keep the length by turning the link, not by stretching it
                    Q.Z = Low; FVector D = Q - P[i]; const float Rise = FMath::Clamp(float(D.Z), -Len[i] * .98f, Len[i] * .98f), Flat = FMath::Sqrt(Len[i] * Len[i] - Rise * Rise), Was = FMath::Max(float(D.Size2D()), 1e-3f);
                    Q = P[i] + FVector(D.X * Flat / Was, D.Y * Flat / Was, Rise);
                    const FVector Slip = (Q - Prev[i + 1]) / float(H); const float Hold = FMath::Exp(-float(H) * 5); const FVector Rub = Prev[i + 1] + FVector(Slip.X * Hold, Slip.Y * Hold, Slip.Z) * float(H); D = Rub - P[i];
                    const float Was2 = FMath::Max(float(D.Size2D()), 1e-3f); Q = P[i] + FVector(D.X * Flat / Was2, D.Y * Flat / Was2, Rise);
                }
                V[i + 1] = (Q - Lift - Prev[i + 1]) / float(H); P[i + 1] = Q;
                if (!Lift.IsZero()) { const FVector N0 = Lift.GetSafeNormal(); const float In = float((V[i + 1] - V[i]) | N0); if (In < 0) V[i + 1] -= N0 * In; }
                Bend = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenVectors(Want, (Q - P[i]).GetSafeNormal()), Carry);
            }
        }
        Owed = FMath::Max(Owed - Steps * H, 0.); if (Owed > H) Owed = 0; FromP0 = Root; for (int32 i = 0; i < N; ++i) FromDir[i] = Dir[i];
    }
    /** The place of joint i for drawing, carried from the last small step to this frame. */
    FVector Joint(int32 i, const FVector& Root) const { return i == 0 ? Root : P[i] + (Root - P[0]) + (V[i] - V[0]) * float(Owed); }
};

/** Shoulders and hips give when a paw takes weight. X[0] front, X[1] hind, cm, downward negative. */
struct FSink
{
    float X[2] = {0, 0}, V[2] = {0, 0}; bool Was[4] = {true, true, true, true};
    /** bDown per paw (fl fr hl hr); Fall: how fast the body end over it comes down, cm/s, >= 0; Pace: cm/s forward. */
    void Step(const bool* bDown, const float* Fall, float Pace, float Dt)
    {
        for (int32 p = 0; p < 4; ++p) { if (bDown[p] && !Was[p]) V[p / 2] -= FMath::Min(5.f + .06f * Pace + .28f * Fall[p / 2], 34.f); Was[p] = bDown[p]; }
        Ring(X[0], V[0], 2.9f, .42f, Dt); Ring(X[1], V[1], 2.5f, .45f, Dt);
    }
};

/** Effort fills slowly and empties more slowly; breath follows it. */
struct FBreath
{
    float Effort = 0; double Phase = 0;
    /** Work 0 resting, .15 walking, .5 trotting, 1 running or jumping. Returns 0..1 filled chest; Deep = how much to scale. */
    float Step(float Work, bool bAsleep, float Dt, float& Deep)
    {
        Effort += (Work - Effort) * (1 - FMath::Exp(-Dt / (Work > Effort ? 7.f : 22.f)));
        const float Hz = bAsleep ? .30f : .42f + 1.5f * Effort; Phase += Dt * Hz * (1 + .12f * Noise(Phase, .23f, 5)); Phase -= FMath::FloorToDouble(Phase);
        Deep = (bAsleep ? 1.35f : 1.f) + .5f * Effort;
        const float In = .42f, F = float(Phase); const float U = F < In ? F / In : 1 - (F - In) / (1 - In); return U * U * (3 - 2 * U);     // in a little faster than out
    }
};

/** One ear: turns toward things by itself, lags the head, and twitches. Degrees; + is outward and back. */
struct FEar
{
    float X = 0, V = 0, To = 0, Next = .6f, Again = -1, Size = 0; 
    float Step(FRandomStream& Dice, float Calm, float HeadTurnKick, float Dt)
    {
        Next -= Dt; if (Again > 0 && (Again -= Dt) <= 0) V += Size * .8f * 26;
        if (Next < 0)
        {
            Next = Dice.FRandRange(.7f, 5.f);
            if (Dice.FRand() < .45f * Calm + .1f) { Size = Dice.FRandRange(12.f, 34.f); V += Size * 26; if (Dice.FRand() < .35f) Again = Dice.FRandRange(.13f, .22f); }
            else To = Dice.FRandRange(-9.f, 24.f) * Calm;
        }
        V -= HeadTurnKick * .05f; float R = X - To; Ring(R, V, 4.2f, .52f, Dt); X = R + To; return X;
    }
};

/** Eyes, then head, then neck. Degrees. */
struct FLook
{
    TFollow<float> Head, Neck, Low; float Eyes = 0;
    void Step(float To, float Eagerness, float Dt)
    {
        Head.Step(To * .45f, 1.7f * Eagerness, .72f, Dt, 0); Neck.Step(To * .33f, 1.25f * Eagerness, .70f, Dt, 0); Low.Step(To * .22f, .95f * Eagerness, .68f, Dt, 0);
        const float Left = To - Head.X - Neck.X - Low.X; Eyes += (FMath::Clamp(Left, -18.f, 18.f) - Eyes) * (1 - FMath::Exp(-Dt * 28));
    }
};

/** A seam between two movements: the old pose AND its speed die out over the new one. */
struct FSeam
{
    FVector Turn = FVector::ZeroVector, TurnRate = FVector::ZeroVector, Place = FVector::ZeroVector, PlaceRate = FVector::ZeroVector;
    static FVector Arc(FQuat Q) { Q.EnforceShortestArcWith(FQuat::Identity); return Q.ToRotationVector(); }
    /** Shown*: this joint in the last two drawn frames. New*: the new clip's joint now and Dt earlier. All relative to the parent. */
    void Begin(const FTransform& Shown, const FTransform& ShownBefore, const FTransform& New, const FTransform& NewBefore, float Dt)
    {
        Turn = Arc(Shown.GetRotation() * New.GetRotation().Inverse()); Place = Shown.GetLocation() - New.GetLocation();
        const FVector TurnBefore = Arc(ShownBefore.GetRotation() * NewBefore.GetRotation().Inverse()), PlaceBefore = ShownBefore.GetLocation() - NewBefore.GetLocation();
        TurnRate = Dt > 1e-4f ? ((Turn - TurnBefore) / Dt).GetClampedToMaxSize(12.f) : FVector::ZeroVector; PlaceRate = Dt > 1e-4f ? ((Place - PlaceBefore) / Dt).GetClampedToMaxSize(90.f) : FVector::ZeroVector;
    }
    void Step(float Hz, float Z, float Dt) { Ring(Turn, TurnRate, Hz, Z, Dt); Ring(Place, PlaceRate, Hz, Z, Dt); }
    FTransform Over(const FTransform& New) const { return FTransform(FQuat::MakeFromRotationVector(Turn) * New.GetRotation(), New.GetLocation() + Place, New.GetScale3D()); }
};

/** Which bones it works on: indices into the mesh's own order, -1 where the mesh has none. */
struct FMapping
{
    int32 Pelvis = -1, Withers = -1, Neck1 = -1, Neck2 = -1, Head = -1, Lumbar1 = -1, Lumbar2 = -1, Thorax1 = -1, Thorax2 = -1, Ear[2] = {-1, -1}, Tail[9] = {-1, -1, -1, -1, -1, -1, -1, -1, -1};
    struct FHung { int32 Bone; float Hz, Z, Gain, Most, Sag = 0; };
    struct FLeg { int32 Bone, End; float Radius; }; TArray<FLeg> Legs;     // what the tail must go round: thighs, shins, feet
    TArray<FHung> Hung;                         // flesh
    int32 Belly = -1, Chest = -1;
};
struct FState                                   // what the game knows this frame
{
    bool bDown[4] = {true, true, true, true}; float Pace = 0, Work = 0, Calm = 1, Tone = 1; bool bAsleep = false; float LookTo = 0;
    float Life = 1;                             // 0 switches chance off (ears, drift), for repeatable tests
};
/** How strongly each kind of flesh hangs: Hz, damping, share of the push it feels, most it moves (cm), how far it slumps when his trunk stands on end (cm). */
inline bool Hang(const FString& Name, FMapping::FHung& H)
{
    static const struct { const char* Word; float Hz, Z, Gain, Most, Sag; } Rows[] = {
        {"belly", 2.4f, .35f, .97f, 2.4f, 1.3f}, {"chest", 3.2f, .34f, .85f, 1.0f, .4f}, {"flank", 2.3f, .34f, 1.5f, 2.3f, 1.9f}, {"cheek", 5.5f, .32f, .6f, .35f}, {"scruff", 4.5f, .34f, .7f, .5f},
        {"quad", 6.5f, .30f, .5f, .35f}, {"ham", 6.0f, .28f, .6f, .4f}, {"calf", 8.f, .35f, .3f, .15f}, {"triceps", 6.5f, .30f, .5f, .3f}, {"bicep", 8.f, .35f, .3f, .15f}};
    for (auto& R : Rows) if (Name.StartsWith(ANSI_TO_TCHAR(R.Word))) { H.Hz = R.Hz; H.Z = R.Z; H.Gain = R.Gain; H.Most = R.Most; H.Sag = R.Sag; return true; }
    return false;
}

struct FLayer
{
    FMapping M; TArray<int32> Parents; TArray<FTransform> Rest; FRandomStream Dice; double Clock = 0;
    FSink Sink; FTail Tail; TArray<FFlesh> Flesh; FBreath Breath; FEar Ears[2]; FLook Look; float LenTail[9], RadTail[9]; FVector WasEnd[2]; bool bEnd = false; FQuat WasHead; float WasTurn = 0; float Deep = 1, Air = 0;

    void Turn(TArray<FTransform>& B, int32 At, const FQuat& By) const
    {
        const FVector J = B[At].GetLocation(); TArray<char> In; In.Init(0, B.Num());
        for (int32 i = At; i < B.Num(); ++i) { In[i] = i == At || (Parents[i] >= 0 && In[Parents[i]]); if (!In[i]) continue; B[i].SetLocation(J + By.RotateVector(B[i].GetLocation() - J)); B[i].SetRotation(By * B[i].GetRotation()); }
    }
    static FQuat Tilt(const FVector& Axis, float Degrees) { return FQuat(Axis, FMath::DegreesToRadians(Degrees)); }

    /** BEFORE the paws are placed: he gives at shoulders and hips, and never stands perfectly still. X left, Y forward, Z up. */
    void Under(TArray<FTransform>& B, const FTransform& Here, const FState& S, float Dt)
    {
        Clock += Dt;
        const FVector End[2] = {Here.TransformPosition(B[M.Withers].GetLocation()), Here.TransformPosition(B[M.Pelvis].GetLocation())}; float Fall[2] = {0, 0};
        if (bEnd && Dt > 0) for (int32 i = 0; i < 2; ++i) Fall[i] = FMath::Clamp(float((WasEnd[i].Z - End[i].Z) / Dt), 0.f, 120.f);
        WasEnd[0] = End[0]; WasEnd[1] = End[1]; bEnd = true;
        Sink.Step(S.bDown, Fall, S.Pace, Dt);
        const float A = S.Life * (.25f + .75f * S.Calm), Far = FMath::Max(8.f, float(B[M.Withers].GetLocation().Y - B[M.Pelvis].GetLocation().Y));
        const float Give[2] = {Sink.X[0] * S.Life, Sink.X[1] * S.Life};     // game: while a movement holds a toy his body may not shift about it
        const FVector Shift(.38f * A * Drift(Clock, .13f, 1), .22f * A * Drift(Clock, .11f, 2), Give[1] + .10f * A * Drift(Clock, .21f, 3));
        for (FTransform& T : B) T.AddToTranslation(Shift);
        Turn(B, M.Pelvis, Tilt(FVector::ForwardVector, FMath::RadiansToDegrees(FMath::Atan2(Give[0] - Give[1], Far))) * Tilt(FVector::RightVector, .8f * A * Drift(Clock, .12f, 4)));
        const int32 Back[4] = {M.Lumbar1, M.Lumbar2, M.Thorax1, M.Thorax2};
        for (int32 i = 0; i < 4; ++i) if (Back[i] >= 0) Turn(B, Back[i], Tilt(FVector::UpVector, .45f * A * Drift(Clock - .18 * i, .16f, 6)) * Tilt(FVector::ForwardVector, .30f * A * Drift(Clock - .18 * i, .19f, 7)));
    }

    /** AFTER the paws are placed: head, ears, tail, flesh and breath. Floor(x, y) is the height of the ground in the world. */
    template <class F> void Over(TArray<FTransform>& B, const FTransform& Here, const FState& S, F&& Floor, float Dt)
    {
        const float A = S.Life * (.35f + .65f * S.Calm);
        Look.Step(S.LookTo, 1, Dt);
        const FVector Up = FVector::UpVector, Side = FVector::ForwardVector, Fore = FVector::RightVector;
        const float Q = A * (1 - .5f * FMath::Clamp(FMath::Abs(S.Pace) / 15, 0.f, 1.f));     // game: half as much on the move
        if (M.Neck1 >= 0) Turn(B, M.Neck1, Tilt(Up, Look.Low.X + .5f * Q * Drift(Clock - .12, .31f, 10)) * Tilt(Side, .5f * Q * Drift(Clock - .12, .27f, 11)));
        if (M.Neck2 >= 0) Turn(B, M.Neck2, Tilt(Up, Look.Neck.X + .5f * Q * Drift(Clock - .06, .31f, 10)) * Tilt(Side, .4f * Q * Drift(Clock - .06, .27f, 11)));
        if (M.Head >= 0) Turn(B, M.Head, Tilt(Up, Look.Head.X + .8f * Q * Drift(Clock, .31f, 10)) * Tilt(Side, .7f * Q * Drift(Clock, .27f, 11)) * Tilt(Fore, .7f * Q * Drift(Clock, .22f, 12)));

        const FQuat HeadNow = Here.GetRotation() * B[M.Head].GetRotation(); float Kick = 0;
        if (bHead && Dt > 0) { const float Rate = FMath::RadiansToDegrees(float(FSeam::Arc(HeadNow * WasHead.Inverse()).Size())) / Dt; Kick = Rate - WasTurn; WasTurn = Rate; }
        WasHead = HeadNow; bHead = true;
        const FQuat HeadIs = B[M.Head].GetRotation() * Rest[M.Head].GetRotation().Inverse(); const FVector Above = HeadIs.RotateVector(FVector::UpVector);
        for (int32 i = 0; i < 2; ++i) { const float E = S.Life > 0 ? S.Life * (Ears[i].Step(Dice, S.bAsleep ? .3f : S.Calm, Kick, Dt) + 1.6f * Drift(Clock, .5f, 20 + i)) : 0; if (M.Ear[i] >= 0) Turn(B, M.Ear[i], Tilt(Above, E * (i ? 1 : -1))); }

        if (M.Tail[8] >= 0)
        {
            FVector Dir[9]; const FVector Root = Here.TransformPosition(B[M.Tail[0]].GetLocation());
            for (int32 i = 0; i < 9; ++i)
            {
                const FTransform& T = B[M.Tail[i]]; const FVector Next = i < 8 ? B[M.Tail[i + 1]].GetLocation() : T.TransformPosition(TailTip); Dir[i] = Here.TransformVector(Next - T.GetLocation()); LenTail[i] = float(Dir[i].Size()); Dir[i] = Dir[i].GetSafeNormal();
                const float U = float(i) / 8; if (S.Life > 0) Dir[i] = (Tilt(Up, (1.5f + 5.f * U) * A * Drift(Clock - .9 * U, .24f, 30)) * Tilt(Side, (1.f + 3.f * U) * A * Drift(Clock - .9 * U, .19f, 31))).RotateVector(Dir[i]);
            }
            float Clear[9]; FVector Own = Root;         // where the clip itself lays it lower than its radius, that is deep enough
            for (int32 i = 0; i < 9; ++i) { Own += Dir[i] * LenTail[i]; Clear[i] = FMath::Min(RadTail[i], FMath::Max(float(Own.Z) - Floor(Own.X, Own.Y), 0.f)); }
            TArray<FCapsule> Legs; TArray<float> Room; for (const FMapping::FLeg& G : M.Legs) { FCapsule C; C.A = Here.TransformPosition(B[G.Bone].GetLocation()); C.B = Here.TransformPosition(B[G.End].GetLocation()); C.R = G.Radius; Legs.Add(C); }
            Own = Root; for (int32 i = 0; i < 9; ++i) { Own += Dir[i] * LenTail[i]; for (const FCapsule& C : Legs) Room.Add(FMath::Min(C.R + RadTail[i] * .5f, float((Own - C.Near(Own)).Size()))); }
            Tail.Step(Root, Dir, LenTail, Clear, S.Tone, Floor, Dt, Legs.GetData(), Legs.Num(), Room.GetData());
            FVector At = Root;
            for (int32 i = 0; i < 9; ++i)
            {
                FTransform& T = B[M.Tail[i]]; const FVector Was = i < 8 ? FVector(B[M.Tail[i + 1]].GetLocation() - T.GetLocation()) : FVector(T.TransformPosition(TailTip) - T.GetLocation()), Dirn = (Tail.Joint(i + 1, Root) - Tail.Joint(i, Root)).GetSafeNormal();
                T.SetRotation(FQuat::FindBetweenVectors(Was, Here.InverseTransformVector(Dirn)) * T.GetRotation()); T.SetLocation(Here.InverseTransformPosition(At)); At += Dirn * LenTail[i];
            }
        }
        if (Flesh.Num() != M.Hung.Num()) Flesh.SetNum(M.Hung.Num());
        for (int32 k = 0; k < M.Hung.Num(); ++k)
        {
            const FMapping::FHung& H = M.Hung[k]; FTransform& T = B[H.Bone];
            const FVector Along = (T.GetRotation() * Rest[H.Bone].GetRotation().Inverse()).RotateVector(Fore); const float Rise = FMath::Max(0.f, float(Along.Z));      // sitting up, his weight slides to his haunches and spreads
            const FVector Sag = H.Sag <= 0 ? FVector::ZeroVector : (-Along + Side * (.7f * FMath::Clamp(float(Rest[H.Bone].GetLocation().X) / 4, -1.f, 1.f))) * (H.Sag * Rise);
            T.AddToTranslation(Here.InverseTransformVector(Flesh[k].Step(Here.TransformPosition(T.GetLocation()), Here.TransformVector(Sag), H.Hz, H.Z, H.Gain, H.Most, Dt)));
        }
        const float In = Breath.Step(S.Work, S.bAsleep, Dt, Deep); Air += (In - Air) * (1 - FMath::Exp(-Dt * 9));      // ribs a moment after the belly
        if (M.Belly >= 0) B[M.Belly].SetScale3D(B[M.Belly].GetScale3D() * (1 + .026f * Deep * In)); if (M.Chest >= 0) B[M.Chest].SetScale3D(B[M.Chest].GetScale3D() * (1 + .022f * Deep * Air));
    }
    bool bHead = false; FVector TailTip = FVector::ZeroVector;      // TailTip: end of the last link in its own bone's frame
};
}
