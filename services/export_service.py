from pathlib import Path

from utils.dat_exporter import build_record, write_records


class ExportService:
    def __init__(self, repositories, media_service, context):
        self.repositories = repositories
        self.media_service = media_service
        self.context = context

    def export_site(self, output_dir: str | Path, include_media: bool = False) -> dict:
        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        summary = {}
        summary["sites"] = self._export_sites(output_path)
        summary["stories"] = self._export_stories(output_path, site_id)
        summary["episodes"] = self._export_episodes(output_path, site_id)
        summary["chapters"] = self._export_chapters(output_path, site_id)
        summary["verses"] = self._export_verses(output_path, site_id)
        summary["charas"] = self._export_charas(output_path, site_id)
        summary["items"] = self._export_items(output_path, site_id)
        summary["media"] = self._export_media(output_path, site_id)

        if include_media:
            exported_files = self.media_service.export_media_files(output_path / "media")
            summary["media_files"] = len(exported_files)
        return summary

    def _export_sites(self, output_path: Path) -> int:
        sites = self.repositories["site"].get_all()
        records = [
            build_record(
                site.domain,
                site.name,
                site.description,
                [site.subtitle or "", site.domain],
            )
            for site in sites
        ]
        write_records(output_path / "site_list.dat", records)
        return len(records)

    def _export_stories(self, output_path: Path, site_id: int) -> int:
        stories = self.repositories["story"].get_all(site_id=site_id)
        records = [
            build_record(
                f"story-{story.id}",
                story.title,
                story.summary,
                [story.subtitle or ""],
            )
            for story in stories
        ]
        write_records(output_path / "story_list.dat", records)
        return len(records)

    def _export_episodes(self, output_path: Path, site_id: int) -> int:
        episodes = self.repositories["episode"].get_all(site_id=site_id)
        records = [
            build_record(
                f"episode-{episode.id}",
                episode.title,
                episode.summary,
                [str(episode.story_id), str(episode.order_index)],
            )
            for episode in episodes
        ]
        write_records(output_path / "episode_list.dat", records)
        return len(records)

    def _export_chapters(self, output_path: Path, site_id: int) -> int:
        chapters = self.repositories["chapter"].get_all(site_id=site_id)
        records = [
            build_record(
                f"chapter-{chapter.id}",
                chapter.title,
                chapter.summary,
                [str(chapter.episode_id), str(chapter.order_index)],
            )
            for chapter in chapters
        ]
        write_records(output_path / "chapter_list.dat", records)
        return len(records)

    def _export_verses(self, output_path: Path, site_id: int) -> int:
        verses = self.repositories["verse"].get_all(site_id=site_id)
        records = [
            build_record(
                f"verse-{verse.id}",
                verse.title,
                verse.body,
                [str(verse.chapter_id), str(verse.order_index)],
            )
            for verse in verses
        ]
        write_records(output_path / "verse_list.dat", records)
        return len(records)

    def _export_charas(self, output_path: Path, site_id: int) -> int:
        charas = self.repositories["chara"].get_all(site_id=site_id)
        records = [
            build_record(
                f"chara-{chara.id}",
                chara.name,
                chara.description,
                [str(chara.id)],
            )
            for chara in charas
        ]
        write_records(output_path / "chara_list.dat", records)
        return len(records)

    def _export_items(self, output_path: Path, site_id: int) -> int:
        items = self.repositories["item"].get_all(site_id=site_id)
        records = [
            build_record(
                f"item-{item.id}",
                item.name,
                item.description,
                [item.url or "", item.platform or "", item.price or ""],
            )
            for item in items
        ]
        write_records(output_path / "item_list.dat", records)
        return len(records)

    def _export_media(self, output_path: Path, site_id: int) -> int:
        media_items = self.repositories["media"].get_all(site_id=site_id)
        records = [
            build_record(
                f"media-{media.id}",
                media.name,
                media.metadata_json or "",
                [
                    media.media_type,
                    media.original_filename or "",
                    str(media.file_size or ""),
                    media.mime_type or "",
                ],
            )
            for media in media_items
        ]
        write_records(output_path / "media_list.dat", records)
        return len(records)
