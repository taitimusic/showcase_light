from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DB_PATH, get_db_path

Base = declarative_base()
engine = create_engine(f"sqlite:///{DB_PATH}", future=True)
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False, future=True)


def init_db() -> None:
    Base.metadata.create_all(engine)


def init_db_at(path) -> None:
    temp_engine = create_engine(f"sqlite:///{path}", future=True)
    Base.metadata.create_all(temp_engine)
