# How an animation plugs into the game

The animation side writes files in `unreal/MeowAstra/Content/Motion/`. The game
side reads them. Neither needs the other's code. Both treat this page as fixed;
additions are fine, but changes to what is here must be agreed by both.

**`NAME.bin`** — as written by `art/motion/clips.py`: `int32 bones,
int32 frames, float stride_cm, float seconds`, one 24-byte name per bone, then
`frames × bones` row-major 3×4 float matrices. Each is a delta from the rest pose
in Unreal component space (x to his left, y forward, z up, cm). Posed bone =
rest · delta. A loop leaves out the repeated last frame. A one-shot includes both
ends. Matrices have the root motion removed.

**`clips.json`** — a list, one object per clip:

| Field | Meaning |
| --- | --- |
| `name` | File name without `.bin` |
| `kind` | `loop` or `once` |
| `from`, `to` | The posture it starts and ends in: `stand`, `sit`, `loaf`, `loaf_paw`, `lie`, `side`, `back`, `sleep`, `crouch`, `prop` |
| `seconds`, `stride` | Length, and ground covered per cycle in cm (0 when he stays put) |
| `root` | Optional, one `[x, y, z, yaw_degrees]` per frame: how far he has moved from the start, in cm, in the frame he started in |
| `planted` | For each of `fl fr hl hr`: list of `[start, end]` fractions when that paw carries weight and must not slide |
| `exits` | Fractions of a loop at which he may leave it without a paw in the air |
| `events` | Optional `[fraction, name]`, for example `lick`, `touch`, `land`, `yawn` |
| `tags` | Optional, for example `idle`, `wash`, `play`, `affection` |

Every clip that starts or ends in a posture uses that posture's exact shared pose,
so any `to` joins any matching `from`. Left and right versions end in `_l` and `_r`.

**Additions by the animation side.** Older readers can ignore them.

- `from` or `to` may be `walk`. `to_phase` says where in the walk loop the clip
  ends (as a fraction), `from_phase` where it must begin. `walk_start` runs from
  standing into the walk; `walk_stop_l` and `walk_stop_r` bring him from the
  walk's two `exits` to the shared stance. The walk itself never passes through
  that stance, so without these clips blend for about 0.2 s.
- `run_start_*` (walk to run), `run_slow_*` (run to walk), `trot_start_*` (walk to
  trot), `trot_slow_*` (trot to walk), `trot_run_*` (trot to run) and `run_trot_*`
  (run to trot), each with `_l` and `_r`,
  join the two gaits footfall by footfall: leave the first gait at
  `from_phase`, enter the second at `to_phase`, with no blend. `_l` and `_r` are
  the two exits, not mirror images. A plain blend between gaits slides the paws.
- `walk_b` and `walk_c` are the walk with other small differences: same stride,
  same `exits`, identical to `walk` at phases 0, .262 and .762, but 4.5% quicker
  and 4.5% slower. Shuffle them at phase 0 (never the same one three times) so no
  two strides are alike. Leave the clip's own `seconds` alone or scale them all.
- `run_b` is the run with other small differences: same stride, footfalls and
  `exits`, identical to `run` at phases 0, .2 and .62, but 5% slower. Shuffle it
  with `run` at phase 0 as the walks are.
- The right paws land a little early (hind right at .48, fore right at .72 of a
  stride; left hind 0, left fore .235), as his do on film.
- Joint shapes of the walk derive from open recordings of cats:
  Cat-FullBody-Neuromechanics (MIT), CatForelimbNeuromechanics (BSD-3) and Lecomte
  et al. 2021, doi 10.3389/fninf.2021.712623 (CC BY 4.0), averaged and changed.
- Trot: hind right lands at .49, fore right .03, fore left .53; run: hind right
  .10, fore left .44, fore right .57. Strides, cycles and `exits` are as before.
  The change clips' lengths and travel changed; read `seconds` and `root`.
- `sit_down`, `sit_up` and `stretch_bow` carry him a little (-3.4, +3.4 and
  +10.4 cm), given in `root`.
- Phase 0 of `walk`, `trot` and `run` is the left hind paw landing, so gaits can
  be blended at equal phase.
- `yaw_degrees` in `root` is positive when he turns to his left.
- `z` in `root` is a change of floor height (`climb_up`, `step_down`). The rise
  and fall of a jump on level floor is in the matrices.

- `edge` and `rise` (cm) on `climb_up`, `step_down`, `jump_up` and `jump_down`:
  how far ahead of his start the floor edge must be, and how much higher the new
  floor is. The clips are made for a 28 cm ledge. Read `edge` from the file, it
  changes when a clip is retuned.
  Since December 2026: `jump_up` and `climb_up` both start 39 cm from the edge
  (nose about 8 cm short of it) and finish 54 and 55 cm ahead of the start;
  `step_down` and `jump_down` start 19 cm from it and finish 67.5 cm ahead.
  Closer than 38 cm his face is in the ledge before he moves.
