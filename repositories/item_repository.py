from repositories.base_repository import BaseRepository
from models.item import Item


class ItemRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Item)
