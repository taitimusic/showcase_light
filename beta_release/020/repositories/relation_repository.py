from sqlalchemy import select

from models.relation import Relation
from repositories.base_repository import BaseRepository


class RelationRepository(BaseRepository):
    def __init__(self, session_factory):
        super().__init__(session_factory, Relation)

    def get_by_source(self, source_type: str, source_id: int) -> list[Relation]:
        with self.session_factory() as session:
            stmt = select(Relation).where(
                Relation.source_type == source_type,
                Relation.source_id == source_id,
            )
            return list(session.scalars(stmt))

    def get_by_target(self, target_type: str, target_id: int) -> list[Relation]:
        with self.session_factory() as session:
            stmt = select(Relation).where(
                Relation.target_type == target_type,
                Relation.target_id == target_id,
            )
            return list(session.scalars(stmt))

    def get_by_link(
        self,
        source_type: str,
        source_id: int,
        target_type: str,
        target_id: int,
        relation_type: str,
    ) -> Relation | None:
        with self.session_factory() as session:
            stmt = select(Relation).where(
                Relation.source_type == source_type,
                Relation.source_id == source_id,
                Relation.target_type == target_type,
                Relation.target_id == target_id,
                Relation.relation_type == relation_type,
            )
            return session.scalars(stmt).first()
