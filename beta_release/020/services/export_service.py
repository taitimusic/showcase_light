import json
from datetime import datetime, timezone
from pathlib import Path

from utils.dat_exporter import build_record, write_records

INVALID_FOLDER_CHARS = '/\\:*?"<>|'
RELATION_CHARA_MEDIA = "chara_media"
SOURCE_CHARA = "chara"
TARGET_MEDIA = "media"
LEGACY_STORY_ROOT_FILES = (
    "story_list.dat",
    "episode_list.dat",
    "chapter_list.dat",
    "verse_list.dat",
    "story_bundle.json",
    "story_book.md",
)
LEGACY_STORY_FOLDER_FILES = (
    "story_list.dat",
    "episode_list.dat",
    "chapter_list.dat",
    "verse_list.dat",
)


class ExportService:
    def __init__(self, repositories, media_service, context):
        self.repositories = repositories
        self.media_service = media_service
        self.context = context

    def export_site(self, output_dir: str | Path, include_media: bool = False) -> dict:
        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        site = self._get_current_site(site_id)

        output_path = self._resolve_site_output_path(Path(output_dir), site.domain, site.id)
        output_path.mkdir(parents=True, exist_ok=True)

        summary = {}
        summary["sites"] = self._export_sites(output_path, site_id)
        self._clean_legacy_story_root_files(output_path)
        story_summary = self._export_story_files(output_path, site_id)
        summary["stories"] = story_summary["stories"]
        summary["episodes"] = story_summary["episodes"]
        summary["chapters"] = story_summary["chapters"]
        summary["verses"] = story_summary["verses"]
        summary["story_bundle_json"] = story_summary["story_bundle_json"]
        summary["story_book_md"] = story_summary["story_book_md"]
        summary["charas"] = self._export_charas(output_path, site_id)
        chara_package_summary = self._export_chara_packages(output_path, site_id)
        summary["chara_packages"] = chara_package_summary["chara_packages"]
        summary["chara_package_media_files"] = chara_package_summary["chara_package_media_files"]
        summary["items"] = self._export_items(output_path, site_id)
        summary["media"] = self._export_media(output_path, site_id)

        if include_media:
            exported_files = self.media_service.export_media_files(output_path / "media")
            summary["media_files"] = len(exported_files)
        summary["output_path"] = str(output_path)
        return summary

    def _get_current_site(self, site_id: int):
        site = self.repositories["site"].get_by_id(site_id)
        if site is None:
            raise ValueError(f"Selected site not found: {site_id}")
        return site

    def _sanitize_domain_for_path(self, domain: str) -> str:
        return self._sanitize_path_segment(domain)

    def _sanitize_path_segment(self, value: str) -> str:
        sanitized = "".join(
            "_" if (char in INVALID_FOLDER_CHARS or ord(char) < 32) else char
            for char in (value or "").strip()
        )
        return sanitized.rstrip(" .")

    def _resolve_site_output_path(self, base_output_dir: Path, domain: str, site_id: int) -> Path:
        folder_name = self._sanitize_domain_for_path(domain)
        if not folder_name:
            folder_name = f"site-{site_id}"
        return base_output_dir / folder_name

    def _export_sites(self, output_path: Path, site_id: int) -> int:
        site = self._get_current_site(site_id)
        records = [
            build_record(
                site.domain,
                site.name,
                site.description,
                [site.subtitle or "", site.domain],
            )
        ]
        write_records(output_path / "site_list.dat", records)
        return len(records)

    def _clean_legacy_story_root_files(self, output_path: Path) -> None:
        for filename in LEGACY_STORY_ROOT_FILES:
            path = output_path / filename
            if path.exists() and path.is_file():
                path.unlink()

    def _build_story_dir_name(self, story) -> str:
        folder_name = self._sanitize_path_segment(story.title or "")
        if not folder_name:
            folder_name = f"story-{story.id}"
        return folder_name

    def _clean_story_folder_files(self, story_output_path: Path) -> None:
        for filename in LEGACY_STORY_FOLDER_FILES:
            path = story_output_path / filename
            if path.exists() and path.is_file():
                path.unlink()

    def _collect_story_nodes(self, site_id: int):
        stories = sorted(
            self.repositories["story"].get_all(site_id=site_id),
            key=lambda story: story.id,
        )
        episodes = sorted(
            self.repositories["episode"].get_all(site_id=site_id),
            key=lambda episode: (episode.story_id, episode.order_index, episode.id),
        )
        chapters = sorted(
            self.repositories["chapter"].get_all(site_id=site_id),
            key=lambda chapter: (chapter.episode_id, chapter.order_index, chapter.id),
        )
        verses = sorted(
            self.repositories["verse"].get_all(site_id=site_id),
            key=lambda verse: (verse.chapter_id, verse.order_index, verse.id),
        )
        return stories, episodes, chapters, verses

    def _build_story_export_units(self, site_id: int) -> list[dict]:
        stories, episodes, chapters, verses = self._collect_story_nodes(site_id)

        episodes_by_story_id = {}
        for episode in episodes:
            episodes_by_story_id.setdefault(episode.story_id, []).append(episode)

        chapters_by_episode_id = {}
        for chapter in chapters:
            chapters_by_episode_id.setdefault(chapter.episode_id, []).append(chapter)

        verses_by_chapter_id = {}
        for verse in verses:
            verses_by_chapter_id.setdefault(verse.chapter_id, []).append(verse)

        units = []
        for story in stories:
            story_episodes = episodes_by_story_id.get(story.id, [])
            story_chapters = []
            story_verses = []
            story_chapters_by_episode = {}
            story_verses_by_chapter = {}

            for episode in story_episodes:
                episode_chapters = chapters_by_episode_id.get(episode.id, [])
                story_chapters_by_episode[episode.id] = episode_chapters
                story_chapters.extend(episode_chapters)
                for chapter in episode_chapters:
                    chapter_verses = verses_by_chapter_id.get(chapter.id, [])
                    story_verses_by_chapter[chapter.id] = chapter_verses
                    story_verses.extend(chapter_verses)

            units.append(
                {
                    "story": story,
                    "episodes": story_episodes,
                    "chapters": story_chapters,
                    "verses": story_verses,
                    "chapters_by_episode": story_chapters_by_episode,
                    "verses_by_chapter": story_verses_by_chapter,
                }
            )
        return units

    def _build_story_hierarchy(self, site, unit: dict) -> dict:
        story = unit["story"]
        chapters_by_episode = unit["chapters_by_episode"]
        verses_by_chapter = unit["verses_by_chapter"]
        episode_nodes = []
        for episode in unit["episodes"]:
            chapter_nodes = []
            for chapter in chapters_by_episode.get(episode.id, []):
                verse_nodes = [
                    {
                        "id": verse.id,
                        "order_index": verse.order_index,
                        "title": verse.title,
                        "body": verse.body,
                    }
                    for verse in verses_by_chapter.get(chapter.id, [])
                ]
                chapter_nodes.append(
                    {
                        "id": chapter.id,
                        "order_index": chapter.order_index,
                        "title": chapter.title,
                        "summary": chapter.summary,
                        "verses": verse_nodes,
                    }
                )
            episode_nodes.append(
                {
                    "id": episode.id,
                    "order_index": episode.order_index,
                    "title": episode.title,
                    "summary": episode.summary,
                    "chapters": chapter_nodes,
                }
            )
        exported_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        return {
            "schema_version": "story_bundle.v1",
            "exported_at": exported_at,
            "site": {
                "id": site.id,
                "domain": site.domain,
                "name": site.name,
                "subtitle": site.subtitle,
            },
            "stories": [
                {
                    "id": story.id,
                    "title": story.title,
                    "subtitle": story.subtitle,
                    "summary": story.summary,
                    "episodes": episode_nodes,
                }
            ],
        }

    def _write_story_bundle_json(self, output_path: Path, bundle: dict) -> int:
        path = output_path / "story_bundle.json"
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(bundle, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        return 1

    def _append_optional_text(self, lines: list[str], text: str | None) -> None:
        value = (text or "").strip()
        if value:
            lines.append(value)

    def _write_story_book_md(self, output_path: Path, bundle: dict) -> int:
        site = bundle["site"]
        lines = [
            "Story Book",
            "",
            f"Domain: {site.get('domain') or '-'}",
            "",
        ]

        stories = bundle.get("stories", [])
        if not stories:
            lines.append("No stories available.")
        else:
            for story in stories:
                lines.append(f"# {story.get('title') or 'Untitled Story'}")
                subtitle = (story.get("subtitle") or "").strip()
                if subtitle:
                    lines.append(f"*{subtitle}*")
                self._append_optional_text(lines, story.get("summary"))

                for episode in story.get("episodes", []):
                    lines.append("")
                    lines.append(f"## {episode.get('title') or 'Untitled Episode'}")
                    self._append_optional_text(lines, episode.get("summary"))

                    for chapter in episode.get("chapters", []):
                        lines.append("")
                        lines.append(f"### {chapter.get('title') or 'Untitled Chapter'}")
                        self._append_optional_text(lines, chapter.get("summary"))

                        for verse in chapter.get("verses", []):
                            lines.append("")
                            lines.append(f"#### {verse.get('title') or 'Untitled Verse'}")
                            self._append_optional_text(lines, verse.get("body"))
                lines.append("")

        path = output_path / "story_book.md"
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines).rstrip() + "\n")
        return 1

    def _export_story_files(self, output_path: Path, site_id: int) -> dict:
        site = self._get_current_site(site_id)
        units = self._build_story_export_units(site_id)
        summary = {
            "stories": 0,
            "episodes": 0,
            "chapters": 0,
            "verses": 0,
            "story_bundle_json": 0,
            "story_book_md": 0,
        }

        for unit in units:
            story_output_path = output_path / self._build_story_dir_name(unit["story"])
            story_output_path.mkdir(parents=True, exist_ok=True)
            self._clean_story_folder_files(story_output_path)

            summary["stories"] += 1
            summary["episodes"] += len(unit["episodes"])
            summary["chapters"] += len(unit["chapters"])
            summary["verses"] += len(unit["verses"])

            bundle = self._build_story_hierarchy(site, unit)
            summary["story_bundle_json"] += self._write_story_bundle_json(story_output_path, bundle)
            summary["story_book_md"] += self._write_story_book_md(story_output_path, bundle)

        return summary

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

    def _sanitize_filename(self, value: str) -> str:
        filename = Path((value or "").strip()).name
        sanitized = "".join(
            "_" if (char in INVALID_FOLDER_CHARS or ord(char) < 32) else char
            for char in filename
        )
        return sanitized.strip().rstrip(" .")

    def _build_chara_dir_name(self, chara) -> str:
        base_name = self._sanitize_path_segment(chara.name or "")
        if not base_name:
            base_name = "chara"
        return f"{base_name}__chara-{chara.id}"

    def _get_linked_media_for_chara(self, site_id: int, chara_id: int) -> list:
        relations = self.repositories["relation"].get_by_source(SOURCE_CHARA, chara_id)
        media_ids = []
        seen_ids = set()
        for relation in relations:
            if relation.site_id != site_id:
                continue
            if relation.relation_type != RELATION_CHARA_MEDIA:
                continue
            if relation.target_type != TARGET_MEDIA:
                continue
            if relation.target_id in seen_ids:
                continue
            seen_ids.add(relation.target_id)
            media_ids.append(relation.target_id)
        media_items = self.repositories["media"].get_by_ids(media_ids)
        filtered = [media for media in media_items if media.site_id == site_id]
        filtered.sort(key=lambda media: media.id)
        return filtered

    def _resolve_media_filename(self, media, used_names: set[str]) -> str:
        fallback_name = f"media_{media.id}{media.file_extension or ''}"
        original_name = media.original_filename or fallback_name
        base_name = self._sanitize_filename(original_name)
        if not base_name:
            base_name = self._sanitize_filename(fallback_name) or f"media_{media.id}"

        candidate = base_name
        stem = Path(base_name).stem
        suffix = Path(base_name).suffix
        lower_candidate = candidate.lower()
        if lower_candidate in used_names:
            candidate = f"{stem}__media-{media.id}{suffix}"
            lower_candidate = candidate.lower()
        counter = 2
        while lower_candidate in used_names:
            candidate = f"{stem}__media-{media.id}-{counter}{suffix}"
            lower_candidate = candidate.lower()
            counter += 1
        used_names.add(lower_candidate)
        return candidate

    def _write_chara_status_json(self, chara_dir: Path, chara, media_items: list) -> None:
        payload = {
            "schema_version": "chara_status.v1",
            "id": chara.id,
            "site_id": chara.site_id,
            "name": chara.name,
            "description": chara.description,
            "linked_media_count": len(media_items),
            "linked_media": [
                {
                    "id": media.id,
                    "name": media.name,
                    "media_type": media.media_type,
                    "original_filename": media.original_filename,
                    "mime_type": media.mime_type,
                    "file_size": media.file_size,
                }
                for media in media_items
            ],
        }
        status_path = chara_dir / "status.json"
        with status_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

    def _export_linked_media_files(self, media_items: list, media_dir: Path) -> int:
        media_dir.mkdir(parents=True, exist_ok=True)
        used_names = set()
        exported_count = 0
        for media in media_items:
            blob = self.media_service.blob_repo.get_by_media_id(media.id)
            if not blob or not blob.file_data:
                continue
            filename = self._resolve_media_filename(media, used_names)
            file_path = media_dir / filename
            with file_path.open("wb") as handle:
                handle.write(blob.file_data)
            exported_count += 1
        return exported_count

    def _export_chara_packages(self, output_path: Path, site_id: int) -> dict:
        chara_items = sorted(
            self.repositories["chara"].get_all(site_id=site_id),
            key=lambda chara: chara.id,
        )
        chara_root = output_path / "chara"
        chara_root.mkdir(parents=True, exist_ok=True)

        chara_packages = 0
        chara_package_media_files = 0
        for chara in chara_items:
            chara_dir = chara_root / self._build_chara_dir_name(chara)
            chara_dir.mkdir(parents=True, exist_ok=True)
            media_items = self._get_linked_media_for_chara(site_id, chara.id)
            self._write_chara_status_json(chara_dir, chara, media_items)
            chara_package_media_files += self._export_linked_media_files(
                media_items,
                chara_dir / "media",
            )
            chara_packages += 1

        return {
            "chara_packages": chara_packages,
            "chara_package_media_files": chara_package_media_files,
        }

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
