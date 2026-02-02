import mimetypes
from pathlib import Path


class MediaProcessor:
    IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
    VIDEO_EXTS = {".mp4", ".webm", ".mov", ".avi", ".mkv"}
    AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}

    def get_file_info(self, file_path: str) -> dict:
        path = Path(file_path)
        ext = path.suffix.lower()
        mime_type, _ = mimetypes.guess_type(path.name)
        media_type = "document"
        if ext in self.IMAGE_EXTS:
            media_type = "image"
        elif ext in self.VIDEO_EXTS:
            media_type = "video"
        elif ext in self.AUDIO_EXTS:
            media_type = "music"
        return {"media_type": media_type, "mime_type": mime_type or "application/octet-stream"}

    def get_image_metadata(self, file_path: str) -> dict:
        try:
            from PIL import Image
        except Exception:
            return {}
        try:
            with Image.open(file_path) as img:
                return {"width": img.width, "height": img.height, "mode": img.mode}
        except Exception:
            return {}

    def get_audio_metadata(self, file_path: str) -> dict:
        try:
            from mutagen import File as MutagenFile
        except Exception:
            return {}
        try:
            audio = MutagenFile(file_path)
            if not audio or not audio.info:
                return {}
            length = getattr(audio.info, "length", None)
            bitrate = getattr(audio.info, "bitrate", None)
            return {"duration": length, "bitrate": bitrate}
        except Exception:
            return {}

    def get_video_metadata(self, file_path: str) -> dict:
        return {}

    def generate_thumbnail_bytes(self, file_path: str, media_type: str) -> bytes | None:
        if media_type != "image":
            return None
        try:
            from PIL import Image
        except Exception:
            return None
        try:
            with Image.open(file_path) as img:
                img.thumbnail((320, 320))
                from io import BytesIO

                buffer = BytesIO()
                img.save(buffer, format="PNG")
                return buffer.getvalue()
        except Exception:
            return None
