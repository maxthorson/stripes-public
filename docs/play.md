# Playing Stripes

`unreal/build.sh` compiles the game and `unreal/play.sh` opens it. He finishes what he is doing before he starts the next thing, so a key is a request: a wash ends its lick, a loaf gets up, and then he walks. Let go of a direction and he drops it.

## Controls

| Action | Keyboard and mouse | Gamepad |
| --- | --- | --- |
| Walk, relative to the camera | WASD or arrows | Left stick |
| Run | Hold Shift | Right trigger |
| Jump up onto something or down from it | Space | A |
| Sit | Q | B |
| Loaf, again for one paw out | Z | Left shoulder |
| Lie down | L | D-pad down |
| Nap | N | D-pad right |
| Wash | G | X |
| Stretch | T | Right shoulder |
| Roll | F | D-pad left |
| Poke with a paw | V | D-pad up |
| Pounce | P | Left trigger |
| Play with his toy | J | |
| Scratch his post, near it | K | |
| Crouch | C or left Ctrl | |
| Meow | M or E | Y |
| Trill, hiss, yawn | B, X, Y | |
| Poke him | Click him | |
| Stroke him | Hold on him and move | Right stick click, his head |
| Look round him | Drag beside him, or drag with the right button | Right stick |
| Zoom | Wheel | |
| Help list | H | Start |
| Back to the start | R | Back |

Walking at a ledge he can reach makes him climb it or step down front paws first. He jumps on Space, at once, but only where there is something to jump onto or down from; anywhere else Space does nothing. He can hop onto the rocking chair and nap there. He also jumps when it is too far to step. Left alone, he finds things to do.

He walks, trots and runs, and changes between them footfall by footfall. Clips such as `run_start_l`, `trot_slow_r` and `run_trot_l` take over at the moment in the stride they were made for, with no blend. That takes room. With 5.4 m clear ahead he runs, with 2.4 m he trots, and with less he walks briskly. For a sharp turn he drops from the run to a trot, and he runs again once he faces the new way. If something still turns up too close he brakes hard, blending, and the log says so.

At a ledge he stretches or shortens his last strides so that he stops at the distance the jump or climb was made for. For a leap up he looks at the top, bobs his head once or twice, puts his weight back, treads with each hind paw and goes down into the crouch, about a second in all. After it he walks a step or two on from the edge when there is room. Space still works on the way there. If he is nearer than that, he steps back first, or round when there is no room behind, and is never started with his face in something.

## Paws on uneven ground

Behind his starting place is a small test course: a 15 degree slope, a platform, three 6 cm stairs, and a patch of low rocks beside them. `Source/MeowAstra/Paws.cpp` is the last thing done to his pose. It finds the ground under each paw, bends each leg to reach it, turns the paw to the surface and tips his body with the slope. On a flat floor it changes nothing.

To let him walk over something else, give any actor in the level the tag `Terrain`. A level with its own terrain does not get the test course, and `-NoCourse` leaves it out. He walks over steps of up to `StepUp` and goes round anything steeper.

