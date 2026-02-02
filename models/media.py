from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String, Text

from models.base import Base


class Media(Base):
    __tablename__ = "media"

    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False)
    name = Column(String(200), nullable=False)
    urn = Column(String(200), nullable=True)
    media_type = Column(String(50), nullable=False)
    original_filename = Column(String(255), nullable=True)
    file_extension = Column(String(50), nullable=True)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(120), nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MediaBlob(Base):
    __tablename__ = "media_blobs"

    id = Column(Integer, primary_key=True)
    media_id = Column(Integer, ForeignKey("media.id"), nullable=False, unique=True)
    file_data = Column(LargeBinary, nullable=True)
    thumbnail_data = Column(LargeBinary, nullable=True)
    checksum = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
