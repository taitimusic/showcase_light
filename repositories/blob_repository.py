from sqlalchemy import select

from models.media import MediaBlob
from repositories.base_repository import BaseRepository


class BlobRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, MediaBlob)

    def get_by_media_id(self, media_id: int) -> MediaBlob | None:
        with self.session_factory() as session:
            stmt = select(MediaBlob).where(MediaBlob.media_id == media_id)
            return session.scalars(stmt).first()