The values are in `Config/DefaultGame.ini`, read when the game starts, and are explained in `Stripes.h` under "Paw IK". While playing, press the ` key and type for example `set Stripes PawAlpha 0`.

| Value | Now | What it does |
|---|---|---|
| `PawAlpha` | 1 | All of it. 0 leaves his pose as animated, only lifted to the ground's height |
| `RunAlpha` | 0.3 | What is left at a run. In a jump it is 0 |
| `TraceLength` | 30 | How far above and below a paw he looks for ground, cm |
| `PawInterpSpeed` | 18 | How quickly a paw goes to the ground. Lower is softer |
| `BodyInterpSpeed` | 7 | How quickly his body follows |
| `MaxPawOffset` | 8 | The farthest a paw may leave its place under his body, cm |
| `MaxPawTilt`, `MaxBodyTilt` | 30, 22 | Degrees |
| `StepUp` | 7 | The highest step he walks over, cm. Read only at the start |

## His toy

The sage green shag toy lies on the floor where he starts. `art/stripes/toy.py` makes it and `unreal/toy.sh` brings it into Unreal in about 15 seconds. Like the cat's own mesh it is not in git, so run that once in a new copy of the project. Without it he plays on, the toy is missing and the log says so.

On J, or by himself when it lies within 2.6 m, he gets up if he has to and goes to it. Once he stands he compares every movement with a toy track that begins from standing or crouching, either end of the toy, and several ways to get there, and takes the one that is soonest: stepping round and over on the spot (up to 50 cm), a turn on the spot and then a few strides, or a curve that goes round the toy. The toy may lie up to 25 degrees askew for a movement, or 40 for one that spins it round anyway. Stepping round, his head leads and his body waits for a paw whenever a leg is at full stretch, so nothing is typed in about how long his legs are. If walking there does not work out he stops and looks again. He gives up after seven tries or 45 seconds. Walking him, or asking for anything else, calls it off until the movement has begun. Within 45 cm he has it in 1.6 to 5.2 seconds.

While the movement plays, the toy is exactly where its track says, and but it lies still where it is until the movement first stirs it, and is then drawn straight in .6 seconds. One movement that ends in a posture from which another with the toy begins leads into it. When he lets go he often has another go at it after a few seconds, less often each time and the more tired he is. Afterwards the toy lies where he let go. If he walks into it, his paws push it. Its skin gives under his paws and body and on the floor (`Toy.cpp`).

As long as he has it, `Softness.h` adds no weight or sway, chance adds no blink, ear flick or drift, and his tail keeps near the line of the clip.

## What moves by itself

`Softness.h` hangs weight on the pose of every frame: belly, thighs, shoulders and hips give at a footfall or a landing, the tail trails, and he breathes. The planted paws are then put back. When one movement gives way to another, each joint keeps the speed it had: the old pose and the old speed die out together over the new clip, except in the gait changes above, which need no blend. `Twitches.h` adds ear flicks, glances, tail-tip flicks, skin ripples and sighs at uneven times. On his feet his weight goes from leg to leg every second or two, his chest follows his hips and his head, and somewhere new he looks round more. Neither needs anything from the clips. The log writes `small: ear` and so on for each. `Softness.h` began as a study. The copy here has three changes of its own: his head wanders half as much on the move, a leg pushes his tail aside at 120 cm/s at most, and at speed the tail is drawn towards the line of the clip (`Held`), so it trails behind him with a small counter-swing. Keep them if a newer study replaces it. Tune it in `AStripes::Pose`.

## Filming one take

```bash
unreal/play.sh film
```

He walks in, looks round, runs, stops short of the ledge, jumps up, pauses, sits, washes, stretches, lies down, washes on one elbow and settles into the loaf, all through the same movement code as play. At the ledge the camera stands in line with its edge until he is up, then comes round to his face. The wash on one elbow is left out until he has a movement for it. The result is `build/ue/film.mp4`, with a contact sheet beside it. A run without pictures comes first and measures every hand-over. Then the take is filmed in windows of nine seconds, each replaying it from the beginning. Frames shared between windows are compared.

`unreal/play.sh film dry` stops after the numbers. A name may follow `film`, and further flags go to the game. `TAKE` changes the action, `START` where he stands (`x,y,z,degrees`), `ONLY=400,350` films just those frames (360 at most), and `WIDE` and `HIGH` the size.

The camera does not copy his steps. He has a few centimetres to move in the picture before it stirs, and then it is drawn along after him.

`TAKE` is a list of cues with `/` between them. Each waits for the one before to end.

| Cue | Meaning |
| --- | --- |
| `walk:85`, `run:200` | That many centimetres straight ahead |
| `walk:ledge`, `run:ledge` | Until he sees the ledge |
| `jump` | Jump at the ledge he sees. He must face it: on the chair he faces its back, so this cue stops the take there |
| `post` | Go to his post and scratch it |
| `look:3` | Look to one side and then the other, once he stands |
| `pause:3` | Rest while an ear and his tail tip twitch |
| `wash@sit:8`, `wash@prop:8` | Any wash he knows in that posture, of his face for choice |
| `still:3` | Stay as he is for 3 seconds |
| `toy` | Go to his toy and play until he lets go of it. A take has a toy only with `-Toy=` |
| `sit`, `loaf`, `lie` and the other postures | Take that posture |
| A clip name, such as `stretch_bow` | Do it once. `wash_paw_l:5` ends at the first good moment after 5 seconds. Always give a wash its seconds, or he goes on washing and the take never ends |

### Beside the real videos

```bash
TAKE="toy/still:1.5" START=0,0,0,0 VIEW=above unreal/play.sh film toyabove -Toy=127,-13,-36
python3 unreal/beside.py toyabove above
```

`VIEW=above` and `VIEW=low` put a fixed camera where the phone was in two videos of him with his toy, laid over the movement by where the toy lies in both. The numbers are in `unreal/film.py`. The phones were held by hand, so a still camera agrees with them to a few centimetres. `beside.py` lays the film next to the video on the same clock, as `build/ue/NAME_beside.mp4` and `.jpg`. The videos stay outside the repository; `STUDY` says where they are.

## Testing

```bash
unreal/play.sh test NAME SECONDS "seconds,forward,right,hurry,word/..."
```

This films a scripted run of 12 seconds at most. `test dry` gives only the numbers, runs much faster than real time and has no limit. `test speed` measures the real frame rate. The log lists each movement, each refusal and why, paw slide, bone stretch, the sharpest jolt, how far his face entered a ledge, how far he strayed from the middle of the picture and how far a joint went under the floor.

| Flag | Effect |
| --- | --- |
| `-Seed=3` | The same choices every time |
| `-Alone` | With `-Drive`, he may also act by himself |
| `-At=x,y,z,degrees` | Where he starts |
| `-Keys=from,until,W/2,3,LeftMouseButton,head,lumbar1` | Presses real keys, and points at or strokes along his joints. Give `test` the script `x`, as a real one takes the place of the keys |
| `-Soft=0` | Without the hanging weight and the carried speed, to compare |
| `-Bare` | No fur, faster |
| `-ViewYaw`, `-ViewPitch`, `-ViewDistance` | The play camera |
| `-Motion=FOLDER` | Clips from another folder |
| `-Shoot=first,count` | Keep only those frames of a scripted run or a take, with `-DumpMovie` |
| `-Toy=x,y,degrees`, `-Toy=none` | Where his toy lies, and the direction of its length |
| `-Eye=x,y,z,yaw,pitch,roll,degrees` | A camera that stays there, and how many degrees it sees across |
| `-Quit=12` | Closes the game after 12 seconds |

## What the game reads from the clips

The format is in [motion-contract.md](motion-contract.md). A new clip needs no code if its name or a tag says what it is.

- A key or an idle whim takes any clip whose name starts with its word, or that carries it as a tag: `wash`, `stretch`, `roll`, `play`, `pounce`, `yawn`, `scratch`, `shake`, `sniff`, `look_up`, `look_back`, `knead`, `meow`, `hiss`, `trill`, `chatter`, `blink`.
- `pet_REGION` and `react_REGION` answer a stroke or a poke there. Without one, he uses clips tagged `affection` or `startle`.
- Any pose a clip leads to is a posture, and can be asked for by its name. Left alone he finds the resting ones by himself, and washes in whichever has a wash.
- A clip with a `toy` track belongs to his toy and is never chosen for anything else. One from `stand` or `crouch` is a way to begin.
- A clip tagged `idle` that is not a loop is a small thing to do in the posture it starts from.
- `walk_b`, `walk_c` and so on are other strides of the walk, shuffled one by one. They need the walk's stride and phases.
- Clips from `walk`, `trot` or `run` to another of these or `stand` join gaits. They need `from_phase` and `to_phase`.
- Clips that change height and are named `jump` are leaps. The others are climbs and steps.
- Three or more of the same event in a clip mark the rounds of a wash or a knead, so that he can stop after any of them.
- The events `meow`, `chatter`, `hiss`, `yawn`, `purr`, `trill`, `lick` and `land` are also sounds. For `meow` he would pick one of `/Game/Stripes/Sounds/meow1` to `meow8`, numbered without gaps. No sound exists yet, so he is silent.
- A missing clip or bone is skipped. He refuses what he cannot do and logs why.
