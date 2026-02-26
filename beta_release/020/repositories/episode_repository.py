from sqlalchemy import select

from models.story import Episode
from repositories.base_repository import BaseRepository


class EpisodeRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Episode)

    def get_by_story_id(self, story_id: int) -> list[Episode]:
        with self.session_factory() as session:
            stmt = select(Episode).where(Episode.story_id == story_id).order_by(Episode.order_index)
            return list(session.scalars(stmt))
