from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text

from models.base import Base


class Site(Base):
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    domain = Column(String(200), nullable=False, unique=True)
    subtitle = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def display_label(self) -> str:
        return f"{self.name} ({self.domain})"
