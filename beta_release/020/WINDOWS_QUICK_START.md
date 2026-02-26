# Windows Quick Start (Beta 020)

This guide is for `showcase_light/beta_release/020`.

## 1. Prerequisites
- Windows 10/11
- Python 3.11+ (3.12 recommended)

Check version in PowerShell:

```powershell
python --version
```

## 2. Setup
From `showcase_light/beta_release/020`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Run

```powershell
python main.py
```

## 4. Optional build (PyInstaller)

```powershell
pyinstaller pyinstaller_showcase.spec
```

Build output is usually under `dist/`.

## 5. Data and exports
- DB file: `data\showcase_data.db`
- Export root: `exports\`
- Story outputs:
  - `exports\<domain>\<story-title>\story_bundle.json`
  - `exports\<domain>\<story-title>\story_book.md`

## 6. Notes
- Original media files are not modified/deleted by default.
- Story folder naming currently uses story title.
- If two stories in one domain have exactly the same title, export output can overwrite in the same folder.

## 7. Troubleshooting
- If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

- If a dependency fails to install, update pip:

```powershell
python -m pip install --upgrade pip
```
