# Release Notes - Showcase Light Beta 1

- Release: `v0.2.0-beta.1`
- Package: `showcase_light/beta_release/020`
- Date: 2026-02-26
- Type: Pre-release (Beta)

## Highlights
- Story tab:
  - `ストーリー追加` is now always visible in the Story tab.
- Story export structure:
  - Export is organized by story folder:
    - `exports/<domain>/<story-title>/`
- Story text outputs:
  - Each story folder now exports only:
    - `story_bundle.json`
    - `story_book.md`
- Legacy cleanup on export:
  - Root-level legacy story files are removed automatically when exporting.

## Behavior notes
- Current story folder naming uses story title.
- If multiple stories share the same title in one domain, output may overwrite in the same story folder.

## Compatibility / migration notes
- Export consumers that depended on per-story `*_list.dat` files need to switch to:
  - `story_bundle.json` for structured machine-readable story data
  - `story_book.md` for human-readable narrative

## Known limitations
- Story-to-character direct linkage for per-story `chara` export is not implemented yet.
- Beta quality: further schema/output refinements may occur before stable `v1.0.0`.

## Recommended next steps for users
1. Back up your current `data/` before large edits.
2. Run one export and verify downstream tools use `story_bundle.json` / `story_book.md`.
3. Report issues with reproduction steps and sample domain/story names.
