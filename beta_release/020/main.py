import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from config import APP_NAME
from models import SessionFactory, init_db
from repositories import (
    BlobRepository,
    CharaRepository,
    ChapterRepository,
    EpisodeRepository,
    ItemRepository,
    MediaRepository,
    RelationRepository,
    SiteRepository,
    StoryRepository,
    VerseRepository,
)
from services import (
    CharaService,
    ContextManager,
    ExportService,
    ItemService,
    MediaService,
    RelationService,
    SiteService,
    StoryService,
)
from ui.main_window import MainWindow


def build_services():
    site_repo = SiteRepository(SessionFactory)
    story_repo = StoryRepository(SessionFactory)
    episode_repo = EpisodeRepository(SessionFactory)
    chapter_repo = ChapterRepository(SessionFactory)
    verse_repo = VerseRepository(SessionFactory)
    chara_repo = CharaRepository(SessionFactory)
    item_repo = ItemRepository(SessionFactory)
    media_repo = MediaRepository(SessionFactory)
    blob_repo = BlobRepository(SessionFactory)
    relation_repo = RelationRepository(SessionFactory)

    context = ContextManager()

    services = {
        "site": SiteService(site_repo),
        "story": StoryService(story_repo, episode_repo, chapter_repo, verse_repo, context),
        "chara": CharaService(chara_repo, context),
        "item": ItemService(item_repo, context),
        "media": MediaService(media_repo, blob_repo, context),
        "relation": RelationService(relation_repo, context),
        "blob": blob_repo,
    }
    services["export"] = ExportService(
        {
            "site": site_repo,
            "story": story_repo,
            "episode": episode_repo,
            "chapter": chapter_repo,
            "verse": verse_repo,
            "chara": chara_repo,
            "item": item_repo,
            "media": media_repo,
            "relation": relation_repo,
        },
        services["media"],
        context,
    )
    return services, context


def main():
    init_db()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Showcase")
    style_path = Path(__file__).resolve().parent / "ui" / "resources" / "styles" / "style.qss"
    if style_path.exists():
        app.setStyleSheet(style_path.read_text(encoding="utf-8"))

    services, context = build_services()
    window = MainWindow(services, context)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
