#include "Motion.h"

#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

FRandomStream& Dice() { static FRandomStream Own; return Own; }

bool FStripesClip::Load(const FString& Folder, const FString& File)
{
    TArray<uint8> Data;
    if (!FFileHelper::LoadFileToArray(Data, *(Folder / File + TEXT(".bin")), FILEREAD_Silent) || Data.Num() < 16) return false;
    const uint8* At = Data.GetData();
    int32 Count;
    auto Take = [&At](void* To_, int32 Size) { FMemory::Memcpy(To_, At, Size); At += Size; };
    Take(&Count, 4); Take(&Frames, 4); Take(&Stride, 4); Take(&Seconds, 4);
    if (Count <= 0 || Frames <= 0 || Count > 512 || Frames > 20000 || int64(Data.Num()) != 16 + int64(Count) * 24 + int64(Count) * Frames * 48) return false;
    for (int32 i = 0; i < Count; ++i) { ANSICHAR Text[25] = {}; Take(Text, 24); Names.Add(FName(Text)); }
    Bones.SetNum(Count * Frames);
    for (FTransform& Bone : Bones)
    {
        float M[12]; Take(M, 48);
        Bone.SetFromMatrix(FMatrix(FPlane(M[0], M[4], M[8], 0), FPlane(M[1], M[5], M[9], 0), FPlane(M[2], M[6], M[10], 0), FPlane(M[3], M[7], M[11], 1)));
        if (Bone.ContainsNaN()) return false;
    }
    Name = FName(*File);
    return true;
}

static void Between(float At, int32 Frames, bool bLoop, int32& A, int32& B, float& T)
{
    const float X = bLoop ? FMath::Frac(At) * Frames : FMath::Clamp(At, 0.f, 1.f) * (Frames - 1);
    A = FMath::Clamp(int32(X), 0, Frames - 1);
    B = bLoop ? (A + 1) % Frames : FMath::Min(A + 1, Frames - 1);
    T = X - A;
}

float FStripesClip::Keys(float At, int32& A, int32& B) const
{
    float T; Between(At, Frames, bLoop, A, B, T);
    return T;
}

FTransform FStripesClip::Bone(float At, int32 Index) const
{
    int32 A, B; float T; Between(At, Frames, bLoop, A, B, T);
    FTransform Out;
    Out.Blend(Bones[A * Names.Num() + Index], Bones[B * Names.Num() + Index], T);
    return Out;
}

FVector4f FStripesClip::RootAt(float At) const
{
    if (Root.Num() < 2) return FVector4f(0, 0, 0, 0);
    int32 A, B; float T; Between(At, Root.Num(), false, A, B, T);
    return Root[A] + (Root[B] - Root[A]) * T;
}

FToyPose FStripesClip::ToyAt(float At) const
{
    if (Toy.IsEmpty()) return FToyPose();
    int32 A, B; float T; Between(At, Toy.Num(), bLoop, A, B, T);
    return FToyPose::Mix(Toy[A], Toy[B], T);
}

bool FStripesClip::Holds(int32 Paw, float At) const
{
    At = bLoop ? FMath::Frac(At) : FMath::Clamp(At, 0.f, 1.f);
    for (const FVector2f& Span : Planted[Paw])
        if ((At >= Span.X && At <= Span.Y) || (bLoop && At + 1 <= Span.Y) || (Span.Y < Span.X && (At >= Span.X || At <= Span.Y))) return true;
    return false;
}

FVector FStripesClip::Paw(int32 Paw, float At) const
{
    static const FName Tips[Paws] = {TEXT("fingers_l"), TEXT("fingers_r"), TEXT("toes_l"), TEXT("toes_r")};
    static const FVector Points[Paws] = {{3.1, 14.6, .5}, {-3.1, 14.6, .5}, {3.5, -11.2, .5}, {-3.5, -11.2, .5}};
    const int32 Index = Names.Find(Tips[Paw]);
    if (Index == INDEX_NONE) return Points[Paw];
    const FVector4f R = RootAt(At);
    return FQuat(FVector::UpVector, FMath::DegreesToRadians(R.W)).RotateVector(Bone(At, Index).TransformPosition(Points[Paw])) + FVector(R.X, R.Y + Stride * At, R.Z);
}

