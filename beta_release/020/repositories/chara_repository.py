from repositories.base_repository import BaseRepository
from models.chara import Chara


class CharaRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Chara)
