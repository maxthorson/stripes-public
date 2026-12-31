# Plan: keyed clips for behaviours, code for reactions

Written 27 December 2026. Nothing here is built. Facts marked *checked* were read from the code, the clip files or the Unreal 5.9 source; the rest is design.

## Where he is today

His behaviours are already clips. *Checked:* there are 108 in `Content/Motion/`, sampled 30 times a second. Python in `art/motion/` works them out from written poses and timings, and `AStripes::Pose` plays them. What is missing is a way to **key them by hand**: there is no rig, no curves, and a fix to one paw means changing code.

So this is two separate changes:

1. **Authoring:** a rig in Blender, so a clip can be keyed and polished. This is what can make him look smoother.
2. **Playback:** an Anim Blueprint with montages and inertialization. This gives standard tools, previews and blending. It will not make the same clip look better: `Pose` already curves between frames and carries speed through a change of clip.

The first slice does them in that order, so the gain from each can be judged alone.

## Who owns what

| Stays in code | Becomes keyed clips |
|---|---|
| The 28 movement clips: walks, trot, runs, the changes between them, climb, step down, jumps, stalk, pounce | The other 80: washing, sitting, lying, loafing, sleeping, stretching, play, petting, face |
| Path bending, foot placing and paw IK (`PlacePaws`, `Plant`) | |
| Tail and loose flesh physics, breathing, ear and tail twitches, gaze, blinks (`Layer`, `Life`, `Lids`) | A clip may still key tail, ears, jaw, tongue and lids; code adds to it |
| Which behaviour comes next, when he may leave it, and refusals (`Mind.cpp`) | |

A clip converted to keys replaces its Python version one at a time. Clips nobody has converted keep working.

## 1. What changes in the pose system

`AStripes::Pose(float)` does everything in one function on the game thread, then hands over a finished pose. It is split into three parts, with no change to the maths:

- **Source:** where he is, clip sampling, the `Seams` blend, path bending. Used for movement and for any clip not yet converted.
- **Layers:** `Stir`, `Layer.Under`, `PlacePaws`, `Life`, `Lids`, `Layer.Over`.
- **Ground:** `Plant`, always last, then `Measure`.

The Anim Blueprint `ABP_Stripes` (parent: `UStripesAnim`) then runs:

```
Stripes Source -> Slot "Behaviour" -> Inertialization -> Stripes Layers + Ground -> Output Pose
```

*Stripes Source* and *Stripes Layers* are two small custom graph nodes calling the code above. They need a small editor module for their graph boxes. The toy also uses `UStripesAnim` and keeps today's path.

The layers read and write the actor (footholds, eye target, camera anchor, measurements), which is unsafe on a worker thread. With one cat the simple answer is to evaluate on the game thread: `a.ParallelAnimEvaluation=0` (*checked:* it exists in 5.9). The work is already done there today. Camera, touch and the toy read his pose after `Pose` in the same tick, so they must be moved after animation, or they will trail by a frame.

`Mind.cpp`, `clips.json`, postures, `exits`, `planted`, `root` and `events` stay as they are. A clip gains one field, `asset`, naming its Unreal animation. With no `asset`, it plays from its `.bin`.

## 2. Skeleton to rig and back

**Rig: his own skeleton with a light control layer, not Rigify.** Rigify would build a different skeleton and every clip would need retargeting. `art/motion/unreal.py` already builds his exact armature, so a new `art/motion/keyrig.py` adds to it:

- IK controls for four paws with elbow and knee directions, and a heel/toe roll.
- FK controls for hips, spine, chest, neck, head, tail and shoulder blades.
- Controls for ears, jaw, tongue and lids.
- Joint stops from `limits.py` as constraints. They are a guide while keying; `joints.py` stays the judge.
- The muscle bones (`quad`, `ham`, `calf`, `triceps`, `bicep`, `belly`, `chest`) get no controls. The export works them out from the pose as `rig.py` does now.
- Control bones are marked non-deforming and never exported.

**In:** a script loads an existing clip onto the controls and thins its 30 keys a second to a few editable ones. Nobody starts from an empty timeline.

**Out:** one export, two files from the same bake:

1. `NAME.bin` in the present format, so the 107 clip checks, the limits check and today's player all still work.
2. `NAME.fbx`, animation only, same axes and scale as `Cat.fbx`, imported onto the **existing** skeleton as an AnimSequence by a new step in `unreal/cat.py`.

`Cat.fbx` is never reimported for this. The coat is bound to that mesh, and the face shape depends on it.

**Source of truth:** `art/motion/keyed/NAME.blend`. The Python baker must skip any clip that has one, or the next bake would overwrite the keyed work.

Control Rig in Sequencer is possible later. It is not the first choice, because its result would have to come back out to reach the clip checks.

## 3. Blending without fighting

