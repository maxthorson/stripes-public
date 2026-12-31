# Working on Stripes

Read [HANDOFF.md](HANDOFF.md), [ROADMAP.md](ROADMAP.md), the [reference index](references/README.md) and [README.md](README.md) before continuing. The cat's name is Stripes. Realism, his individual likeness and believable action completion have priority over instant input response.

- No scenery or world building until the owner explicitly approves it. Preserve the existing minimal test floor and ledge. Approved on 26 December 2026, and nothing more: a scratching post and a blue rocking chair with wooden accents.
- Keep the repository private. References may contain personal information. Keep the supplied photos and videos out of game files, external services and public demos. Publishing the Roblox place needs separate permission.
- On main, use the Blender source under `art/stripes/` and the project under `unreal/`. Start with [the portrait guide](docs/portrait/README.md). The Roblox instructions below apply on `codex/roblox`.
- The current Roblox game on that branch is `build/Meow Astra.rbxlx`. Previous versions in `build/iterations/` are historical only. If several Studio sessions are open, identify the correct file before making any changes.
- Edit the authoritative Luau in `src/` or the generators in `tools/`. Test new builds with `python3 tools/build.py LocalTest`. Preserve unsaved Studio edits. Reconcile any Studio source changes back to disk before rebuilding.
- Run the relevant checks in [docs/TESTING.md](docs/TESTING.md), record what you actually observed, and update the handoff and roadmap. Distinguish untested ideas, sampled checks and owner approval.
- On the original Mac, keep this project in its existing project directory. Place new projects in their own folders under ~/Projects, outside synced Desktop and Documents folders.
