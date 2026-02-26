# Showcase Light (Beta)

Showcase Light is a local desktop content manager for creators.
This is a **beta** OSS release: core flows are usable, but behavior and output formats may still change before stable 1.0.

Copyright (C) 2026 taiti

## Status (Beta)
- Versioning: `v0.2.0-beta.1`
- Release level: beta
- Breaking changes are still possible before 1.0
- Support: best-effort

## What it does (current)
- Domain / story / character / media / item management
- Story hierarchy editing (`story > episode > chapter > verse`)
- Search and cross-tab navigation
- Local SQLite storage
- Media metadata and linked media export
- Story-scoped export under `exports/<domain>/<story-title>/`

## Story export format (beta)
- Each story folder outputs:
  - `story_bundle.json`
  - `story_book.md`
- Legacy root-level story files are cleaned on export:
  - `story_list.dat`, `episode_list.dat`, `chapter_list.dat`, `verse_list.dat`
  - `story_bundle.json`, `story_book.md`

## What it does NOT do (yet)
- Story-to-character direct linking in export structure
- Robust migration tooling for all schema changes
- Safe file reorganization (move/rename) — intentionally not supported

## Safety policy
- **Original files are not modified or deleted by default.**
- Media is stored as BLOBs in SQLite; export writes copies to disk.

## Data locations
This build stores data inside the application folder:
- DB: `showcase_light/beta_release/020/data/showcase_data.db`
- Exports: `showcase_light/beta_release/020/exports/`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Build (optional)

```bash
pyinstaller pyinstaller_showcase.spec
```

## Release docs
- `RELEASE_NOTES_beta_020.md`
- `WINDOWS_QUICK_START.md`

## License
GPL-3.0-only. See `LICENSE`.
