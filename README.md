# Stripes

[![Product roadmap for Stripes. An Unreal build is playable and stage 03, likeness and fur, is in progress. Sound is next. Movement and behavior have first versions, and refinement and verification run through stage 24.](docs/roadmap.svg)](ROADMAP.md)

**[Full roadmap · 216 tasks](ROADMAP.md)** · [Stage 03 · Likeness and fur](ROADMAP.md#03-make-stripes-look-real-in-motion) · [Preview requirements](ROADMAP.md#first-private-preview)

## Stripes in the game

Stripes is a real cat, and this project recreates him. He runs in Unreal 5.9 on a plain test floor: you can walk him around, or leave him alone and he looks after himself. Everything below was drawn by the game itself.

| His face | Three-quarter |
|---|---|
| ![Stripes from the front](docs/game/face.jpg) | ![Stripes from three-quarter](docs/game/side.jpg) |

| Walking | Washing |
|---|---|
| ![Stripes walking](docs/game/walk.jpg) | ![Stripes washing](docs/game/wash.jpg) |

| Loafing | With his toy |
|---|---|
| ![Stripes in a loaf](docs/game/loaf.jpg) | ![Stripes on his back with his toy](docs/game/toy.jpg) |

| Asleep on the rocking chair |
|---|
| ![Stripes curled up asleep on a blue rocking chair](docs/game/nap.jpg) |

The walking, washing and toy pictures are older than his darker coat.

[Watch him walk](docs/game/walk.mp4) · [Controls](docs/play.md)

### Where things stand

| Part | Now |
|---|---|
| Face and coat | A head measured from his photos, with moving eyes, lids, jaw and tongue, and a coat of real hair strands. Still being matched to him |
| Moving | Walks, trots, runs, jumps, climbs, sits, lies down, loafs, naps, washes, stretches and rolls. The walk and the play are the most finished; the run, leap and stretch were loosened, then calmed, and await review |
| Behaving | Finishes what he is doing first, looks around, reacts to a poke or a stroke, and goes back to his toy by himself |
| Sound | Not started |
| Scenery | A scratching post and a blue rocking chair, the only pieces the owner has approved. [Credits](art/props/README.md) |

Nothing here is final until the owner says so.

## Where to start

- Build the game with `unreal/build.sh` and play with `unreal/play.sh`. See [the controls, film and test commands](docs/play.md).
- His movement comes from [art/motion](art/motion/), written to [the rules of how he moves](docs/mannerisms.md) and [the clip format](docs/motion-contract.md). His head and coat come from [art/stripes](art/stripes/).
- See the [handoff](HANDOFF.md), [testing notes](docs/TESTING.md) and [216-task roadmap](ROADMAP.md). The earlier Blender portraits are in the [portrait guide](docs/portrait/README.md).

## Branches

`main` holds the playable Unreal project, his movement and the Blender source. [codex/roblox](https://github.com/maxthorson/stripes/tree/codex/roblox) holds the playable Studio place, Luau source, generators, assets, tests and historical comparisons. Its unfinished coat changes are separate from the saved place.

Keep the repository private. The [reference library](references/README.md) includes three additional face portraits on main. Keep personal photos, video, audio and comparison sheets out of game files, public demos and external services. Scenery still requires owner approval.
