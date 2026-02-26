from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Text, String
from sqlalchemy.orm import relationship

from models.base import Base


class Chara(Base):
    __tablename__ = "charas"

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    details = relationship("CharaDetail", back_populates="chara", uselist=False)


class CharaDetail(Base):
    __tablename__ = "chara_details"

    id = Column(Integer, primary_key=True)
    chara_id = Column(Integer, ForeignKey("charas.id"), nullable=False, unique=True)
    personality = Column(Text, nullable=True)
    appearance = Column(Text, nullable=True)
    background = Column(Text, nullable=True)
    relationships = Column(Text, nullable=True)

    chara = relationship("Chara", back_populates="details")
