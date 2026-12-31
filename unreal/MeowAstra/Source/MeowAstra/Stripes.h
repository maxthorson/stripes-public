#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Motion.h"
#include "Softness.h"
#include "Terrain.h"
#include "Twitches.h"
#include "Stripes.generated.h"

class AStripesToy;
class UCameraComponent;
class UGroomAsset;
class UGroomComponent;
class UMaterialInterface;
class USkeletalMeshComponent;

/** Hands the pawn's finished pose to the mesh. */
UCLASS(Transient)
class UStripesAnim : public UAnimInstance
{
    GENERATED_BODY()

public:
    TArray<FTransform> Pose;    // Component space, one per reference bone.

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

/**
 * Stripes. Walking, his nose draws a path and the rest of him follows along it,
 * so he turns head first, his back bends and his planted paws stay put. For
 * everything else he first settles square, then plays one whole movement at a
 * time from one posture to the next. Mind.cpp decides which.
 */
UCLASS(config = Game)
class AStripes : public APawn
{
    GENERATED_BODY()

public:
    AStripes();
    virtual void BeginPlay() override;
    virtual void Tick(float Seconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

    float Leapable = 0;      // 1 there is something to jump up on from here, -1 to jump down from.
    bool bHelp = false, bFilming = false, bScripted = false;
    float Clock = 0;

    // His paws on uneven ground, Paws.cpp. Set in Config/DefaultGame.ini, on him in the editor, or while playing with the console: set Stripes PawAlpha 0.5
    /** How much his paws and body fit themselves to the ground. 0 leaves the pose as animated, only lifted to the ground's height. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK", meta = (ClampMin = 0, ClampMax = 1)) float PawAlpha = 1;
    /** What is left of it at a run. It fades in between 60 and 130 cm/s, and is 0 in a jump. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK", meta = (ClampMin = 0, ClampMax = 1)) float RunAlpha = .3f;
    /** How far above and below a paw he looks for ground, cm. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float TraceLength = 30;
    /** How quickly a paw goes to the ground it finds. Higher is quicker, lower is softer. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float PawInterpSpeed = 18;
    /** How quickly his body follows. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float BodyInterpSpeed = 7;
    /** The farthest a paw may go up or down from where his tilted body would have it, cm. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float MaxPawOffset = 8;
    /** Degrees. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float MaxPawTilt = 30;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float MaxBodyTilt = 22;
    /** The highest step he walks over, cm. He goes round anything steeper. Read once, when the game starts. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category = "Paw IK") float StepUp = 7;

private:
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
    UPROPERTY() TObjectPtr<UGroomComponent> Fur;
    UPROPERTY() TObjectPtr<UGroomComponent> Whiskers;
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    UPROPERTY() TObjectPtr<AStripesToy> Toy;
    UPROPERTY() TObjectPtr<AActor> Post;     // His scratching post, tagged so in the level.

    struct FStep { FVector2D Place = FVector2D::ZeroVector; float Heading = 0; };
    struct FOrder { float From, Until; FVector2D Move; bool bHurry; FString Word; bool bDone = false; };
    /** One paw: held where it stands, or stepping to where it should be. */
    struct FPaw { FVector Lock, Goal, Out, Off = FVector::ZeroVector, StepFrom; bool bLocked = false; float Step = -1, Lift = 0, Slid = 0; };
    /** A ledge he means to cross: where he must stand and which way he faces. */
    static constexpr float TooNear = .3f;     // Nearer a ledge than its clip's edge by more than this, his face would touch it.
    struct FCrossing { const FStripesClip* Clip = nullptr; FVector2D Mark = FVector2D::ZeroVector; float Heading = 0, Rise = 0; bool bJump = false, bLined = false, bToy = false; };
    /** On his way to his toy, or to his post (Before is then only the side he goes to it from): the movement he means to begin there, whether he takes the toy the other way round, and the line his nose is to follow. */
    struct FHunt { const FStripesClip* Clip = nullptr; FTransform Before = FTransform::Identity; bool bOwn = false, bSwap = false, bLooked = false, bHalts = false, bPost = false; float Age = 0, Skew = 0, First = 0; int32 Tries = 0, Reached = 0; TArray<FStep> Way; struct FWay { const FStripesClip* Clip = nullptr; FTransform Before = FTransform::Identity; float Cost = 0; }; TArray<FWay> Ways; };
    /** Something he has been asked, or has chosen, to do. */
    struct FWant { FName Word; const FStripesClip* Clip = nullptr; FName Posture; float Age = 0; bool bOwn = false; };

    // Stripes.cpp: input, body and camera.
    void ReadPlayer(float Seconds);
    void ReadMouse(const class APlayerController* Player, float Seconds);
    void Press(const FString& Word);
    void Advance(float Seconds);
    void Settle(float Seconds);
    void Play(float Seconds);
    void Pose(float Seconds);
    void PlacePaws(TArray<FTransform>& Bones, const FTransform& Here, const FVector* Goals, const FQuat* Held, float Seconds);
    void Stir(TArray<FTransform>& Bones, float Seconds);    // What moves him before his paws are placed: his chest after his head, his weight from side to side.
    void Loosen();                          // Tells the soft layer which bones hang, and from what.
    Soft::FState Feel() const;
    void Life(TArray<FTransform>& Bones, float Seconds);
    void Pose(TArray<FTransform>& Bones, const FString& Made);
    void Watch(float Seconds);
    // Game.cpp: he and his toy.
    bool Go(bool bOwn);                     // He would like to play with it.
    bool Sharpen(bool bOwn);                // Or to scratch his post.
    bool NearPost(float Within) const { return Post && FMath::Abs(Post->GetActorLocation().Z - Spot.Z) < 8 && FVector::Dist2D(Post->GetActorLocation(), Spot) < Within; }
    void Seek(float Seconds);               // Walks up to it and squares up so that the movement meets it as it lies.
    void Meet(bool bSwap, FVector2D& Mark, float& Heading) const;
    bool Pick();                            // Of the ways to lie down to it and to walk there, the best that has room.
    static float Askew(const FStripesClip* Clip);
    static float Effort(float Turn_, const FVector2D& Over);
    bool StepsRound(float Turn_, const FVector2D& Over, float& Worse) const;
    static void Bends(const FStep& From, const FStep& To, float Round, TArray<TArray<FStep>>& Out);
    void Chain();                           // One movement with it leads into the next.
    void Fetch();                           // Lays his toy down when the game begins.
    bool Fixed();                           // -Eye= holds the camera still, for pictures that copy a real one.
    void Hand(float Seconds);               // The toy goes where the movement has it, or is pushed about by whatever of him touches it.
    void Measure(const TArray<FTransform>& Bones, const FTransform& Here, float Seconds);
    void Report();
    FStep On(float Back) const;
    FStep Along(float Back) const;          // On, eased towards a straight back.
    void Reface();                          // Puts his nose where he now stands, once he no longer walks.
    void Relay();                           // Redraw the path along the way he stands now.
    void Turn(TArray<FTransform>& Bones, int32 Bone, const FQuat& By) const;
    void Reach(TArray<FTransform>& Bones, int32 Paw, const FVector& By, const FQuat& Held) const;
    float Clear(const FVector2D& From, float Heading, float Reach, bool bFace = true) const;    // bFace: his head goes first and needs room too.
    float Into(const FVector& Place, float Round) const;       // How deep a ball is inside something that stands on his floor.
    void Unbend();                          // From his path to standing square within one movement: the blend straightens him.
    float Fitted(float Gap, bool& bLast) const;     // How much longer his last strides must be to end at a mark.
    float Free(float Curve, float Far, float Round = 100, float Wide = 14) const;    // How far he can follow a curve before something stops him, going straight on once he has turned by Round. At speed he keeps up to Wide away from edges.
    float Choose(float Curve, float Far, float& Room, float Round = 100, float Pace = 0, float Wide = 14) const;// The nearest open curve to the one he wants.
    void BackUp(float Seconds);
    void LineUp();
    bool CanLeap(FCrossing& Way) const;
    void Spring(const FCrossing& Way);
    void StandClear();
    float Beyond();
    bool Settled() const;                   // What is left of this movement is only standing: every paw is down for good and he goes no further.
    float Match(const FStripesClip* Gait) const;            // The moment of a stride that suits where his paws are.
    bool FindSwing(float Towards, float& Out, FVector2D& Over, bool bAnyFloor) const;
    bool AtMark() const { return Crossing.Clip && Speed <= 0 && (Crossing.Mark - FVector2D(Spot)).Size() <= 13; }
    float Ground(const FVector2D& At) const;     // The flat floor he goes by. Far below him where uneven ground is too steep to step onto.
    float Floor(const FVector2D& At) const;
    float Top(const FVector2D& Place) const { const float Rise = Bump(Place, 60); return Rise > 0 ? FMath::Max(Floor(Place), Spot.Z + Rise) : Floor(Place); }      // With any uneven ground on it.
    // Paws.cpp: fits his finished pose to uneven ground.
    struct FFoothold { float Rise = 0, Back = 0, Flat = 0, Settled_ = 0; FVector Normal = FVector::UpVector, Prior = FVector::ZeroVector; FVector2D Was = FVector2D::ZeroVector; bool bKnown = false; };
    void Survey();
    float Bump(const FVector2D& Place, float Around, FVector* Normal = nullptr) const;
    float Tilted(const FVector2D& Place) const;
    float Rough() const;
    bool Rises() const;
    FTransform Plant(TArray<FTransform>& Bones, const FTransform& Here, float Seconds);
    void ReportPaws() const;
    int32 Bone(const TCHAR* Name) const { const int32* At_ = Index.Find(Name); return At_ ? *At_ : INDEX_NONE; }

    // Film.cpp: one unbroken take, asked for a movement at a time.
    void Rehearse();
    bool Shoot();
    void Direct(FVector2D& Move);
    void Shoot(float Seconds);

    // Mind.cpp: what he does next.
    void Begin(const FStripesClip* Clip, float From = 0, bool bJoins = false);   // Joining clips meet pose for pose and need no blend.
    void Next();
    void Stand();
    bool MayLeave(float Before) const;
    bool Wants(bool bOwn, const FString& Word);
    bool Fits(const FStripesClip* Clip) const;  // Floor under every part of a movement, from where he stands.
    void Refuse(const FString& What, const TCHAR* Why);
    void Think(float Seconds);
    void Say(FName Sound);
    void Heard(FName Event);
    void Touch(int32 BoneTouched, bool bStroke);
    int32 Under(const FVector& From, const FVector& Way) const;
    bool FindCrossing(const FVector2D& From, float Heading, float Far, bool bJump, FCrossing& Out) const;
    bool Walking() const { return Now && Now->Travels(); }
    bool Steady() const;
    bool IsPosture(const FString& Word) const;
    float Slope(const FVector2D& Place) const;
    const FStripesClip* StepsAt(FName From, FName To, float Phase) const;     // The steps that lead from one gait to another, or to a stand, from here in the stride.
    const FStripesClip* StopAt(float Phase) const { return StepsAt(TEXT("walk"), TEXT("stand"), Phase); }
    bool Footing(const FStripesClip* Clip) const;       // Floor under every paw he plants during a movement, and no joint inside a ledge.

    FStripesLibrary Library;
    TArray<const FStripesClip*> Gaits;      // Slowest first.
    TArray<int32> Parents, Pivot;
    TArray<FTransform> Rest, RestLocal;
    TMap<FName, int32> Index;

    // What he is doing.
    const FStripesClip* Now = nullptr;
    float At = 0;                           // Through the clip, or through the stride.
    FName Posture = TEXT("stand");
    FWant Want;
    FCrossing Crossing;
    bool bDone = false;                     // A once-only movement has run out and its travel is counted.
    int32 Rounds = 0;                       // Times left to repeat an action.
    FVector Spot = FVector::ZeroVector;     // Where he stands or started this movement, and his heading.
    float Facing = 0, RiseScale = 1;
    float Straight = 0;                     // 0 on his path, 1 square and straight.
    bool bPath = true;

    // Blending: each joint's distance from the new movement, springing to nothing.
    TArray<FTransform> Joints;
    TArray<Soft::FSeam> Seams;              // What is left of the last movement, joint by joint: where it was and how fast it was going.
    TArray<FTransform> Former;             // The joints one frame before.
    float Lasted = 0;                       // How long that frame was.
    bool bBlend = false;
    FPaw Feet[Paws];

    TArray<FStep> Trail;                    // Every half centimetre behind his nose.
    float Travelled = 0, Laid = 0, Bend = 0, Speed = 0, Still = 0;
    FStep Nose;
    FVector2D Wish = FVector2D::ZeroVector;
    bool bHurry = false;
    FVector2D Sidle = FVector2D::ZeroVector;    // How far he moves over while stepping round.
    float Hasten = 1, HastenTo = 0, NextHint = 0;      // How much quicker a leap's crouch goes by than its clip has it, and until when.
    static constexpr float Leaps = 36;      // How far short of a leap's own mark he can still go from, cm.
    bool bOnward = false;                   // Up on something he walks on a step or two, clear of its edge.
    float Drift = 0;                        // How fast he shifts to line up with a ledge.
    float Fit = 1;                          // His strides are stretched by this so that he stops where he means to.
    FVector2D Shift = FVector2D::ZeroVector; float ShiftTurn = 0, ShiftFrom = 0, ShiftTo = 1;   // What a leap makes up for while his front paws are off the floor.
    float FaceUp = 0;                       // How far he lifts his face to miss a ledge.
    TArray<FTransform> Bent;                // His last pose along his path.
    float SwingPace = 0;                    // From rest to full pace and back while he does.
    float Swing = 0;                        // Radians still to turn on the spot, stepping round.
    float TailClear = 0;                    // How far his tail is raised to miss a ledge behind him.
    float NextLedge = 0;                    // After a ledge that did not suit him he goes round it for a while.
    bool bBraking = false;                  // Something got in his way at speed: he slows as hard as he can, footfalls or not, until he walks.
    const FStripesClip* Other = nullptr;    // Another way to take this stride.
    TMap<FName, TArray<const FStripesClip*>> Strides;    // Other ways to take a stride of a gait, by its name.
    float Changed = -9;                     // When he last changed gait.
    float Eased = -9;                       // When he last dropped to a slower gait. He does not speed up again at once.
    int32 Stuck = 0;
    float Backing = 0, NextTry = 0, Turned = 0;

    FHunt Hunt;
    bool bPostOpen = false;
    bool bSwapped = false;                  // The clip's toy is the real one end for end.
    const FStripesClip* ToyIn = nullptr;     // The movement that has it now.
    bool bKeen = false; int32 Bouts = 0;     // He has let go but is not done with it, and how often he has gone back in a row.
    FToyPose Astray; float AstrayFor = 0, AstrayFrom = 0;         // What it was out of place by when that began. It goes while he takes hold.
    float Keyed = 0;                        // How far the movement alone decides what every part of him does.
    float WorstOff = 0, WorstCore = 0; FString CoreAt;

    // Weight over every movement: what hangs lags, what lands gives. -Soft=0 leaves it out.
    Soft::FLayer Layer;
    bool bSoft = true;
    float Firm = 0, Trails = 0;            // Trails: how much his tail is held out behind him, at a trot and a run.
    FTwitches Twitch; FLids Lids; FTransform Portrait;
    float Free_ = 1;                        // How far he may look about.
    float Lead = 0;                         // How far his head looks into a bend.
    FVector2D Regard = FVector2D(1e3f, 0);  // Where he was last sent to look.

    // Left alone.
    float Alone = 0, Patience = 6, Tired = .2f, Wander = 0, Seated = 0;
    FVector2D WanderTo = FVector2D::ZeroVector;
    bool bAlone = true;
    TMap<FName, float> Did;

    // Being touched.
    FName Region; float Touched = 9, Petted = 0, Annoyed = 0, TouchSide = 0; FVector2D Cursor = FVector2D::ZeroVector; bool bStroking = false, bDragging = false; float Petting = 0;

    float Yaw = 0, Pitch = -15, Distance = 140;
    FVector Focus = FVector::ZeroVector;
    Soft::TFollow<FVector> Follow, Arm; float Brisk = 0; FVector Watched = FVector::ZeroVector; bool bWatched = false; FVector Loosely(const FVector& Middle, float Slack, float SlackUp, float Seconds);     // The camera keeps up with him, and swings round him at its own pace.
    float Look = 0, Nod = 0, Carry = 0, LookTo = 0, NodTo = 0, NextLook = 2, Gaze = 0, Calm = 1, Arch = 0, TailUp = 0;
    float NextBlink = 3, Blink = 9, BlinkLength = .3f, BlinkMuch = 1, BlinkBack = .3f;
    const FStripesClip* Face = nullptr; float FaceAt = 0;   // A meow or blink over any posture.
    struct FTap { float From = 0, Until = 0; FString Key, Start, End; bool bDown = false; };
    TArray<FTap> Taps;                      // Scripted real key and mouse events, for testing the controls themselves.
    float Lash = 0;                         // How hard his tail lashes, eased in and out.
    int32 Poking = INDEX_NONE;             // The joint pressed, until it proves a poke or a stroke.
    bool bPointer = false; FVector2D Pointer = FVector2D::ZeroVector;
    void Tap(APlayerController* Player);
    TArray<FOrder> Orders;                  // A scripted run for tests.

    // A take for the camera.
    struct FCue { FString Word, Shot; float Much = 0; bool bLedge = false; float From = -1, Doing = -1, Mid = -1, Height = 0; FVector2D Place = FVector2D::ZeroVector; int32 Moves = 0; };
    TArray<FCue> Take;
    int32 Cued = 0, ShootFrom = 0, ShootCount = 0;
    float TakeWay = 0;
    FVector Lip = FVector::ZeroVector;     // Where his path meets the edge of the ledge ahead, once the film has got that far.
    float Wider = 0, WiderRate = 0;          // How far the camera has drawn back for a leap.
    float Beside = 0, BesideRate = 0;      // How far the camera has come round to stand level with that edge.
    FVector Aimed = FVector::ZeroVector, AimRate = FVector::ZeroVector, AimRateRate = FVector::ZeroVector, FocusRate = FVector::ZeroVector;
    FVector Framed = FVector::ZeroVector, Frame = FVector::ZeroVector, FrameRate_ = FVector::ZeroVector;

    // Uneven ground.
    FUneven Uneven;
    FFoothold Holds[Paws];
    FVector Lean = FVector::ZeroVector;     // How his body lies on it: its slope to his left and ahead, and its height above the flat floor.
    FVector LeanRate = FVector::ZeroVector;
    FVector2D StoodAt = FVector2D::ZeroVector;
    float Drop = 0, Planting = 1, Lying = 0, Steadied = 0; bool bLeaning = false;
    float Floats = 0, Sinks = 0, Shakes = 0, Bobs = 0, Rode = 0, RodeBy = 0, Pitched = 0, Rolled = 0, Highest = 0, Dropped = 0, Buried = 0; double GapSum = 0; int32 GapCount = 0; FString FloatsAt, SinksAt, BuriedAt;

    // What the tests read.
    TArray<FVector> Last, Before;
    float WorstSlide = 0, WorstReach = 0, WorstJolt = 0, WorstStretch = 0, Deepest = 0, WorstSide = 0; FString SideAt, JoltAt, StretchAt, SlideAt, DeepAt;
    float WorstFace = 0; FString FaceAtLedge;
    float WorstAside = 0; FString AsideAt;  // How far from the middle of the picture he gets, 1 at its edge.
    void Framing(const FVector& Aim);
    float WorstTail = 0, WorstCurl = 0; FString TailAt, CurlAt;    // How far the tip of his tail has swung from where the clip puts it.
    int32 Refused = 0, Moves = 0;
    int32 Counted = 0; double Began = 0;
};

/** A short, plain list of the keys. */
UCLASS()
class AStripesHelp : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};

UCLASS()
class AMeowGame : public AGameModeBase
{
    GENERATED_BODY()

public:
    AMeowGame();
};

/** Editor help for unreal/cat.py: Unreal keeps a groom's slot name from Python. */
UCLASS()
class UStripesTools : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = Stripes)
    static void Dye(UGroomAsset* Groom, UMaterialInterface* Material, bool bSteady);
};
