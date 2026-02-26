from repositories.base_repository import BaseRepository
from models.story import Story


class StoryRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Story)