- `needs`: `mouth` or `lids` marks a clip that moves his jaw, tongue or eyelids.
  He has all three since 25 December 2026, so nothing has to wait for them.
- The washes (`wash_*`) carry jaw, tongue and lids, timed from the same strokes as
  their `lick` events: the event comes a quarter of the way into a stroke, with the
  tongue out. No two licks open equally far.
- Clips tagged `face` (`blink`, `meow`, `meow_long`, `hiss`, `trill`, `chatter`)
  start and end standing but are meant to be worn on the head over any posture.
- `prop`: lying on his right hip, propped on the right elbow, left forepaw free.
  `prop_down_l` enters it from `lie`, `prop_up_l` returns to `lie`. In it,
  `wash_face_l` licks the paw and wipes from behind the ear, `wash_neck_l` reaches
  over the back of the ear to the nape and rubs forward. Clips in `prop` list
  `planted` paws like any other; there a paw may rest on its side, so its toe
  tip can be up to 24 mm above the floor. The leaning foreleg and both hind
  legs stay planted all through the washes.
- `toy`: the file with the place of his toy, `NAME.toy.bin`, for a clip in which he
  has it. Little endian float32, one row per frame of the clip, nine to a row:
  x y z of its waist in cm, quaternion x y z w (its length is local y, up is local
  z), then degrees of bend at the waist about local z and about local x. Each half
  takes half of the bend. The space is that of the bones in the same frame, so where
  the clip has a `root` the toy is given from the root of that frame. Lying on the
  floor the waist is 2.5 cm up. The first row of a clip from `stand` or `crouch` is
  where the game lines him up; the last row is where the toy stays. A clip that
  carries on from another begins with the row the other ended on.
- `toy_play` begins where `toy_down` ends and goes `to` `stand`; `toy_hook` goes from
  `stand` to `crouch`. The game needs no other rule for them.
- Lying relaxed (`melt` in the source, so far only in `toy_play` and `toy_down`) his trunk
  is pressed flat and drawn out. Those frames carry a scale of its own for each axis in the
  matrices of the pelvis, the lumbar and thoracic bones, `withers` and `neck1`, from about
  0.7 to 1.15. Read the three by three part as it is. A bone's true turn comes out
  only after its columns are brought to length 1.
- `art/motion/detours.json` holds small elbow and knee turns that keep a limb out
  of the body. It is read at export and is not needed by the game.
- `stalk` is a slow, low gait. `pounce` goes from standing to standing,
  43 cm on, in 4.45 s; its `launch` is at 2.72 s and `land`/`touch` at 2.94 s.
- `pet_*` answer a welcome touch, `react_*` and `startle` an unwelcome one. The
  tags name further regions a clip also suits.
- Further events: `knead`, `rub`, `touch`, `sniff`, `bite`, `lap`, `lick`, `yawn`,
  `launch`, `land`, `meow`, `hiss`, `trill`, `chatter`.

**Extra bones** beyond the skeleton in `art/motion/skeleton.py`: `ear_l`, `ear_r`,
`eye_l`, `eye_r`, `jaw`, `tongue`, `lid_l`, `lid_r`. A lid's 0 to 1 degree means open
to shut; the game spreads it over bones of its own (`shut1` to `shut3`, `under`).
The jaw turns as the clip says up to 22 degrees and less and less beyond, so that a
yawn's 54 becomes 36. The tongue comes out no farther than 1.3 mm for each degree
of the jaw; the game lifts it over the lip and bends its tip (bone `lick`). These
bones are not in the clips, and clips made before them need no new bake. For
pictures, `-Face=lids,jaw,pitch,slide` holds his face still and
`-Portrait=yaw,pitch,distance` puts the camera in front of it. The game must
run when a clip or bone is missing. It then keeps the current posture and logs it.
- Idles are stillness with a few slow movements in them. Ear flicks, blinks, small
  glances and tail-tip flicks are not baked: in a loop they would come round like a
  clock. The game adds them at uneven times (`Twitches.h`), and about half of the
  half blinks are followed by another within a second or so.

## Joint limits

Every leg joint has a hard stop, set in `LIMIT` in `art/motion/limits.py` and enforced in `solve()` of `art/motion/pose.py`, so
no clip can be baked with a leg past it. If a paw is asked to go where the leg cannot take it, the paw stays short; a bone never stretches.

- Bends of the shoulder, elbow, wrist, hip, knee and hock come from a cat's published passive range (Jaeger 2007), measured from his standing angles.
- Lean and twist, and the swing of the shoulder blade, are estimates. No published figures were found for them.
- `art/motion/calm.py` eases a joint into its stop and bridges a moment where the leg would flip to another solution.
- The game's own small paw corrections on uneven ground do not know these stops yet. They never stretch a bone.
