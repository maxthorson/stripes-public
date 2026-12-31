# Stripes · Roadmap to a playable gift

[Product roadmap](docs/roadmap.svg) · [Jump to the full work order](#work-order)

**Where it stands, 26 December 2026.** Stripes is playable in Unreal 5.9 on the plain test floor. [See him](README.md#stripes-in-the-game). The 216 tasks keep their IDs. A box is checked only when its whole target has evidence, so most stay open although much of the work below exists in a first version. The checkmarks in 01–02 describe the Roblox prototype on [codex/roblox](https://github.com/maxthorson/stripes/blob/codex/roblox/README.md). None of its movement was reused.

| Chunks | State | What exists |
|---|---|---|
| 03 | In progress | A head measured from thirteen photos, a strand coat with his markings, softer eyes and muzzle, and a modelled skull to shape the face over. The coat is chosen. The owner is still correcting the face |
| 04 | Sound not started | The jaw, tongue and fangs move in a yawn, a lick and a bite. No meow |
| 05 | First version | Moving eyes, slow blinks, drooping lids, ear twitches, a tail that trails |
| 06 | First version | A playable build with a follow camera. Nobody has played it through by hand |
| 07 | First version | A four-beat walk timed from his own footage, with planted paws and turns led by the head. Paws, legs and body fit a slope, stairs and rocks, checked by numbers only. Next, if approved: [keyed clips for his behaviours](docs/hybrid-animation-plan.md) |
| 08, 13, 14 | First version | Sit, loaf, lie, nap in a tight curl on the floor or a rocking chair, scratch a post, wash in several places, stretch, eat and drink |
| 09, 10 | First version | Trot, run, brake, jump up, climb and step down. Run and leap loosened, then calmed at the owner's request on 26 December, not yet reviewed again. Every leg joint now has a hard limit |
| 11, 12 | First version | Three bouts with his toy, fitted to videos of him. Reacts to pokes and strokes |
| 15–24 | Not started | |

**Next.** Finish the face, get the owner's verdict on the looser run, leap and stretch, then give him his voice.

**Continue [03 · Make Stripes look real in motion](#03-make-stripes-look-real-in-motion).** The first priority is a hyperrealistic likeness at playing distance and up close. Stripes should look like himself when he is quiet and when he moves. The first preview must let you watch his jaw open and settle as he meows, see his eyes focus and blink, and follow the motion through his ears, whiskers, chest and tail.

| Milestone | Chunks | What the player gets |
|---|---|---|
| Saved | 01–02 | [Playable starting model](https://github.com/maxthorson/stripes/blob/codex/roblox/build/Meow%20Astra.rbxlx), reference views and repeatable checks |
| **First private preview** | **03–06** | His coat and silhouette, a synchronized meow, expressive eyes and a responsive tail in one playable build |
| Complete playable gift | 07–15 | Better steering and action transitions, his one-paw loaf, climbing, play, affection, sleep and grooming |
| Fine detail | 16–23 | Subtle weight shifts, folds, claws, material experiments, grooming contact, sound variations and optional views |
| Final verification | 24 | One tested build with evidence and a handoff |

## First private preview

**What the first private preview must show.** The controls are in [docs/play.md](docs/play.md). Show the first texture improvement in 03, a complete short call in 04 and a coordinated look and tail response in 05. Combine them in 06. If an item spans several passes, carry it forward with its S number. A long list of secondary refinements must not hold up a visible first result.

1. Launch the playable Unreal build. Hide help with H. Look from the front, side and behind, then orbit and zoom. Compare the face, fur, white chest, asymmetrical markings, build and ringed tail against the [photos](references/README.md#second-batch).
2. Press M or E. Watch a short and a long meow with sound, then replay them muted. The opening, changing shape and return to a closed mouth should still be readable. Inspect the jaw hinge, lips, chin, cheeks, tongue and teeth during the call. Verify the face relaxes after sound ends.
3. Watch him breathe, notice something, look up, blink and turn away. Check both eyes and ears, the whiskers, the shift of the head and shoulders, and the delayed curve of the tail. Compare a soft call with an alert response. Avoid moving every part on the same beat.
4. Walk, run a curve, climb and descend the ledge, then try Q, Z, G and T. Check that the coat follows the body, the jaw yields to a lick, and fur and eyes stay stable as the camera moves. Preserve existing controls and fix any broken behavior. The full steering overhaul follows in 07.
5. Save the tested local build and controls with a normal-speed playthrough or matching views and an audio check. Record any missing evidence. Keep a known-good build and distinguish technical checks from owner approval.

## How to run the work

- **Finish a playable change at each step.** Start with the most visible failure in the named sequence. Run the affected [portrait and engine checks](docs/TESTING.md), replay earlier controls, update [HANDOFF.md](HANDOFF.md) and keep a known-good build. Promote a candidate only after checking it. Leave a broad task open if only its preview behavior is ready.
- **Port the behavior in stages.** Keep the Blender sculpt, coat and rig aligned with the Unreal exports. Use the archived movement, meow and pose checks as references when rebuilding the rig. Inspect startup, playing distance and close zoom after each change. Repeat the preview after every later change.
- **Keep the whole list.** All 216 task IDs appear once. Check a box only when its full target has evidence. Repeat checks across builds even if their checkbox lives in an earlier chunk. [Previous grouping](https://github.com/maxthorson/stripes/blob/8b811ebb98b203378394aaf1b3581aff630d590d/ROADMAP.md) · [Original list](https://github.com/maxthorson/stripes/blob/2138dbaf2b0863cef2d045854cb5420137991ee3/ROADMAP.md). Use S numbers when reading older notes.
- **Keep references private.** Use [clip 45](references/README.md#img_4304mov-motion-notes) and [the photos](references/README.md#second-batch) locally. A and B can progress alongside any chunk. Missing media can leave a specific comparison open while playable work continues. Keep personal footage and soundtracks out of game files and external services.
- **Stay on the test floor and ledge.** Scenery, including the house and room reflections, requires explicit owner approval. A gift preview is a private local build. Publishing to Roblox requires separate permission.

## Work order

| Chunk | Playable change or check | Tasks |
|---|---|---:|
| **Saved work** | | |
| [01](#01-capture-the-same-tests-every-time) | [Capture the same tests every time](#01-capture-the-same-tests-every-time) | 4 |
| [02](#02-fit-one-standing-model-from-every-angle) | [Fit one standing model from every angle](#02-fit-one-standing-model-from-every-angle) | 4 |
| **First preview** | | |
| [03](#03-make-stripes-look-real-in-motion) | [Make Stripes look real in motion](#03-make-stripes-look-real-in-motion) | 21 |
| [04](#04-make-the-meow-visible) | [Make the meow visible](#04-make-the-meow-visible) | 10 |
| [05](#05-bring-the-eyes-and-tail-to-life) | [Bring the eyes and tail to life](#05-bring-the-eyes-and-tail-to-life) | 19 |
| [06](#06-review-the-first-playable-build) | [Review the first playable build](#06-review-the-first-playable-build) | 6 |
| **Complete playable gift** | | |
| [07](#07-walk-and-turn-without-sliding) | [Walk and turn without sliding](#07-walk-and-turn-without-sliding) | 8 |
| [08](#08-sit-look-back-and-tuck-one-paw) | [Sit, look back and tuck one paw](#08-sit-look-back-and-tuck-one-paw) | 12 |
| [09](#09-run-brake-and-change-direction) | [Run, brake and change direction](#09-run-brake-and-change-direction) | 14 |
| [10](#10-climb-step-down-and-land) | [Climb, step down and land](#10-climb-step-down-and-land) | 15 |
| [11](#11-notice-stalk-and-pounce) | [Notice, stalk and pounce](#11-notice-stalk-and-pounce) | 8 |
| [12](#12-relax-respond-and-ask-for-attention) | [Relax, respond and ask for attention](#12-relax-respond-and-ask-for-attention) | 9 |
| [13](#13-build-the-rest-of-his-daily-routine) | [Build the rest of his daily routine](#13-build-the-rest-of-his-daily-routine) | 13 |
| [14](#14-wash-sniff-and-investigate) | [Wash, sniff and investigate](#14-wash-sniff-and-investigate) | 8 |
| [15](#15-check-the-complete-playable-gift) | [Check the complete playable gift](#15-check-the-complete-playable-gift) | 8 |
| **Fine detail** | | |
| [16](#16-refine-the-weight-of-each-step) | [Refine the weight of each step](#16-refine-the-weight-of-each-step) | 9 |
| [17](#17-polish-rest-and-recovery) | [Polish rest and recovery](#17-polish-rest-and-recovery) | 5 |
| [18](#18-refine-paws-pads-and-claws) | [Refine paws, pads and claws](#18-refine-paws-pads-and-claws) | 5 |
| [19](#19-refine-close-up-materials-and-anatomy) | [Refine close-up materials and anatomy](#19-refine-close-up-materials-and-anatomy) | 14 |
| [20](#20-refine-fur-at-the-closest-zoom) | [Refine fur at the closest zoom](#20-refine-fur-at-the-closest-zoom) | 2 |
| [21](#21-finish-grooming-contact) | [Finish grooming contact](#21-finish-grooming-contact) | 4 |
| [22](#22-add-subtle-responses-to-stress) | [Add subtle responses to stress](#22-add-subtle-responses-to-stress) | 4 |
| [23](#23-finish-the-sound-and-viewing-options) | [Finish the sound and viewing options](#23-finish-the-sound-and-viewing-options) | 6 |
| **Final verification** | | |
| [24](#24-verify-the-complete-sequence-on-the-same-build) | [Verify the complete sequence on the same build](#24-verify-the-complete-sequence-on-the-same-build) | 2 |
| **Parallel work** | | |
| [A](#a-fill-gaps-in-the-motion-library) | [Fill gaps in the motion library](#a-fill-gaps-in-the-motion-library) | 4 |
| [B](#b-prepare-and-audition-the-voice-library) | [Prepare and audition the voice library](#b-prepare-and-audition-the-voice-library) | 2 |

## 01 Capture the same tests every time

**Saved baseline**

Reuse the [16 baseline views and replays](https://github.com/maxthorson/stripes/blob/codex/roblox/docs/baseline/README.md) and [five-clip index](references/README.md#contact-index-for-the-baseline). Keep the originals for comparison. S209 and S211 now travel with movement fixes.

**Check** — Capture only the views affected by each change. Compare the same marker, frame and camera.

- [x] `S202` Preserve a completely hidden interface when requested.
- [x] `S204` Index available owner footage by timecode, angle, phase and paw contact. Prefer Stripes when the movement is visible.
- [x] `S001` Measure relative sizes from several photographs. Correct for perspective and pose. Compare front, side, rear and overhead silhouettes.
- [x] `S018` Profile the existing 61 controls first. The suggested 150–250 control rig is an experiment. Benchmark before increasing bone count.

## 02 Fit one standing model from every angle

**Playable starting model**

Use [the fitted place](https://github.com/maxthorson/stripes/blob/codex/roblox/build/Meow%20Astra.rbxlx) and [standing comparisons](https://github.com/maxthorson/stripes/blob/codex/roblox/docs/fit/README.md). Keep the 61 controls and both skin resolutions for the next pass. Carry silhouette, fur and color into 03. Refine the blink in 05.

**Check** — Recheck startup, front and profile when changing shape. The first fit is usable while the short lower face, narrow seat and blunt ear profile stay visible on the list.

- [x] `S028` Add lower jaw and chin volume. Blend the cheeks into the neck.
- [x] `S029` Preserve asymmetry and his characteristic slightly unimpressed resting expression.
- [x] `S082` Separate individual toes. Distinguish front paws from longer rear feet.
- [x] `S031` Verify globe size, socket depth, eye spacing and placement from profile and front.

## 03 Make Stripes look real in motion

**Recognizable fur, face and body at both camera distances**

Start with the linked portrait. Check the face at matched angles and the cheeks against the resting chest. Compare the archived walk and sit at playing distance once the likeness holds. Match his asymmetric blaze, muzzle spot, chin, nape, white underside, socks and tail rings. Run coat color, directional grain, undercoat, guard hairs and lighting together in one bake. Preserve the fallback. Check the first playable result as soon as the biggest differences are visible.

**Check** — Compare 38 and 44 face-on, 36 in profile, 12 and 35 from behind, and 14 and 39 underneath. Record the same orbit and moving bend before and after at both zooms. Inspect seams, fur direction, sparkle and whether the white chest reads as fur. Test startup and frame cost.

- [ ] `S005` Calibrate head-to-body scale and paw size against photos 12, 15 and 18.
- [ ] `S002` Match his rounded rib cage, broad hips, substantial haunches and fuller lower abdomen.
- [ ] `S004` Shorten and thicken the apparent neck and smooth the shoulder transition.
- [ ] `S026` Match the broad cheeks from the front (38) and the forehead slope, nose projection and chin depth from the side (36). Verify both views with the same head sculpt.
- [ ] `S027` Correct muzzle width and length, individual whisker pads and the central philtrum.
- [ ] `S061` Match the irregular white blaze and dark forehead points and stripes.
- [ ] `S041` Use 42 and 44 to place the small gray freckle above the pink nose separately from the dark rim of his right nostril. Trace the narrow dark line down to the upper lip.
- [ ] `S062` Keep the brown patch on Stripes’s right muzzle, viewer’s left face-on. Check the white muzzle and dark chin.
- [ ] `S063` Match neck white, asymmetric patches behind the ears and dark spinal stripe.
- [ ] `S064` Trace each side’s irregular tabby bands and warmer agouti ticking in daylight.
- [ ] `S065` Keep belly white across the whole underside, with the irregular white and warm boundaries near each hip.
- [ ] `S066` Use 14, 31 and 32 to locate the dark patch inside his right foreleg. Verify it appears correctly as the white paws cross and each wrist turns.
- [ ] `S067` Count and place the rings using 15 and 33. Follow the broad black tip through the curl in 35 and the raised tail at the end of clip 45.
- [ ] `S060` Check the unequal white nape patches and the continuity of the dark stripe down his back while curled (35, 43) and walking away (clip 45, 26–29.67 s).
- [ ] `S068` Eliminate seams, mirrored identifiers and straight paint boundaries, especially in a bend.
- [ ] `S070` Separate a dense undercoat from longer guard hairs. Author flow maps by body region.
- [ ] `S071` Use very short hair around nose and eyes, longer ruff and chest fur, fluffy white abdomen and dense tail.
- [ ] `S072` Add within-patch color variation, clumping, stray hairs and short tabby grain.
- [ ] `S073` Soften silhouettes and remove triangular spikes and sparkling white flecks.
- [ ] `S077` Give back fur directional luster, belly fur soft diffusion and facial fur fine detail.
- [ ] `S203` Improve contact shadows, self-shadowing and material response across lighting conditions without changing the scene.

## 04 Make the meow visible

**A moving jaw and muzzle synchronized to each call**

Start with one short meow end to end. Trace playback from Voice through the displayed jaw in Rig and Play. Match anticipation, opening, peak and relaxed closure to the heard call. Rotate the lower jaw at the hinge. Let the lower lip, chin and tongue travel with it while the upper muzzle stays supported. Shape the mouth corners, cheeks and brief tooth reveal. Extend the same controls to long and soft calls. Give eyes and ears a small response and leave room for the tail cues in 05.

**Check** — Record M or E from the front, three-quarter and profile with sound. Scrub onset, peak and release at slow speed. Verify a visible opening, changing mouth shape, tongue and teeth only where appropriate, and a fully closed resting mouth. Test repeated calls, a turn, a silent mouth movement and a wash so the wrong action never owns the jaw.

- [ ] `S014` Refine jaw opening, closing and limited side motion, plus segmented tongue articulation.
- [ ] `S045` Shape upper and lower lips around a recessed oral cavity and a continuous closed lip line.
- [ ] `S046` Size canines and incisors correctly. Add premolars and molars where visible, gums and ivory shading.
- [ ] `S048` Round the tongue tip, add papilla texture, flexible curl, flattening against fur and upward curl during yawns.
- [ ] `S044` Scrub clip 45 at 22.8–24.2 s. Reproduce the brief lip parting and small tooth reveal as he looks back. Verify the tooth disappears when the jaw relaxes.
- [ ] `S047` Hide teeth, tongue and gaps at rest and through blink and turn transitions.
- [ ] `S049` Vary mouth shapes and cheek movement by vocalization. Coordinate jaw, lips, teeth and tongue.
- [ ] `S195` Remove static and background noise, normalize perceived loudness and avoid clipping.
- [ ] `S196` Audition all variations. Avoid immediate repeats and vary pitch and timing gently.
- [ ] `S197` Drive lips, jaw, ears, expression and eyes from the vocal envelope.

## 05 Bring the eyes and tail to life

**Coordinated attention from gaze to tail tip**

Match the shaded olive iris, lid sweep, pupil response and moving highlights in the same close-up used for the meow. Have him notice something with his eyes and ears before the head follows. Let whiskers, breath and posture respond, with a continuous curve and delayed tip on the tail. Draw timing from one intent. Vary the strength and delay so a quiet meow does not trigger every gesture.

**Check** — Orbit a slow blink and near focus. Eliminate the broad closed band seen in the fitted blink. Replay 34, 42 and 44 and clip 45 at 12–16.5 and 22–25.5 seconds. Compare one quiet call, one demanding call, a silent glance and a turn. Check the whole tail from behind and the face at close range.

- [ ] `S030` Match the sleepy lid line in 25–26 and 42, then the upward gaze in 34 and 44. Keep the olive iris partly shaded by the upper lid and reflections moving with the view.
- [ ] `S033` Paint fine radial fibers, olive/hazel/gold variation and a dark limbal ring.
- [ ] `S034` Drive pupil width and shape smoothly from light, interest, excitement and fear.
- [ ] `S035` Add wet, view-dependent primary and secondary reflections. Explore room reflections only after scenery approval.
- [ ] `S078` Give eyes wet depth and the nose a fine moist surface.
- [ ] `S036` Refine tear line, inner corners and upper and lower eyelid curvature.
- [ ] `S037` Verify a full blink from multiple angles. Prevent iris exposure and lid overlap.
- [ ] `S038` Give the two eyes independent aim and convergence on near objects.
- [ ] `S039` Add small gaze shifts, fixation, tracking and eye motion before head turns.
- [ ] `S040` Distinguish regular, affectionate slow, drowsy half-closed and progressively sleeping eyes.
- [ ] `S015` Add independent ear swivels, folds and twitches.
- [ ] `S053` Let both ears track sounds independently and flick spontaneously.
- [ ] `S055` Match the white whiskers, follicle positions, taper, length variation and curvature.
- [ ] `S057` Move forward while investigating, pull back when frightened and twitch while sniffing.
- [ ] `S013` Give the tail a continuous curve, delayed follow-through and counterbalance.
- [ ] `S123` Blend from a low, outstretched tail into a raised tail with a soft hook. Compare the tip changing direction after the base near 12–16.5 s and the rear view at 26–29.67 s in clip 45.
- [ ] `S024` Expand the ribs and abdomen independently during breathing.
- [ ] `S124` Separate chest and abdomen breathing, vary rhythm with rest and exercise and include occasional deep breaths.
- [ ] `S125` Add tiny head corrections, ear and whisker twitches, nose movement, swallowing and skin ripples.

## 06 Review the first playable build

**A private build to see, hear and control**

Join the fitted coat, meow, gaze and tail in the existing playable place. Frame the face and whole cat during a chin lift, a quiet sit, a call and a walk. Use clip 45 at 22–25.5 seconds for the head turn. Fix conspicuous popping, stale expressions, camera clipping, loud repeats and any broken controls. Save the working place, controls and matching views.

**Check** — Run the [first private preview](#first-private-preview) twice from a clean launch. Keep the strongest playable version and record unfinished details separately. Repeat S216 at each milestone.

- [ ] `S154` Study the chin-up response to touch in clip 45 at 22–25.5 s. Pose a brief upward and backward look with the chest still facing forward, then release the neck gently. Test the motion on the cat alone.
- [ ] `S160` Relaxed with loose posture, soft eyes and gentle tail.
- [ ] `S161` Curious with forward ears, extended neck and focused eyes.
- [ ] `S199` Smooth third-person camera acceleration and deceleration, independent orbit and cat-height perspective.
- [ ] `S200` Reframe naturally during sitting and sleeping. Prevent clipping and excessive bobbing.
- [ ] `S216` Capture evidence, identify unresolved artifacts and update the handoff before declaring a pass.

## 07 Walk and turn without sliding

**Move naturally at normal zoom**

Fix the W to S reversal first. Motion, Rig and Play share the same problem. Keep a loaded paw in world space through the display filter. When the body would exceed reach, release and take a shorter turning step. Preserve the head lead, carry the hips around the arc and retain the independent camera. Reuse the current mesh.

**Check** — Walk for 0.75 s, reverse, turn 90°, turn in place, stop and repeat with Shift. Compare clip 45 at 18.5–21.5 s. Beat the 1.7513-stud central pad drift and check by eye for skating, popping, stalled corners or a camera snap. Log contact duration and speed so shortening every stance cannot hide sliding.

- [ ] `S087` Pin loaded paws in world space. Quantify sliding, hovering and penetration.
- [ ] `S090` Keep paws clear of each other. Transfer weight before lifting the next leg.
- [ ] `S175` Standing to walking should orient and shift weight first.
- [ ] `S097` Recreate the tight return turn in clip 45 at 18.5–21.5 s. Compare overhead frames every 0.25 s using floor seams for orientation. Check that the nose changes direction before the shoulders and the rump follows the curve without pivoting in place.
- [ ] `S099` Let the leading forepaw step, shoulders rotate, ribs follow and spine form a smooth arc.
- [ ] `S100` Move the pelvis along the shoulders’ path, reposition each rear paw, counterbalance with the tail and straighten.
- [ ] `S102` Give stationary turns and 180° reversals distinct planted steps.
- [ ] `S103` Preserve forward travel through continuous turns, avoid instantaneous reversals and keep the rear and tail clear of walls.

## 08 Sit, look back and tuck one paw

**Give Stripes a recognizable resting sequence**

Use one rule for finishing an action, honoring held input and dropping released input. Reuse seated support for the one-paw loaf. Shift weight over the tucked side, wrap the tail and check the camera from 06. Connect the existing wash and stretch to this exit rule. Save new variants for later.

**Check** — Sit, glance back, rise into a curve, settle with one white paw out, then walk again. Compare 33–35 and 44, and clip 45 at 9.5–11.5 s. Hold and release movement midway through Q, Z, G and T. The final lick, paw landing and rise must read clearly.

- [ ] `S183` Define interruptible points and preserve momentum. Remember pending intentions, discard released directions and allow proportionate urgent reactions.
- [ ] `S128` Shift back, place rear paws, fold hind legs and lower the pelvis while the forepaws support him.
- [ ] `S127` Use clip 45 at 0–9.5 s to vary seated attention. Let him look up, turn away and glance back with his haunches planted and the tail lying long behind him.
- [ ] `S176` From sitting, lean forward, extend the hind legs and stand.
- [ ] `S174` Time the seated start against clip 45 at 9.5–11.5 s. Blend forward lean, rear lift and the first curved steps without stopping in a neutral standing pose.
- [ ] `S132` Lower the haunches, bring one paw under the chest and curl the wrist, then shift and repeat on the other side.
- [ ] `S133` Fold the hind legs alongside the abdomen, settle the chest and compress the underside against the floor.
- [ ] `S135` Make the one-white-paw-out loaf a distinct resting option. Match the extended left paw in 18–19 and 33–34 and the opposite paw in 44. Shift the chest over the tucked side and allow small readjustments.
- [ ] `S131` In the partial loaf, curve the ringed tail along the haunch so a white rear paw peeks out below the black tip (33). Compare from behind with 35 and check for clipping during breathing.
- [ ] `S177` From a full loaf, free both wrists before travel. From a partial loaf, let the extended forepaw take load while the tucked paw comes forward. Verify neither paw teleports when input is released.
- [ ] `S179` From washing, finish the current lick or wipe and lower the paw.
- [ ] `S180` From stretching, complete the stretch and step forward.

## 09 Run, brake and change direction

**Extend the same movement controls**

Use the contacts from 07. Separate shoulder and pelvic timing, preserve joint lengths and vary the gait continuously from a walk to a sprint. Drive the tail, lean, braking distance and first recovery step from the same trajectory. Compare footage as each gait is built.

**Check** — Measure support order, motion through a corner, braking and limb reach at several speeds. Verify the slow walk still feels controllable after a sprint. Recheck arm extension before the ledge pass.

- [ ] `S008` Separate upper-spine lateral flexion from lumbar bending, compression and extension.
- [ ] `S009` Let the pelvis rotate and transfer weight independently.
- [ ] `S011` Constrain front elbows and wrists, hind knees, hocks and ankles to plausible ranges.
- [ ] `S088` Preserve segment lengths and correct hinge direction throughout all poses.
- [ ] `S092` Match cadence, step length and contact order to the supplied videos.
- [ ] `S094` Add smooth lateral spinal flexion, correct vertical excursion, belly sway and head stabilization.
- [ ] `S101` Vary turn radius with speed, shorten inside steps, lengthen outside steps and lean under faster turns.
- [ ] `S104` Create distinct walk, trot, run and gallop gaits with progressive transitions.
- [ ] `S105` Show spinal extension and compression, hind feet reaching under the trunk, rear propulsion and shoulder extension.
- [ ] `S106` Add brief suspended phases, head stabilization, tail balance and believable braking.
- [ ] `S107` Carry momentum around corners and support occasional playful bursts.
- [ ] `S181` To reverse, look back, curve and step around. To stop running, decelerate and brace.
- [ ] `S209` Compare matching frames, measure timing and adapt the rig. Keep licensed external material within its permitted use.
- [ ] `S211` Match silhouettes against reference footage. Measure paw slide, limb extension and joint angles.

## 10 Climb, step down and land

**One approach and landing system**

Choose climb, careful descent, deliberate jump or refusal from the same reach and clearance checks. Share launch, landing, wrist compression and impact audio. Keep the existing ledge.

**Check** — Run traverse and descent straight on, diagonally and at the edge. Test both sides of the 2.14-stud limit and Space. Compare IMG_4300.MOV. Watch the forelegs, abdomen, feet and landing sounds.

- [ ] `S122` Recognize climbable faces during approach, check takeoff and landing volume and decline impossible paths.
- [ ] `S108` Look at the landing, judge height and place the front and hind feet.
- [ ] `S182` At a drop, assess reach before descending.
- [ ] `S114` Slow at the edge, look over it and lower the head.
- [ ] `S109` Lower the pelvis, compress the hind legs and add a preparatory wiggle where appropriate.
- [ ] `S110` Lift the chest and drive with the hind legs. Reach only after clearing the vertical face.
- [ ] `S111` Maintain anatomical lengths and land front paws first. Absorb load through wrists and shoulders.
- [ ] `S112` Follow with the rear feet and regain balance. Adapt the timing to height and distance.
- [ ] `S113` Check against IMG_4300.MOV from the side in slow motion.
- [ ] `S115` Test reachable floor with one forepaw, transfer weight and follow with the second.
- [ ] `S116` Support the hips at the top while lowering the torso. Move each hind paw down separately.
- [ ] `S117` Prevent abdomen folding, texture flicker, fur overlap and contact through the edge.
- [ ] `S118` Use a controlled jump for an unreachable drop or explicit Space input. Adapt landing compression to the drop.
- [ ] `S091` Roll through toes and wrists and shorten the last stride before obstacles.
- [ ] `S192` Soft paw impacts by surface, slight claw taps and impact-scaled landing sounds.

## 11 Notice, stalk and pounce

**A repeatable way to play together**

Use a moving point of interest on the existing surface. Reuse the gaze, approach, acceleration and landing systems for tracking, a crouch, a pounce and recovery. Give movement input a clean way out.

**Check** — Track a point, stalk, pounce, turn and recover. Interrupt before takeoff and during flight. Return to ordinary walking without a repeated investigation loop.

- [ ] `S098` Lead with gaze and ear orientation, then head and neck, followed by a shift onto the supporting paws.
- [ ] `S096` Mix in short investigative pauses without trapping the player in a repeated loop.
- [ ] `S169` Hunting with low posture, forward whiskers and deliberate movement.
- [ ] `S163` Playful with wider pupils, lively posture and quick paws.
- [ ] `S157` Bat with a paw, stalk, pounce, hop sideways and arch the back.
- [ ] `S159` Track subtle movement, scratch, chirp at a target and occasionally break into zoomies.
- [ ] `S158` Shake the head or one paw, flick the tail impatiently and snap to alert attention.
- [ ] `S164` Alert with upright ears, raised head and concentrated gaze.

## 12 Relax, respond and ask for attention

**Affection and personality between inputs**

Share a small set of state and priority rules across quiet breathing, looking up, slow blinking, kneading, purring and rubbing. Use test coordinates and the existing surface. Add basic rolls here and reuse them for sleep.

**Check** — Alternate attention, play and quiet rest. Listen to the purr from both sides. Walk away mid-interaction and wait through an idle period to spot repetition.

- [ ] `S170` Prototype energy, sleepiness, comfort and recent exertion.
- [ ] `S171` Model curiosity, alertness, playfulness, grooming motivation, affection and stress.
- [ ] `S173` Calibrate duration, variation and priorities from real observations. Avoid random animation spam.
- [ ] `S025` Change resting tension when he becomes alert.
- [ ] `S167` Affectionate with slow blinks, rubbing, purring and upright tail.
- [ ] `S086` Add alternating kneading movements.
- [ ] `S155` Knead, slow blink, tilt head, sniff ground and investigate an unfamiliar object.
- [ ] `S156` Rub cheeks and body against surfaces. Roll onto the back and from side to side.
- [ ] `S194` Quiet breathing, settling rustles and gently varying continuous purr.

## 13 Build the rest of his daily routine

**Settle, sleep, wake and stretch**

Extend the working one-paw pose to a full tuck, both sides and sleep. Share the support transfer with rolls and stretches. Vary tail, wake and rise poses around the same held-input rule.

**Check** — Compare 27–29, 32 and 39. Interrupt at different points from each side. Ensure the cheek is supported, the wrists unfold and he can finish a stretch into a walk.

- [ ] `S129` Settle the shoulders, redistribute belly volume and wrap the tail around the paws.
- [ ] `S130` Include asymmetric sits, alternate stances and a controlled rise.
- [ ] `S137` Full loaf and partial loaf.
- [ ] `S134` Let white chest fur cover the tucked paws. Relax the tail, lower the head, relax ears and close eyes gradually.
- [ ] `S006` Redistribute the apparent mass as he sits, lies down and rolls.
- [ ] `S162` Sleepy with heavy eyelids, slower movement and lowered head.
- [ ] `S138` Side sleep, curled ball, nose tucked into tail and chin on floor.
- [ ] `S139` Both front paws out, belly-up with relaxed curled paws, and rolling into a new position.
- [ ] `S140` Slow breathing, dream twitches and occasional repositioning.
- [ ] `S178` From sleep, open eyes, raise head, wake and rise.
- [ ] `S141` Wake gradually, stretch, yawn and stand.
- [ ] `S150` Forward stretch with hindquarters raised, rear leg extension and arched-back stretch.
- [ ] `S152` Combine stretches with waking and yawning and step smoothly into a walk.

## 14 Wash, sniff and investigate

**Finish a purposeful routine**

Reuse the seated balance, lick timing and interruption rules. Add reachable washing targets, paw wipes, pauses, sniffing and the feeding crouch. Trigger quiet sounds at contact. Keep food and drink as behavior studies without props or chores.

**Check** — Compare the silhouettes in 30 and 37. Verify the last lick, paw landing and a clean return to movement. Keep unobserved lick timing provisional.

- [ ] `S149` Keep the final stroke and paw landing before transitioning to travel.
- [ ] `S142` Use 30 for a seated flank wash with one hind leg angled out and the tail resting alongside it. Check support under the pelvis. Find clear footage before setting lick timing for this pose.
- [ ] `S144` Reach chest, shoulders, sides, belly, forelegs and hind legs.
- [ ] `S143` Lick each forepaw and wash the corresponding cheek, forehead and behind the ears.
- [ ] `S147` Pause, look around, resume after distraction and finish with a shake or stretch.
- [ ] `S153` Match the feeding crouch in 37 with chest low, haunches high, forepaws gathered under the head and tail tucked around the feet. Check the silhouette without adding props.
- [ ] `S172` Consider hunger and thirst when appropriate. Express state through behavior without imposing a HUD or chores.
- [ ] `S193` Fur brushing, tongue-synchronized grooming, scratching and sniffing.

## 15 Check the complete playable gift

**A stable version for owner review**

Combine the new actions on one build. Sweep body clearance on the floor and beside the ledge. Exercise the lower-memory path, verify audio sources and test every available action pair. Extend the same checks whenever a new action is added.

**Check** — From a clean start, run the preview plus sustained running, climbing, play, affection, sleep and grooming. Test repeated inputs, long idle and available frame rates. Save a verified build, checks and known gaps before detail work. Owner review and publication remain separate decisions.

- [ ] `S119` Sweep head, nose, shoulders, rib cage, pelvis, each limb, full tail, ears and whiskers.
- [ ] `S120` Check self-contact in extreme poses and blended transitions.
- [ ] `S121` Adjust posture beneath low obstacles and validate squeeze clearance.
- [ ] `S076` Develop distance and memory tiers and verify fallback behavior.
- [ ] `S198` Place sources at the correct anatomical positions. Check availability and rights before any eventual release.
- [ ] `S213` Test all action pairs, rapid changes of direction, sustained travel and repeated turns.
- [ ] `S214` Test varied frame rates, graphics settings, memory budgets and devices.
- [ ] `S215` Run an extended idle observation to spot loops and robotic repetition.

## 16 Refine the weight of each step

**Improve the existing rig in motion**

Use the saved walk, jump and seat to tune the neck, scapulae, thigh contraction, belly lag and tail hook together. Probe slopes independently under each foot. If the bone order changes, migrate the solver, captures, decoders, weights and runtime in one change.

**Check** — Watch both profiles, launch, reversal and a lowered head. Rerun geometry and compare the original foot markers at multiple frame rates.

- [ ] `S007` Stabilize the skull over multiple articulating cervical sections.
- [ ] `S010` Slide the scapulae under the coat with each step.
- [ ] `S020` Show the scapula sliding and the thighs contracting on launch and relaxing when unloaded.
- [ ] `S021` Slide skin over muscles. Add joint compression and neck folds when looking down.
- [ ] `S003` Reproduce the primordial pouch, natural asymmetry and gentle belly sway.
- [ ] `S022` Let belly and softer tissue follow turns with a slight delay.
- [ ] `S093` Bring each hind paw near the preceding forepaw placement. Preserve shoulder slide and alternating hips.
- [ ] `S095` Vary successive steps, ease into motion and finish with a balancing step.
- [ ] `S089` Probe each foot separately and adapt the torso to uneven ground and toes to slopes.

## 17 Polish rest and recovery

**Make repeated actions less mechanical**

Use contact pressure for the neck, cheek, wrist and belly folds. Layer smaller breathing and sleep movements on the existing action clock. Vary transitions without delaying control.

**Check** — Compare 27–29, 32, 33–36 and 39. Watch the chin settle, release and lift over multiple breaths. Repeat each exit several times.

- [ ] `S019` Compare 33, 34 and 36. Lower his chin into the white ruff, compress the fur into shallow folds and let those folds ease out as he looks up. Keep the skull clear of the chest.
- [ ] `S023` Flatten soft tissue at the floor, chin and cheek contact points.
- [ ] `S126` Shift weight subtly, flick the tail tip, move and blink the eyes and twitch paws during sleep.
- [ ] `S136` Pose the uneven wrist curl in 27–29 and overlapping forelegs in 32. Settle the chin against the stretched foreleg in 39 without letting toes or muzzle sink into the leg.
- [ ] `S184` Avoid snapping and repeated identical transition sequences.

## 18 Refine paws, pads and claws

**One pass on the moving feet**

Use the existing closed pads to add toe spread, wrist curl and independent claw travel. Treat the unseen pigment boundaries as uncertain. Check toe, claw and floor contact together.

**Check** — Inspect both soles against 14 and both feet under load. Replay the one-paw loaf, kneading, stretch and landing. Remeasure pad drift.

- [ ] `S012` Articulate individual toes, pads and claws.
- [ ] `S083` Sculpt central and toe pads, matching pink and dark patches in photo 14.
- [ ] `S084` Add dewclaws, individually retractable claws and interdigital fur.
- [ ] `S085` Spread toes and compress pads under weight. Curl toes on stretch and fold paws into the loaf.
- [ ] `S151` Stretch one foreleg at a time, spread toes and extend claws.

## 19 Refine close-up materials and anatomy

**Fine ear, nose, eye, mouth and whisker detail**

Use the working gaze and mouth to test third-lid and cornea options, nostril motion, translucent ear edges, individual whiskers and wet surfaces. Tune shared materials in the same bake. Reserve room reflections for approved scenery.

**Check** — Orbit a blink, sniff, yawn, call and landing. Check memory headroom, ear coloring, tip clearance, edge highlights and the resting lip seal. Preserve the working standard view.

- [ ] `S016` Refine eye convergence and upper, lower and third eyelid controls.
- [ ] `S032` Evaluate a curved transparent cornea over a recessed iris within the mesh budget.
- [ ] `S042` Recess nostrils and add fine irregular nose leather and restrained moisture.
- [ ] `S043` Match highlights against the close-ups. Animate sniffing, nostril motion and occasional nose licking.
- [ ] `S050` Correct shell thickness, softened tips, inner folds and the dark outer surface.
- [ ] `S051` Add inner tufts and fine edge hairs. Keep pink coloration entirely inside the ear.
- [ ] `S052` Approximate warm transmitted light at the thin rim and vary ear material separately.
- [ ] `S054` Flatten when frightened or irritated, relax during sleep and respond to running and landing.
- [ ] `S017` Give whisker follicles and shafts separate motion.
- [ ] `S056` Include eyebrow, short cheek and carpal whiskers.
- [ ] `S058` Bend on contact and prevent penetration through nearby surfaces.
- [ ] `S059` Make highlights fine and stable at camera distance.
- [ ] `S080` Differentiate thin warm ear skin and light-catching whiskers.
- [ ] `S079` Differentiate soft wet tongue, ivory teeth, translucent keratin claws and textured pads.

## 20 Refine fur at the closest zoom

**Subtle fiber transitions and material cost**

Use the ordinary coat from 03 as the reference. Compare the pale belly fringe against the shorter foreleg coat in 39. Test alternate maps against startup and memory cost without breaking the lower-memory path.

**Check** — Show the same moving patch from close range and normal zoom with identical lighting. Keep changes that remain stable through motion.

- [ ] `S069` Recreate the fine pale hairs crossing into darker fur along the belly in 39. Compare against the shorter, denser white foreleg fur in the same photo at close range and normal camera distance.
- [ ] `S081` Compare texture resolution, normal, roughness and occlusion maps against memory and frame costs. Preserve the working low-memory path.

## 21 Finish grooming contact

**Tongue contact and small gestures**

Use one contact interval for tongue shape, fur displacement and sound. Add individual toe cleaning, nibbles and scratching after the supporting joints work.

**Check** — Run tongue and inspect the entire contact from both sides. Repeat the interruption checks after a scratch or a nibble.

- [ ] `S148` Verify tongue-to-fur contact, head movement and local fur displacement throughout every lick.
- [ ] `S074` Make the fur follow the underlying skin, compress on contact and part under the tongue.
- [ ] `S145` Clean individual paws, toes and tail. Add short fur nibbles.
- [ ] `S146` Scratch behind the ear with a hind paw.

## 22 Add subtle responses to stress

**Distraction and recovery**

Reuse the attention and gait states for cautious movement, irritation, startle and recovery. Layer fur and tail lift with the ear and pupil cues.

**Check** — Trigger a distraction in motion and at rest. Check that the pose resolves smoothly and never traps the player.

- [ ] `S165` Irritated with a flicking tail, sideways ears and shoulder tension.
- [ ] `S166` Nervous with a low posture and cautious gait.
- [ ] `S168` Frightened with flattened ears, large pupils and raised fur.
- [ ] `S075` Add subtle longer-hair motion and piloerection along the back and tail when startled.

## 23 Finish the sound and viewing options

**Final auditions and optional camera modes**

Integrate suitable recordings from B as available. Reapply the preview volume and repetition checks to every new set. Add optional viewing modes after testing the ordinary camera in every action.

**Check** — Listen from near and far, test repeat calls and quiet moments, and check camera clearance during every posture change. Record any unavailable sources.

- [ ] `S187` Short, long, quiet, demanding, questioning, affectionate and sleepy meows.
- [ ] `S188` Squeaks, chirps, trills, babble and chatter.
- [ ] `S189` Purring, hissing, growling, yawns, grunts and exhalations.
- [ ] `S190` Greeting sounds and silent meows.
- [ ] `S191` Replace the filtered hiss used for a yawn with a genuine, clean cat yawn when available.
- [ ] `S201` Improve close-up face viewing. Explore optional first-person and cinematic observation modes.

## 24 Verify the complete sequence on the same build

**Final regression and handoff**

Repeat the action matrix, device and long idle checks from 15 with the finished details. Repeat the evidence and handoff work from 06. Audit every remaining checkbox including A and B.

**Check** — Run the full test guide on one candidate. Review each action in slow motion at multiple angles. Record gaps honestly, including any missing source or owner decision. No publication is implied.

- [ ] `S210` Inspect each action and transition in slow motion from above, below, both profiles, front and rear.
- [ ] `S212` Check skin, fur, eye and eyelid contact, tongue and mouth contact, tail clearance and floor penetration.

## A Fill gaps in the motion library

**Motion references as needed**

Use the [contact index](references/README.md#contact-index-for-the-baseline) first. Find missing views alongside the action being built. Use 45 for gaze and tail timing first, then fill gaps for movement. Record provenance, timing and usage limits.

**Check** — Record an example or flag the missing evidence per action. A still establishes shape only.

- [ ] `S205` Add suitable research references for slow-motion walks from multiple angles, turns, starts and stops.
- [ ] `S206` Include climbing, careful step-downs, jumps and running.
- [ ] `S207` Include sitting, loafing, sleeping, grooming, yawning and stretching.
- [ ] `S208` Include eating, drinking, sniffing and play. Record provenance and any rights limits.

## B Prepare and audition the voice library

**Owner voice review as available**

Confirm which sounds belong to Stripes and whether clean takes can be used. Keep the private soundtrack separate. Continue preview work with existing clips while waiting.

**Check** — Log source, permission and speaker confidence. Never attribute the human imitations in clip 45 to Stripes. Carry clean samples to 23.

- [ ] `S185` Review clip 45 around 16.7–17.6 and 20.1–20.9 s with the owner. Separate possible raspy calls from the nearby human imitations before attributing a sound to Stripes. Use the timing only and keep the private track outside the game.
- [ ] `S186` Seek recordings of Stripes himself with owner consent. The proposed library size of 40–60 clean variations is a target, subject to quality and availability.
