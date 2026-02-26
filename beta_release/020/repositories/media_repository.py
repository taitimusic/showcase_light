from repositories.base_repository import BaseRepository
from models.media import Media


class MediaRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Media)
