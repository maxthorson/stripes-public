# Stripes · Resting study

[Watch the 2.5 second Blender loop](Rest.mp4) · [Open Loaf.blend](../../art/stripes/Loaf.blend) · [Edit the face](../../art/stripes/Stripes.blend) · [Unreal 5.9 project](../../unreal/MeowAstra/MeowAstra.uproject)

## Slow blink

[Blender close-up](Blink.mp4) · [Unreal close-up](UnrealBlink.mp4) · [Resting camera comparison](anglebed.png)

| Half closed | Closed | Closed from the side |
|---|---|---|
| ![Half closed](anglehalf.png) | ![Closed](angleblink.png) | ![Closed at 32 degrees](angleblink32.png) |

In Stripes.blend, Sleepy sets the resting expression and Blink closes both eyes. A correction removes the resting offset as the lids meet. Frames 31–39 close the lids, 39–41 hold, and 41–54 reopen more slowly. Each lid follows the eye surface and the nearby hairs travel with it. The blink repeats every 2.5 seconds for inspection. Natural variation, gaze and pupil reactions are still open.

## Resting study

![Resting study](loaf.png)

The pose follows reference 18. One white paw reaches forward, the other tucks under the chest, and the ringed tail rests against a broad haunch. Check the [low angle](low.png) and [rear](rear.png). The concealed paw, repetitive side bands and the junction between the ruff and shoulder need work. Weight and markings still need comparisons while standing and curled.

Keep the two Blender files together. Loaf links the portrait by relative path. Play frames 1–60 at 24 fps. The inhale peaks at 22, the tail tip curls at 40 and the head turns slightly. Frame 61 repeats the initial pose. The small MP4 samples every other frame and uses fewer render samples. For individual strands use the full stills. In Stripes.blend, the Sleepy key on Stripes controls the eyelid edges and fur together. The right whisker pad has a brown patch on the viewer’s left. Keep the freckle above the pink nose, dark nostril rim, shaded lower lip and irregular blaze distinct.

| Blender Cycles | | |
|---|---|---|
| [Alert](anglealert.png) | [Relaxed](angle0.png) | [Profile](angle90.png) |
| ![Alert](anglealert.png) | ![Relaxed](angle0.png) | ![Profile](angle90.png) |

Compare [one quarter](angle-22.png), [the other](angle32.png) and [the alternate alert view](anglematch.png). The lower crown, softer eyelids, rounder cheeks and shorter gap between nose and mouth use one sculpt across these views. The throat now blends into a closed oval bib. The previous neck extended through the bottom of the sculpt grid, leaving a straight edge.

The resting photos show a dark patch just below the lip and a much fainter fold where the cheeks meet the white chest. Both sides of the mouth now slope down from the center. The sculpt, pigment and hair length follow that same line. The whisker pads project about 6 mm beyond the cheeks at 24 mm below eye level, down from 11 mm. Both corners drop about 4 mm at 12 mm from center. Check the lip and fold separately in references 46–48.

The head coat now has a median strand length of 6.2 mm and a 95th percentile of 10.6 mm, down from 10.5 and 22.2 mm. The body median is 10.8 mm, down from 16.7 mm. Shorter strands, more roots and softer transmitted light help the cheeks read as one continuous surface. Unreal uses a subset of those hairs as ribbons.

### Eye and forehead fit

The skull, eyelid rims and blink use the same opening curves in `art/stripes/eyes.py`. The brow now flows into the upper cheeks with a softer transition. The white blaze, mouth corners and whisker follicles have less contrast. The downturned mouth and nose depth are unchanged.

| Portrait measurement | Previous | Current |
|---|---:|---:|
| Distance between eye centers | 42.0 mm | 43.6 mm |
| Width of each opening | 20.2 mm | 18.9 mm |
| Resting gap between lids at center | 11.0 mm | 10.0 mm |
| Crown above eye level at midline | 36.50 mm | 34.75 mm |

### Shape measurements

These are dimensions of the bare model in its local coordinates. They exclude hairs and the tail. The body extends from the forepaw to the rump. The portrait measurements precede its 1.08 scale in the resting scene.

