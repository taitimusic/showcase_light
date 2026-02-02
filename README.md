# Showcase Light (Alpha)

Showcase Light is a local desktop content manager for creators.
This is an **alpha** OSS release: features are incomplete, behaviors may change,
and compatibility is best-effort.

Copyright (C) 2026 taiti

## Status (Alpha)
- Versioning: 0.x (alpha)
- Breaking changes may occur without notice
- Support: best-effort

## What it does (current)
- Domain / story / character / media / item management
- Local SQLite storage
- Media thumbnails (images) and basic media metadata display
- Export selected media to files

## What it does NOT do (yet)
- Robust migration / backup workflow for DB changes
- Advanced scanning / ingestion pipelines
- Safe file reorganization (move/rename) — intentionally not supported

## Safety policy
- **Original files are not modified or deleted by default.**
- Media is stored as BLOBs in SQLite; export writes copies to disk.

## Data locations
This build stores data inside the application folder:
- DB: `showcase_light/data/showcase_data.db`
- Exports: `showcase_light/exports/`

(These locations may change in a future release.)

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

## License
GPL-3.0-only. See `LICENSE`.
