from sqlalchemy import select

from models.story import Verse
from repositories.base_repository import BaseRepository


class VerseRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Verse)

    def get_by_chapter_id(self, chapter_id: int) -> list[Verse]:
        with self.session_factory() as session:
            stmt = select(Verse).where(Verse.chapter_id == chapter_id).order_by(Verse.order_index)
            return list(session.scalars(stmt))