/** Without a list of footfalls, a paw is down while it stays low and still. */
static void Guess(FStripesClip& Clip)
{
    const int32 N = FMath::Max(1, Clip.bLoop ? Clip.Frames : Clip.Frames - 1);
    for (int32 p = 0; p < Paws; ++p)
    {
        int32 Open = -1;
        for (int32 F = 0; F <= N; ++F)
        {
            const float A = float(F) / N, B = FMath::Min(1.f, float(F + 1) / N);
            const bool bDown = F < N && FVector::Dist2D(Clip.Paw(p, A), Clip.Paw(p, FMath::Min(B, .9999f))) * N / Clip.Seconds < 6;
            if (bDown && Open < 0) Open = F;
            if (!bDown && Open >= 0) { Clip.Planted[p].Add({float(Open) / N, F == N ? 1.f : A}); Open = -1; }
        }
    }
}

/** Where a ledge must be for his front paws to land on it, or clear it going down. */
static float FindEdge(const FStripesClip& Clip)
{
    const float Rise = Clip.Rise();
    float Edge = 1e3f;
    for (int32 p = 0; p < 2; ++p)
        for (int32 F = 0; F < Clip.Frames; ++F)
        {
            const FVector P = Clip.Paw(p, float(F) / FMath::Max(1, Clip.Frames - 1));
            if (Rise > 0 ? P.Z > Rise - 2 && Clip.Holds(p, float(F) / FMath::Max(1, Clip.Frames - 1)) : P.Z < Rise + 4) { Edge = FMath::Min(Edge, float(P.Y) - 5); break; }
        }
    return Edge < 1e3f ? Edge : 30;
}