| Cross section | Previous | Current |
|---|---:|---:|
| Cheeks, 10 mm below eye level | 108 mm | 118 mm |
| Lower bib, 80 mm below eye level | 121 mm | 69 mm |
| Widest part of body | 198 mm | 229 mm |
| Body height | 164 mm | 178 mm |
| Body length | 426 mm | 431 mm |

The chest widens into the belly and haunches. At 80, 160, 215 and 275 mm along the body, widths are approximately 188, 226, 228 and 204 mm. The shoulders and rear taper away from the widest part. These proportions describe the resting model only.

## Unreal

The Loaf map opens by default. [Watch the recorded Unreal loop](UnrealRest.mp4). Compare [the body](UnrealLoaf.png) and [the separate portrait](Unreal.png). The head starts from the relaxed expression. UV1 stores local Y and Z travel in centimeters for the head, rim and hair materials. They transform it with the actor and approximate the Blender timing in the shader. The body materials use two extra UV channels for breathing and a delayed tail-tip curl on the underlying mesh and tapered hairs. The movement is specific to this resting pose and its original orientation. Its timing approximates the Blender animation. The head turn is still Blender-only. The current map has no character controls or synchronized meow.

The eyes have narrower pupils, lighter olive irises and a broader reflection. The ribbon material uses the skin normal on both sides of each face hair. Each root inherits a portion of the shading sampled from the underlying sculpt with 40 rays and a 15 mm range. This is fixed shading for the resting preview. Check the jaw and eye sockets again when the face moves further.

The separate head, body and whisker groom assets need orientation, scale, binding, strand shading and performance tests. The visible mesh hairs keep a rougher silhouette than the Blender curves. Check the eyelashes and lid rims at close range. Avoid introducing scenery or embedding reference photos.

## Private comparison

Open `build/ue/Compare.html` on the original Mac. Use the tabs for two alert angles, two resting angles, Unreal and the photo pair. Set the slider to either end and hide markers to inspect the original layers. Circles mark the fixed reference, diamonds mark the transformed layer. In each view two hand-picked eye centers determine rotation, scale and translation. There is no independent horizontal or vertical stretching. Eye alignment is guaranteed by construction.

| Second layer vs fixed photo | Eye spacing in reference pixels | Crown | Nose tip | Mouth | Chin |
|---|---:|---:|---:|---:|---:|
| Alert Blender vs 48 | 172 | 1 lower | 5 higher | 7 higher | 17 higher |
| Alternate Blender vs 48 | 172 | 4 lower | 4 higher | 7 higher | 15 higher |
| Resting Blender vs 38 | 162 | 26 lower | 21 higher | 17 higher | 16 higher |
| Alternate resting vs 38 | 162 | 13 higher | 13 higher | 15 higher | 26 higher |
| Unreal vs 48 | 172 | 52 lower | 9 higher | 7 higher | 3 lower |
| Photo 38 vs 48 | 172 | 24 lower | 8 lower | 9 lower | 21 lower |

Positions are hand estimates in each reference frame. Photo 38 was scaled to 1600 pixels wide before taking a face crop. The chin marker estimates a shallow fold and is especially uncertain. The alternate alert camera moves 42 mm sideways. Eye alignment changes the overlay scale when the spacing changes. The sheet now reports eye spacing as a share of the distance between the cheek markers. In the alert view it is about 37.1% on the model and 36.3% in the photo. Head rotation and fur affect this estimate. The crown is closer in both alert overlays. Their nose and mouth markers now land slightly higher despite the unchanged nose depth and mouth position. Check camera pitch and compare the same unscaled views before moving the muzzle again. The Unreal portrait uses a different camera and the resting expression.

Regenerate these private sheets only with the same 589 × 1280 portrait and matching renders. With Node and sharp available, run `node art/stripes/compare.cjs`. Update the hand-picked points whenever images change. The HTML, SVG and PNG sheets include private imagery and belong only in the ignored build folder. Keep them outside Unreal Content and Git. The public-facing game must never use the supplied photos.

