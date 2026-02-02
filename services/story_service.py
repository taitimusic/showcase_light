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