- **One clock.** The code keeps `At`, his place in the clip. It starts the montage at rate 0 and sets its position every tick (`Montage_SetPosition`). Exits, planted paws, root movement, licks and sounds therefore stay in step. No anim notifies.
- **One blender at each change.** Today's `Seams` handles movement to movement. Anything into, out of or between montages uses inertialization, with the slot's own blend time at 0. `Seams` is reset, not run, across those changes. Both at once would soften him twice and make the paws slide.
- **One owner of root movement.** The code still moves the actor from `root` in `clips.json`. Root motion is off in the assets.
- **Layers add, never replace.** They already work on top of whatever clip is playing. If a clip keys an ear, jaw or lid, code eases its own movement of that part down, using a per-clip list.
- **Shared poses are locked.** *Checked in the contract:* every clip that begins or ends sitting uses the exact same sitting pose. The rig file carries these as a read-only pose library, and the export refuses a clip whose ends do not match.
- **Paw IK is last** and unchanged. `planted` in `clips.json` still tells it which paws carry weight.

## 4. Steps, smallest first

Each step ends with a build, the 107 clip checks (59 known misses today, no new ones) and the number-only runs on the flat floor and the course. Each is its own commit. No images unless asked.

**Step 1. Round trip, no artistry.** Build the rig. Take `wash_paw_l` in, export it untouched, and compare with the original. Pass: every joint within 0.1 mm and 0.1 degrees, muscles and lids included. *Why this clip:* 14 seconds, sits before and after, has no root movement, and uses the paw, head, tongue, jaw and lids.

**Step 2. One keyed clip in the game.** Polish `wash_paw_l` on the rig and play it through today's player. **Stop: The owner compares old and new in the game.** If keyed is not clearly better, stop here; little has been spent.

**Step 3. The same clip through Unreal.** Split `Pose`, add `ABP_Stripes`, import the AnimSequence and play it as a montage with inertialization. First pass: the graph with no montage gives the same logs as today. Second pass: the montage matches the `.bin` within 0.1 mm and 0.1 degrees before the layers. A switch, `-OldPose`, keeps the old path for comparison.

**Step 4. Joins.** `sit_down`, `sit_idle`, `sit_up`. This proves a loop, root movement, chained montages, and leaving halfway when the owner presses a key.

**Step 5. The rest by family**, each a separate slice the owner can approve or stop:
washing, then stretching and yawning, then loafing and lying, then sleeping, then petting and small reactions, then toy play last.

**Step 6. Clean up.** Remove `-OldPose`. Keep the `.bin` files for movement and for the checks.

## 5. What could break

| Risk | Why | Guard |
|---|---|---|
| Lids stop closing | *Checked:* a clip shuts an eye by turning `lid_l` just **1 degree**. Unreal's animation compression can flatten that | Very tight compression error for these clips, or carry lids as curves. Step 1 and 3 compare them |
| Limbs change shape | Muscles, and the trunk in toy play, carry scale that differs by axis. FBX and bone inheritance can distort it | *Checked:* four sample clips have scale but no shear. Test in step 1. Leave toy play until last, or on `.bin` for good |
| Paws slide or swim | Blended twice, or root applied twice | The three "one" rules above; paw slide is already in the log |
| Camera, petting or toy a frame late | They read the pose in the same tick | Move them after animation in step 3 |
| A clip pops when joined | Its ends drifted from the shared pose | Export refuses it |
| Keyed work overwritten | The Python baker writes every clip | Baker skips clips with a `.blend` |
| Left and right drift apart | Many clips are mirrored by code | Key the left one, mirror on export |
| Joints pass their stops or limbs enter the body | Hand keys have none of the solver's safety | `joints.py` and the clip checks run on every export |
| Coat comes loose | Reimporting the mesh or skeleton | Animation-only import |
| Repeats look mechanical | A keyed clip is the same every time | Code variation stays on top; key short parts and vary the order |
| Graph can't be built from a script | Unreal's Python has little access to Anim Graphs | Lay out the four boxes once by hand in the editor. Fallback: build the same graph in C++ (`GetCustomRootNode`, *checked:* it exists) |
| Repo grows | Binary `.blend` and `.uasset` files, no Git LFS | One small `.blend` per clip that links the cat; watch the size |

The largest risk is not technical. Smooth curves do not make a cat: weight, pauses and small corrections do. That needs someone to look at it, against his own videos.

## Cost

Everything is free: Blender 5.3 and what ships with Unreal 5.9 (Anim Blueprint, montages, inertialization, compression). No plugin or asset to buy, and no new licence to accept.

Effort is mostly in polishing. Steps 1 and 3 are done once. Steps 2, 4 and 5 repeat per clip, and need pictures or the owner's eye to be worth doing.

## Decisions for the owner

1. **Who keys the clips?** Recommended: Claude does a first pass from his videos and the owner judges in the game. The owner can open the same `.blend` and adjust any key. Polishing blind will not work, so each keyed clip needs either a few still pictures or the owner's own look.
2. **Stop after step 2 to compare?** Recommended: yes. Most of the visible gain comes from keying, and step 3 is the larger and riskier change.
3. **Which behaviours matter most?** Recommended: washing, stretching, then sitting. The rest can stay as they are until he looks wrong doing them.
