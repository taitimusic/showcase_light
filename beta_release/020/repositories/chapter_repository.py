from sqlalchemy import select

from models.story import Chapter
from repositories.base_repository import BaseRepository


class ChapterRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Chapter)

    def get_by_episode_id(self, episode_id: int) -> list[Chapter]:
        with self.session_factory() as session:
            stmt = select(Chapter).where(Chapter.episode_id == episode_id).order_by(Chapter.order_index)
            return list(session.scalars(stmt))
