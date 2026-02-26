from services.base_service import BaseService


class StoryService(BaseService):
    def __init__(self, story_repo, episode_repo, chapter_repo, verse_repo, context):
        super().__init__(story_repo, context)
        self.episode_repo = episode_repo
        self.chapter_repo = chapter_repo
        self.verse_repo = verse_repo

    def create_story(self, title: str, subtitle: str = None, summary: str = None):
        from models.story import Story

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        story = Story(site_id=site_id, title=title, subtitle=subtitle, summary=summary)
        return self.repository.create(story)

    def create_episode(self, story_id: int, title: str, summary: str = None, order_index: int = 0):
        from models.story import Episode

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        episode = Episode(
            site_id=site_id,
            story_id=story_id,
            title=title,
            summary=summary,
            order_index=order_index,
        )
        return self.episode_repo.create(episode)

    def create_chapter(self, episode_id: int, title: str, summary: str = None, order_index: int = 0):
        from models.story import Chapter

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        chapter = Chapter(
            site_id=site_id,
            episode_id=episode_id,
            title=title,
            summary=summary,
            order_index=order_index,
        )
        return self.chapter_repo.create(chapter)

    def create_verse(self, chapter_id: int, title: str, body: str = None, order_index: int = 0):
        from models.story import Verse

        site_id = self.context.current_site_id
        if site_id is None:
            raise ValueError("No site selected")
        verse = Verse(
            site_id=site_id,
            chapter_id=chapter_id,
            title=title,
            body=body,
            order_index=order_index,
        )
        return self.verse_repo.create(verse)

    def get_episodes(self, story_id: int):
        return self.episode_repo.get_by_story_id(story_id)

    def get_chapters(self, episode_id: int):
        return self.chapter_repo.get_by_episode_id(episode_id)

    def get_verses(self, chapter_id: int):
        return self.verse_repo.get_by_chapter_id(chapter_id)

    def delete_story(self, story_id: int) -> None:
        episodes = self.episode_repo.get_by_story_id(story_id)
        for episode in episodes:
            self.delete_episode(episode.id)
        story = self.repository.get_by_id(story_id)
        if story:
            self.repository.delete(story)

    def delete_episode(self, episode_id: int) -> None:
        chapters = self.chapter_repo.get_by_episode_id(episode_id)
        for chapter in chapters:
            self.delete_chapter(chapter.id)
        episode = self.episode_repo.get_by_id(episode_id)
        if episode:
            self.episode_repo.delete(episode)

    def delete_chapter(self, chapter_id: int) -> None:
        verses = self.verse_repo.get_by_chapter_id(chapter_id)
        for verse in verses:
            self.delete_verse(verse.id)
        chapter = self.chapter_repo.get_by_id(chapter_id)
        if chapter:
            self.chapter_repo.delete(chapter)

    def delete_verse(self, verse_id: int) -> None:
        verse = self.verse_repo.get_by_id(verse_id)
        if verse:
            self.verse_repo.delete(verse)

    def search_hierarchy(self, keyword: str) -> dict[str, list[dict[str, object]]]:
        result = {
            "stories": [],
            "episodes": [],
            "chapters": [],
            "verses": [],
        }
        site_id = self.context.current_site_id
        if site_id is None or not keyword.strip():
            return result

        story_hits = self.repository.search(keyword, site_id=site_id)
        episode_hits = self.episode_repo.search(keyword, site_id=site_id)
        chapter_hits = self.chapter_repo.search(keyword, site_id=site_id)
        verse_hits = self.verse_repo.search(keyword, site_id=site_id)

        stories = self.repository.get_all(site_id=site_id)
        episodes = self.episode_repo.get_all(site_id=site_id)
        chapters = self.chapter_repo.get_all(site_id=site_id)

        story_by_id = {story.id: story for story in stories}
        episode_by_id = {episode.id: episode for episode in episodes}
        chapter_by_id = {chapter.id: chapter for chapter in chapters}

        def _safe_title(value: str | None, fallback: str) -> str:
            text = (value or "").strip()
            return text or fallback

        def _safe_id(value: int | None) -> str:
            return str(value) if value is not None else "?"

        def _join_path(*parts: str) -> str:
            visible = [part for part in parts if part]
            return " > ".join(visible)

        for story in sorted(story_hits, key=lambda item: (item.title or "").lower()):
            result["stories"].append(
                {
                    "id": story.id,
                    "title": _safe_title(story.title, f"Story #{story.id}"),
                    "path": "",
                }
            )

        for episode in sorted(episode_hits, key=lambda item: (item.title or "").lower()):
            story = story_by_id.get(episode.story_id)
            story_title = _safe_title(getattr(story, "title", None), f"Story #{episode.story_id}")
            result["episodes"].append(
                {
                    "id": episode.id,
                    "title": _safe_title(episode.title, f"Episode #{episode.id}"),
                    "path": story_title,
                }
            )

        for chapter in sorted(chapter_hits, key=lambda item: (item.title or "").lower()):
            episode = episode_by_id.get(chapter.episode_id)
            story = story_by_id.get(getattr(episode, "story_id", None))
            story_title = _safe_title(
                getattr(story, "title", None),
                f"Story #{_safe_id(getattr(episode, 'story_id', None))}",
            )
            episode_title = _safe_title(
                getattr(episode, "title", None),
                f"Episode #{chapter.episode_id}",
            )
            result["chapters"].append(
                {
                    "id": chapter.id,
                    "title": _safe_title(chapter.title, f"Chapter #{chapter.id}"),
                    "path": _join_path(story_title, episode_title),
                }
            )

        for verse in sorted(verse_hits, key=lambda item: (item.title or "").lower()):
            chapter = chapter_by_id.get(verse.chapter_id)
            episode = episode_by_id.get(getattr(chapter, "episode_id", None))
            story = story_by_id.get(getattr(episode, "story_id", None))
            story_title = _safe_title(
                getattr(story, "title", None),
                f"Story #{_safe_id(getattr(episode, 'story_id', None))}",
            )
            episode_title = _safe_title(
                getattr(episode, "title", None),
                f"Episode #{_safe_id(getattr(chapter, 'episode_id', None))}",
            )
            chapter_title = _safe_title(
                getattr(chapter, "title", None),
                f"Chapter #{verse.chapter_id}",
            )
            result["verses"].append(
                {
                    "id": verse.id,
                    "title": _safe_title(verse.title, f"Verse #{verse.id}"),
                    "path": _join_path(story_title, episode_title, chapter_title),
                }
            )

        return result
