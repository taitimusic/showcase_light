from repositories.base_repository import BaseRepository
from models.site import Site


class SiteRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Site)
