from sqlalchemy import select

from models.media import Media, MediaBlob
from repositories.base_repository import BaseRepository


class BlobRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, MediaBlob)

    def get_by_media_id(self, media_id: int) -> MediaBlob | None:
        with self.session_factory() as session:
            stmt = select(MediaBlob).where(MediaBlob.media_id == media_id)
            return session.scalars(stmt).first()

    def has_checksum_for_site(self, checksum: str, site_id: int) -> bool:
        if not checksum:
            return False
        with self.session_factory() as session:
            stmt = (
                select(MediaBlob.id)
                .join(Media, MediaBlob.media_id == Media.id)
                .where(MediaBlob.checksum == checksum, Media.site_id == site_id)
                .limit(1)
            )
            return session.execute(stmt).first() is not None