## Local test and rebuild

From the repository root on this Mac, `unreal/capture.sh` runs a short Metal test, saves a PNG under `unreal/MeowAstra/Saved/Screenshots/MacEditor` and exits. Use `unreal/editor.sh` for the editor. The launcher selects Xcode-beta for that process if needed. It assumes Epic’s UE_5.9 installation under /Users/Shared/Epic Games unless UE_ROOT is set. The Metal toolchain is installed. Use short runs until memory use is investigated.

The packaged source files can be opened directly. To regenerate from the scripts, use a clean working copy with Blender 5.3.1, clang++, the UE 5.9 Mac Alembic and Imath libraries and a Python environment at .venv. This run used NumPy 2.5.5, SciPy 1.18.1, trimesh 5.2.5 and scikit-image 0.26.0.

1. Run `art/stripes/build.sh`. It writes to build/ue. Check the new renders before promoting both blend files together and copying the PNGs. Run `art/stripes/preview.sh` and `art/stripes/preview.sh Blink` with FFmpeg for the body and portrait clips in build/ue. The exporter produces centimeter geometry, per-point strand widths and linear pigment. Linear Alembic curves avoid a knot-count error found with Blender’s default export.
2. For a clean Unreal import use a disposable project copy with an empty Content/Study folder. Run `unreal/editor.sh --import` and `unreal/editor.sh --groom`. Existing assets are reused. Back up hand-edited assets before any regeneration.
3. Run `unreal/capture.sh Loaf` and `unreal/capture.sh Portrait`. For a sequence, run `unreal/capture.sh Blink` for Portrait or `unreal/capture.sh Motion` for Loaf and inspect the new MovieFrame PNGs at 24 fps. Use frames 61–120 of the five-second recording for one cycle after the fur settles. Inspect the newest screenshot for pigment, pupil shape, whiskers and silhouette. Keep comparisons with real photos outside the project’s game content.

## Observed

- Blender reopened 606,876 head curves, 728,231 body curves and 42 whiskers via Alembic. Both FBX files passed scale, ribbon count and vertex color checks. The body motion channels survived reimport. The source head has 124,009 vertices and the body has 110,589. The saved studies contain no photo textures.
- Blender sampled frames 1, 22, 40 and 61 after reopening the relative link. Maximum inhale travel was 3.61 mm on skin and hair roots, with the contact area stationary. The tip reached 12.40 mm. The final sample returned to rest. These checks cover the resting loop only.
- The face FBX import finished with no errors and two warnings about nearly zero tangents and binormals. The groom import was clean. The existing two-sided hair material loaded in both maps. A first capture had bright flecks on his cheeks from back-facing ribbons. Correcting their shading removed the visible patches in the repeat capture. After FBX reimport the 95th percentile deviation from the nearest skin normal was 1.69° across sampled face hairs. The capture script now sets synchronous shader compilation for that process. A previous longer run exhausted Metal memory. The short captures do not establish sustained stability.
- The 1200 × 800 Unreal movie uses frames 61–120 of a fixed-step test. In 64-pixel image patches relative to frame 61, the shoulder near (483, 237) moved about 5 pixels up at 91, and the tail near (752, 598) shifted roughly 19 pixels left at 109. The nose and planted paw showed zero whole-pixel shift in both samples. These are approximate image measurements. The encoded frame rate does not measure interactive performance.
- Blender verified both eyes at frames 31, 35, 40, 47, 54 and 61. All 102 paired vertices per rim met within 0.0001 mm at frame 40. The eyes and nose stayed fixed. Lid and hair travel survived FBX reimport. The linked head closed in Loaf as well. The final Unreal portrait showed the eyes open at capture frame 61, closed at 100 and open at 120. No exposed iris was visible at full closure in the sampled front and 32° Blender renders. Other angles still need review.
- The six private sheets passed eye registration and simulated slider, preset and marker tests. All 48 reference checksums passed. The 216 roadmap tasks remain open or checked as before. No Roblox rebuild, publishing or owner sign-off.