void FStripesLibrary::Load(const TArray<FName>& Skeleton)
{
    // -Motion=/some/folder tries other movements without touching the game's own.
    const FString Home = FPaths::ProjectContentDir() / TEXT("Motion");
    FString Folder = Home;
    FParse::Value(FCommandLine::Get(), TEXT("-Motion="), Folder);
    FString Text;
    TArray<TSharedPtr<FJsonValue>> List;
    if (FFileHelper::LoadFileToString(Text, *(Folder / TEXT("clips.json")), FFileHelper::EHashOptions::None, FILEREAD_Silent))
        if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), List)) UE_LOG(LogTemp, Warning, TEXT("STRIPES clips.json cannot be read"));
    for (const TSharedPtr<FJsonValue>& Value : List)
    {
        const TSharedPtr<FJsonObject>* Entry;
        if (!Value.IsValid() || !Value->TryGetObject(Entry)) continue;
        const FJsonObject& O = **Entry;
        FString Name, Word; double Number;
        if (!O.TryGetStringField(TEXT("name"), Name)) continue;
        TSharedPtr<FStripesClip> Clip = MakeShared<FStripesClip>();
        if (!Clip->Load(Folder, Name)) { UE_LOG(LogTemp, Warning, TEXT("STRIPES missing clip %s"), *Name); continue; }
        Clip->bLoop = O.TryGetStringField(TEXT("kind"), Word) && Word == TEXT("loop");
        if (O.TryGetStringField(TEXT("from"), Word)) Clip->From = FName(*Word);
        Clip->To = Clip->From;
        if (O.TryGetStringField(TEXT("to"), Word)) Clip->To = FName(*Word);
        if (O.TryGetNumberField(TEXT("seconds"), Number)) Clip->Seconds = Number;
        if (O.TryGetNumberField(TEXT("stride"), Number)) Clip->Stride = Number;
        const TArray<TSharedPtr<FJsonValue>>* Rows;
        if (O.TryGetArrayField(TEXT("root"), Rows)) for (const auto& Row : *Rows)
        {
            const TArray<TSharedPtr<FJsonValue>>* R;
            if (Row->TryGetArray(R) && R->Num() == 4) Clip->Root.Add(FVector4f((*R)[0]->AsNumber(), (*R)[1]->AsNumber(), (*R)[2]->AsNumber(), (*R)[3]->AsNumber()));
        }
        const TSharedPtr<FJsonObject>* Down;
        if (O.TryGetObjectField(TEXT("planted"), Down))
        {
            const TCHAR* Keys[Paws] = {TEXT("fl"), TEXT("fr"), TEXT("hl"), TEXT("hr")};
            for (int32 p = 0; p < Paws; ++p) if ((*Down)->TryGetArrayField(Keys[p], Rows)) for (const auto& Row : *Rows)
            {
                const TArray<TSharedPtr<FJsonValue>>* R;
                if (Row->TryGetArray(R) && R->Num() == 2) Clip->Planted[p].Add(FVector2f((*R)[0]->AsNumber(), (*R)[1]->AsNumber()));
            }
        }
        else Guess(*Clip);
        if (O.TryGetNumberField(TEXT("from_phase"), Number)) Clip->FromPhase = Number;
        if (O.TryGetNumberField(TEXT("to_phase"), Number)) Clip->ToPhase = Number;
        if (FMath::Abs(Clip->Rise()) > 5) Clip->Edge = O.TryGetNumberField(TEXT("edge"), Number) ? Number : FindEdge(*Clip);
        if (TArray<uint8> Track; O.TryGetStringField(TEXT("toy"), Word))
        {
            if (FFileHelper::LoadFileToArray(Track, *(Folder / Word), FILEREAD_Silent) && Track.Num() == Clip->Frames * 36)
                for (int32 F = 0; F < Clip->Frames; ++F)
                {
                    float V[9]; FMemory::Memcpy(V, Track.GetData() + F * 36, 36);
                    Clip->Toy.Add({FVector(V[0], V[1], V[2]), FQuat(V[3], V[4], V[5], V[6]).GetNormalized(), V[7], V[8]});
                }
            else UE_LOG(LogTemp, Warning, TEXT("STRIPES the toy of %s is missing or not %d rows long"), *Name, Clip->Frames);
        }
        if (O.TryGetArrayField(TEXT("exits"), Rows)) for (const auto& Row : *Rows) Clip->Exits.Add(Row->AsNumber());
        if (O.TryGetArrayField(TEXT("tags"), Rows)) for (const auto& Row : *Rows) Clip->Tags.Add(FName(*Row->AsString()));
        if (O.TryGetArrayField(TEXT("events"), Rows)) for (const auto& Row : *Rows)
        {
            const TArray<TSharedPtr<FJsonValue>>* R;
            if (Row->TryGetArray(R) && R->Num() == 2) Clip->Events.Add({float((*R)[0]->AsNumber()), FName(*(*R)[1]->AsString())});
        }
        Clips.Add(Clip);
    }
    if (!Find(TEXT("walk")))
    {
        TSharedPtr<FStripesClip> Clip = MakeShared<FStripesClip>();
        if (Clip->Load(Folder, TEXT("walk")) || Clip->Load(Home, TEXT("walk"))) { Clip->bLoop = true; Guess(*Clip); Clips.Add(Clip); }
    }
    for (const TSharedPtr<FStripesClip>& Clip : Clips)
    {
        for (const FName Bone : Skeleton) Clip->Map.Add(Clip->Names.Find(Bone));
        if (Clip->Name == TEXT("walk") && !Clip->Exits.Num()) Clip->Exits = {.262f, .762f};
        Clip->Exits.Sort();
        const int32 Head = Clip->Names.Find(TEXT("head"));
        for (int32 Lid = 0; Lid < Clip->Names.Num() && Head >= 0; ++Lid)
            for (int32 F = 0; Clip->Names[Lid].ToString().StartsWith(TEXT("lid")) && F < Clip->Frames && !Clip->bLids; F += 2)
                Clip->bLids = !Clip->Bones[F * Clip->Names.Num() + Lid].Equals(Clip->Bones[F * Clip->Names.Num() + Head], .02f);
        for (const TCHAR* Side : {TEXT("ear_l"), TEXT("ear_r")})
        {
            const int32 Ear = Clip->Names.Find(Side);
            for (int32 F = 0; Ear >= 0 && Head >= 0 && F < Clip->Frames && !Clip->bEars; F += 4)
                Clip->bEars = Clip->Bones[F * Clip->Names.Num() + Ear].GetRotation().AngularDistance(Clip->Bones[F * Clip->Names.Num() + Head].GetRotation()) > .02f;
        }
    }
    FString Said;
    for (const TSharedPtr<FStripesClip>& Clip : Clips) Said += FString::Printf(TEXT(" %s(%s>%s)"), *Clip->Name.ToString(), *Clip->From.ToString(), *Clip->To.ToString());
    UE_LOG(LogTemp, Display, TEXT("STRIPES knows %d movements:%s"), Clips.Num(), *Said);
}

