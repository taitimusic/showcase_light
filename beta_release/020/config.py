from pathlib import Path

APP_NAME = "Showcase"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "exports"
DEFAULT_DB_NAME = "showcase_data.db"
CURRENT_DB_FILE = DATA_DIR / "current_db.txt"

DATA_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def get_db_name() -> str:
    if CURRENT_DB_FILE.exists():
        value = CURRENT_DB_FILE.read_text(encoding="utf-8").strip()
        if value:
            return value
    return DEFAULT_DB_NAME


def get_db_path() -> Path:
    return DATA_DIR / get_db_name()


DB_PATH = get_db_path()
