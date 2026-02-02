from typing import Iterable, Optional, Type

from sqlalchemy import or_, select
from sqlalchemy.orm import Session


class BaseRepository:
    def __init__(self, session_factory, model: Type):
        self.session_factory = session_factory
        self.model = model

    def _apply_site_filter(self, query, site_id: Optional[int]):
        if site_id is None:
            return query
        if hasattr(self.model, "site_id"):
            return query.where(self.model.site_id == site_id)
        return query

    def get_all(self, site_id: Optional[int] = None) -> list:
        with self.session_factory() as session:
            stmt = select(self.model)
            stmt = self._apply_site_filter(stmt, site_id)
            return list(session.scalars(stmt))

    def get_by_id(self, model_id: int) -> Optional[object]:
        with self.session_factory() as session:
            return session.get(self.model, model_id)

    def get_by_ids(self, ids: Iterable[int]) -> list:
        if not ids:
            return []
        with self.session_factory() as session:
            stmt = select(self.model).where(self.model.id.in_(list(ids)))
            return list(session.scalars(stmt))

    def create(self, obj: object) -> object:
        with self.session_factory() as session:
            session.add(obj)
            session.commit()
            session.refresh(obj)
            return obj

    def update(self, obj: object) -> object:
        with self.session_factory() as session:
            merged = session.merge(obj)
            session.commit()
            return merged

    def delete(self, obj: object) -> None:
        with self.session_factory() as session:
            merged = session.merge(obj)
            session.delete(merged)
            session.commit()

    def search(self, keyword: str, site_id: Optional[int] = None) -> list:
        if not keyword:
            return []
        with self.session_factory() as session:
            stmt = select(self.model)
            stmt = self._apply_site_filter(stmt, site_id)
            conditions = []
            for column in self.model.__table__.columns:
                try:
                    python_type = column.type.python_type
                except Exception:
                    continue
                if python_type is str:
                    conditions.append(column.ilike(f"%{keyword}%"))
            if conditions:
                stmt = stmt.where(or_(*conditions))
            return list(session.scalars(stmt))