const FStripesClip* FStripesLibrary::Find(FName Name) const
{
    for (const TSharedPtr<FStripesClip>& Clip : Clips) if (Clip->Name == Name) return Clip.Get();
    return nullptr;
}

TArray<const FStripesClip*> FStripesLibrary::All(const TCHAR* Word) const
{
    TArray<const FStripesClip*> Out;
    for (const TSharedPtr<FStripesClip>& Clip : Clips) if (Clip->Has(Word) || Clip->Name.ToString().StartsWith(Word)) Out.Add(Clip.Get());
    return Out;
}

bool FStripesLibrary::Route(FName From, FName To, TArray<const FStripesClip*>& Out) const
{
    Out.Reset();
    if (From == To) return true;
    TArray<FName> Line = {From};
    TMap<FName, const FStripesClip*> Came;
    for (int32 i = 0; i < Line.Num(); ++i)
    {
        TArray<const FStripesClip*> Next;
        for (const TSharedPtr<FStripesClip>& Clip : Clips)
            if (!Clip->bLoop && !Clip->Steps() && Clip->From == Line[i] && Clip->To != Clip->From && !Clip->Has(TEXT("jump")) && !Clip->Has(TEXT("climb"))) Next.Add(Clip.Get());
        // Playing with his toy is no way to lie down or get up, unless there is no other.
        if (Next.ContainsByPredicate([](const FStripesClip* Clip) { return Clip->Toy.IsEmpty(); })) Next.RemoveAll([](const FStripesClip* Clip) { return Clip->Toy.Num() > 0; });
        for (int32 k = Next.Num() - 1; k > 0; --k) Next.Swap(k, Dice().RandRange(0, k));     // Left one time, right the next.
        for (const FStripesClip* Clip : Next) if (Clip->To != From && !Came.Contains(Clip->To)) { Came.Add(Clip->To, Clip); Line.Add(Clip->To); }
        if (Came.Contains(To)) break;
    }
    if (!Came.Contains(To)) return false;
    for (FName At = To; At != From; At = Came[At]->From) Out.Insert(Came[At], 0);
    return true;
}

int32 FStripesLibrary::Hops(FName From, FName To) const
{
    TArray<const FStripesClip*> Way;
    return Route(From, To, Way) ? Way.Num() : -1;
}

const FStripesClip* FStripesLibrary::Hold(FName Posture, const FStripesClip* Last) const
{
    TArray<const FStripesClip*> Can;
    for (const TSharedPtr<FStripesClip>& Clip : Clips)
        if (Clip->IsHold() && Clip->From == Posture && (Clip->Has(TEXT("idle")) || Clip->Name.ToString().StartsWith(Posture.ToString()))) Can.Add(Clip.Get());
    if (Can.Num() > 1) Can.Remove(Last);
    return Can.Num() ? Can[Dice().RandRange(0, Can.Num() - 1)] : nullptr;
}
