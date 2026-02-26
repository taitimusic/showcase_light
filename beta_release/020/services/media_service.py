import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from services.base_service import BaseService
from utils.media_processor import MediaProcessor

SQLITE_BLOB_LIMIT_BYTES = 1_000_000_000


@dataclass(slots=True)
class MediaImportResult:
    status: str
    file_path: str
    media_id: int | None = None
    message: str | None = None


class MediaService(BaseService):
    def __init__(self, media_repo, blob_repo, context):
        super().__init__(media_repo, context)
        self.blob_repo = blob_repo
        self.processor = MediaProcessor()

    def register_media(self, file_path: str, name: str, media_type: str | None = None) -> object:
        result = self.import_media_file(
            file_path=file_path,
            name=name,
            media_type=media_type,
            skip_duplicates=False,
        )
        if result.status != "imported" or result.media_id is None:
            raise ValueError(result.message or "Failed to register media")
        media = self.repository.get_by_id(result.media_id)
        if not media:
            raise ValueError("Media registration completed but the row was not found.")
        return media

    def import_media_file(
        self,
        file_path: str,
        name: str | None = None,
        media_type: str | None = None,
        skip_duplicates: bool = True,
    ) -> MediaImportResult:
        site_id = self.context.current_site_id
        if site_id is None:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message="No site selected",
            )

        path = Path(file_path)
        if not path.exists():
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message="File not found",
            )
        if not path.is_file():
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message="Only files can be imported",
            )

        try:
            file_size = path.stat().st_size
        except OSError as exc:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message=f"Cannot read file information: {exc}",
            )
        if file_size > SQLITE_BLOB_LIMIT_BYTES:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message="File exceeds SQLite BLOB size limit (~1GB)",
            )

        final_name = (name or path.stem).strip() or path.stem

        try:
            with path.open("rb") as handle:
                file_data = handle.read()
        except (OSError, MemoryError) as exc:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message=f"Cannot read file data: {exc}",
            )

        checksum = hashlib.sha256(file_data).hexdigest()
        if skip_duplicates and self.blob_repo.has_checksum_for_site(checksum, site_id):
            return MediaImportResult(
                status="duplicate",
                file_path=file_path,
                message="A file with the same content already exists in this domain",
            )

        try:
            media = self._create_media_with_blob(
                site_id=site_id,
                file_path=path,
                name=final_name,
                media_type=media_type,
                file_data=file_data,
                checksum=checksum,
            )
        except (OSError, MemoryError) as exc:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message=f"Failed to process media file: {exc}",
            )
        except Exception as exc:
            return MediaImportResult(
                status="failed",
                file_path=file_path,
                message=f"Failed to store media in database: {exc}",
            )

        return MediaImportResult(
            status="imported",
            file_path=file_path,
            media_id=media.id,
        )

    def _create_media_with_blob(
        self,
        site_id: int,
        file_path: Path,
        name: str,
        media_type: str | None,
        file_data: bytes,
        checksum: str,
    ) -> object:
        from models.media import Media, MediaBlob

        file_info = self.processor.get_file_info(str(file_path))
        detected_type = file_info["media_type"]
        final_type = media_type or detected_type

        metadata = {}
        if final_type == "image":
            metadata = self.processor.get_image_metadata(str(file_path))
        elif final_type == "video":
            metadata = self.processor.get_video_metadata(str(file_path))
        elif final_type in ("music", "voice"):
            metadata = self.processor.get_audio_metadata(str(file_path))

        thumbnail_data = self.processor.generate_thumbnail_bytes(str(file_path), final_type)

        media = Media(
            site_id=site_id,
            name=name,
            urn=file_path.stem.lower().replace(" ", "_"),
            media_type=final_type,
            original_filename=file_path.name,
            file_extension=file_path.suffix,
            file_size=len(file_data),
            mime_type=file_info["mime_type"],
            metadata_json=json.dumps(metadata),
        )
        blob = MediaBlob(
            file_data=file_data,
            thumbnail_data=thumbnail_data,
            checksum=checksum,
        )

        with self.repository.session_factory() as session:
            try:
                session.add(media)
                session.flush()
                blob.media_id = media.id
                session.add(blob)
                session.commit()
                session.refresh(media)
                return media
            except Exception:
                session.rollback()
                raise

    def export_file(self, media_id: int, output_dir: str | Path) -> str:
        from models.media import MediaBlob

        media = self.repository.get_by_id(media_id)
        if not media:
            raise ValueError(f"Media not found: {media_id}")
        blob = self.blob_repo.get_by_media_id(media_id)
        if not blob or not blob.file_data:
            raise ValueError(f"No media data for: {media_id}")

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        filename = media.original_filename or f"media_{media.id}{media.file_extension or ''}"
        file_path = output_path / filename
        with file_path.open("wb") as handle:
            handle.write(blob.file_data)
        return str(file_path)

    def export_media_files(self, output_dir: str | Path) -> list[str]:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        exported = []
        for media in self.get_all():
            type_dir = output_path / (media.media_type or "other")
            exported.append(self.export_file(media.id, type_dir))
        return exported

    def get_thumbnail_bytes(self, media_id: int) -> bytes | None:
        blob = self.blob_repo.get_by_media_id(media_id)
        if not blob:
            return None
        return blob.thumbnail_data

    def delete_media(self, media_id: int) -> None:
        media = self.repository.get_by_id(media_id)
        if not media:
            return
        blob = self.blob_repo.get_by_media_id(media_id)
        if blob:
            self.blob_repo.delete(blob)
        self.repository.delete(media)
