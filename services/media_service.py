import hashlib
import json
from pathlib import Path

from services.base_service import BaseService
from utils.media_processor import MediaProcessor


class MediaService(BaseService):
    def __init__(self, media_repo, blob_repo, context):
        super().__init__(media_repo, context)
        self.blob_repo = blob_repo
        self.processor = MediaProcessor()

    def register_media(self, file_path: str, name: str, media_type: str | None = None) -> object:
        from models.media import Media, MediaBlob

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")

        with open(file_path, "rb") as handle:
            file_data = handle.read()

        file_info = self.processor.get_file_info(file_path)
        detected_type = file_info["media_type"]
        final_type = media_type or detected_type

        metadata = {}
        if final_type == "image":
            metadata = self.processor.get_image_metadata(file_path)
        elif final_type == "video":
            metadata = self.processor.get_video_metadata(file_path)
        elif final_type in ("music", "voice"):
            metadata = self.processor.get_audio_metadata(file_path)

        thumbnail_data = self.processor.generate_thumbnail_bytes(file_path, final_type)

        path = Path(file_path)
        media = Media(
            site_id=site_id,
            name=name,
            urn=path.stem.lower().replace(" ", "_"),
            media_type=final_type,
            original_filename=path.name,
            file_extension=path.suffix,
            file_size=len(file_data),
            mime_type=file_info["mime_type"],
            metadata_json=json.dumps(metadata),
        )
        media = self.repository.create(media)

        checksum = hashlib.sha256(file_data).hexdigest()
        blob = MediaBlob(
            media_id=media.id,
            file_data=file_data,
            thumbnail_data=thumbnail_data,
            checksum=checksum,
        )
        self.blob_repo.create(blob)
        return media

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
