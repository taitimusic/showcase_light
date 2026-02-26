from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.dialogs.chapter_dialog import ChapterDialog
from ui.dialogs.episode_dialog import EpisodeDialog
from ui.dialogs.story_dialog import StoryDialog
from ui.dialogs.verse_dialog import VerseDialog

TYPE_ROLE = Qt.ItemDataRole.UserRole
ID_ROLE = Qt.ItemDataRole.UserRole + 1


class StoryPanel(QWidget):
    def __init__(self, story_service, parent=None):
        super().__init__(parent)
        self.story_service = story_service
        self._text_provider = lambda key: key
        self._current_type = None
        self._current_id = None
        label_width = 120
        button_width = 96
        line_height = 28
        self._dirty = False
        self._loading = False

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.currentItemChanged.connect(self._show_details)

        self.type_label = QLabel("-")
        self.type_label.setFixedHeight(line_height)
        self.title_input = QLineEdit()
        self.subtitle_input = QLineEdit()
        self.subtitle_input.setVisible(False)
        self.body_view = QTextEdit()
        self.body_view.setReadOnly(True)
        self.body_view.setFixedHeight(200)
        self.title_input.setMinimumHeight(line_height)
        self.subtitle_input.setMinimumHeight(line_height)

        self.type_title = QLabel("Type")
        self.type_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.type_title.setFixedHeight(line_height)
        self.title_title = QLabel("Title")
        self.title_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.subtitle_title = QLabel("Subtitle")
        self.subtitle_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.body_title = QLabel("Summary / Body")
        self.body_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        for label in (self.type_title, self.title_title, self.subtitle_title, self.body_title):
            label.setFixedWidth(label_width)

        detail_layout = QFormLayout()
        detail_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        detail_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        detail_layout.setHorizontalSpacing(8)
        detail_layout.setVerticalSpacing(8)
        detail_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        detail_layout.addRow(self.type_title, self.type_label)
        detail_layout.addRow(self.title_title, self.title_input)
        detail_layout.addRow(self.subtitle_title, self.subtitle_input)
        detail_layout.addRow(self.body_title, self.body_view)

        self.save_button = QPushButton("Save")
        self.save_button.setFixedWidth(button_width)
        self.delete_button = QPushButton("Delete")
        self.delete_button.setFixedWidth(button_width)
        self.dirty_label = QLabel("")

        detail_widget = QWidget()
        detail_container = QVBoxLayout()
        detail_container.setContentsMargins(0, 0, 0, 0)
        detail_container.addLayout(detail_layout)
        detail_container.addStretch()
        footer_row = QHBoxLayout()
        footer_row.addWidget(self.dirty_label)
        footer_row.addStretch()
        footer_row.addWidget(self.delete_button)
        footer_row.addWidget(self.save_button)
        detail_container.addLayout(footer_row)
        detail_widget.setLayout(detail_container)

        splitter = QSplitter()
        splitter.addWidget(self.tree)
        splitter.addWidget(detail_widget)
        splitter.setStretchFactor(1, 1)

        self.add_story_button = QPushButton("Add Story")
        self.add_episode_button = QPushButton("Add Episode")
        self.add_chapter_button = QPushButton("Add Chapter")
        self.add_verse_button = QPushButton("Add Verse")
        self.add_story_button.clicked.connect(self._add_story)
        self.add_episode_button.clicked.connect(self._add_episode)
        self.add_chapter_button.clicked.connect(self._add_chapter)
        self.add_verse_button.clicked.connect(self._add_verse)
        self.save_button.clicked.connect(self.save_current)
        self.delete_button.clicked.connect(self._delete_current)
        self.title_input.textEdited.connect(self._mark_dirty)
        self.subtitle_input.textEdited.connect(self._mark_dirty)
        self.body_view.textChanged.connect(self._mark_dirty)

        self._add_button_row = QWidget()
        self._add_button_row_layout = QHBoxLayout()
        self._add_button_row_layout.setContentsMargins(0, 0, 0, 0)
        self._add_button_row_layout.addWidget(self.add_story_button)
        self._add_button_row_layout.addWidget(self.add_episode_button)
        self._add_button_row_layout.addWidget(self.add_chapter_button)
        self._add_button_row_layout.addWidget(self.add_verse_button)
        self._add_button_row_layout.addStretch()
        self._add_button_row.setLayout(self._add_button_row_layout)

        layout = QVBoxLayout()
        layout.addWidget(self._add_button_row)
        layout.addWidget(splitter)
        self.setLayout(layout)
        self._sync_add_button_row_height()

    def on_site_changed(self, site_id: int):
        self.refresh()

    def refresh(self):
        self.tree.clear()
        stories = self.story_service.get_all()
        for story in stories:
            story_item = QTreeWidgetItem([f"📖 {story.title}"])
            story_item.setData(0, TYPE_ROLE, "story")
            story_item.setData(0, ID_ROLE, story.id)
            self.tree.addTopLevelItem(story_item)
            for episode in self.story_service.get_episodes(story.id):
                episode_item = QTreeWidgetItem([f"📑 {episode.title}"])
                episode_item.setData(0, TYPE_ROLE, "episode")
                episode_item.setData(0, ID_ROLE, episode.id)
                story_item.addChild(episode_item)
                for chapter in self.story_service.get_chapters(episode.id):
                    chapter_item = QTreeWidgetItem([f"📄 {chapter.title}"])
                    chapter_item.setData(0, TYPE_ROLE, "chapter")
                    chapter_item.setData(0, ID_ROLE, chapter.id)
                    episode_item.addChild(chapter_item)
                    for verse in self.story_service.get_verses(chapter.id):
                        verse_item = QTreeWidgetItem([f"📝 {verse.title}"])
                        verse_item.setData(0, TYPE_ROLE, "verse")
                        verse_item.setData(0, ID_ROLE, verse.id)
                        chapter_item.addChild(verse_item)
        self.tree.expandAll()
        if stories:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        else:
            self._reset_details()

    def _show_details(self, current: QTreeWidgetItem, _previous: QTreeWidgetItem):
        if not current:
            self._reset_details()
            return
        item_type = current.data(0, TYPE_ROLE)
        item_id = current.data(0, ID_ROLE)
        self._current_type = item_type
        self._current_id = item_id
        self._loading = True
        self.type_label.setText(item_type)
        self.type_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        show_subtitle = item_type == "story"
        self.subtitle_input.setVisible(show_subtitle)
        self.subtitle_title.setVisible(show_subtitle)
        self.body_view.setReadOnly(False)

        if item_type == "story":
            story = self.story_service.repository.get_by_id(item_id)
            self.title_input.setText(story.title)
            self.subtitle_input.setText(story.subtitle or "")
            self.body_view.setPlainText(story.summary or "")
        elif item_type == "episode":
            episode = self.story_service.episode_repo.get_by_id(item_id)
            self.title_input.setText(episode.title)
            self.subtitle_input.setText("")
            self.body_view.setPlainText(episode.summary or "")
        elif item_type == "chapter":
            chapter = self.story_service.chapter_repo.get_by_id(item_id)
            self.title_input.setText(chapter.title)
            self.subtitle_input.setText("")
            self.body_view.setPlainText(chapter.summary or "")
        elif item_type == "verse":
            verse = self.story_service.verse_repo.get_by_id(item_id)
            self.title_input.setText(verse.title)
            self.subtitle_input.setText("")
            self.body_view.setPlainText(verse.body or "")
        else:
            self._reset_details()
        self._loading = False
        self._set_dirty(False)
        self._update_add_buttons(item_type)
        self._update_delete_button(item_type)

    def _reset_details(self):
        self._loading = True
        self.type_label.setText("-")
        self.type_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.title_input.setText("")
        self.subtitle_input.setText("")
        self.body_view.setPlainText("")
        self.body_view.setReadOnly(True)
        self._current_type = None
        self._current_id = None
        self._loading = False
        self._set_dirty(False)
        self._update_add_buttons(None)
        self._update_delete_button(None)

    def _add_story(self):
        dialog = StoryDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["title"]:
                self.story_service.create_story(**values)
                self.refresh()

    def _add_episode(self):
        story_id = self._find_parent_id("story")
        if story_id is None:
            return
        dialog = EpisodeDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["title"]:
                self.story_service.create_episode(story_id=story_id, **values)
                self.refresh()

    def _add_chapter(self):
        episode_id = self._find_parent_id("episode")
        if episode_id is None:
            return
        dialog = ChapterDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["title"]:
                self.story_service.create_chapter(episode_id=episode_id, **values)
                self.refresh()

    def _add_verse(self):
        chapter_id = self._find_parent_id("chapter")
        if chapter_id is None:
            return
        dialog = VerseDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["title"]:
                self.story_service.create_verse(chapter_id=chapter_id, **values)
                self.refresh()

    def _find_parent_id(self, target_type: str) -> int | None:
        item = self.tree.currentItem()
        while item:
            if item.data(0, TYPE_ROLE) == target_type:
                return item.data(0, ID_ROLE)
            item = item.parent()
        return None

    def _sync_add_button_row_height(self):
        buttons = (
            self.add_story_button,
            self.add_episode_button,
            self.add_chapter_button,
            self.add_verse_button,
        )
        row_height = max(button.sizeHint().height() for button in buttons)
        margins = self._add_button_row_layout.contentsMargins()
        row_height += margins.top() + margins.bottom()
        self._add_button_row.setMinimumHeight(row_height)
        self._add_button_row.setMaximumHeight(row_height)

    def _update_add_buttons(self, item_type: str | None):
        self.add_story_button.setVisible(True)
        self.add_episode_button.setVisible(item_type == "story")
        self.add_chapter_button.setVisible(item_type == "episode")
        self.add_verse_button.setVisible(item_type == "chapter")

    def _update_delete_button(self, item_type: str | None):
        self.delete_button.setVisible(item_type in {"story", "episode", "chapter", "verse"})

    def _confirm_delete(self, item_type: str) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_delete_title"))
        body_key = {
            "story": "confirm_delete_story_body",
            "episode": "confirm_delete_episode_body",
            "chapter": "confirm_delete_chapter_body",
            "verse": "confirm_delete_verse_body",
        }.get(item_type, "confirm_delete_story_body")
        message.setText(self._text_provider(body_key))
        delete_button = message.addButton(
            self._text_provider("button_delete"),
            QMessageBox.ButtonRole.DestructiveRole,
        )
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        return message.clickedButton() == delete_button

    def _delete_current(self):
        if not self._current_type or self._current_id is None:
            return
        if not self._confirm_delete(self._current_type):
            return
        if self._current_type == "story":
            self.story_service.delete_story(self._current_id)
        elif self._current_type == "episode":
            self.story_service.delete_episode(self._current_id)
        elif self._current_type == "chapter":
            self.story_service.delete_chapter(self._current_id)
        elif self._current_type == "verse":
            self.story_service.delete_verse(self._current_id)
        self.refresh()
        self._set_dirty(False)

    def save_current(self):
        if not self._current_type or self._current_id is None:
            return
        title = self.title_input.text().strip()
        body = self.body_view.toPlainText().strip()
        if self._current_type == "story":
            story = self.story_service.repository.get_by_id(self._current_id)
            story.title = title or story.title
            story.subtitle = self.subtitle_input.text().strip() or None
            story.summary = body or None
            self.story_service.repository.update(story)
        elif self._current_type == "episode":
            episode = self.story_service.episode_repo.get_by_id(self._current_id)
            episode.title = title or episode.title
            episode.summary = body or None
            self.story_service.episode_repo.update(episode)
        elif self._current_type == "chapter":
            chapter = self.story_service.chapter_repo.get_by_id(self._current_id)
            chapter.title = title or chapter.title
            chapter.summary = body or None
            self.story_service.chapter_repo.update(chapter)
        elif self._current_type == "verse":
            verse = self.story_service.verse_repo.get_by_id(self._current_id)
            verse.title = title or verse.title
            verse.body = body or None
            self.story_service.verse_repo.update(verse)
        self._restore_selection(self._current_type, self._current_id)
        self._set_dirty(False)
        window = self.window()
        if hasattr(window, "show_status_message"):
            window.show_status_message(self._text_provider("status_saved"))

    def _restore_selection(self, item_type: str, item_id: int):
        self.refresh()
        target_item = self._find_item_in_tree(item_type, item_id)
        if target_item is not None:
            self.tree.setCurrentItem(target_item)

    def _find_item_in_tree(self, item_type: str, item_id: int) -> QTreeWidgetItem | None:
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            if item.data(0, TYPE_ROLE) == item_type and item.data(0, ID_ROLE) == item_id:
                return item
            for i in range(item.childCount()):
                stack.append(item.child(i))
        return None

    def _mark_dirty(self):
        if self._loading:
            return
        self._set_dirty(True)

    def _set_dirty(self, dirty: bool):
        self._dirty = dirty
        self.dirty_label.setText(self._text_provider("status_unsaved") if dirty else "")
        window = self.window()
        if hasattr(window, "update_tab_dirty"):
            window.update_tab_dirty(self, dirty)

    def apply_language(self, text_provider):
        self._text_provider = text_provider
        self.type_title.setText(text_provider("label_type"))
        self.title_title.setText(text_provider("label_title"))
        self.subtitle_title.setText(text_provider("label_subtitle"))
        self.body_title.setText(text_provider("label_summary_body"))
        self.add_story_button.setText(text_provider("button_add_story"))
        self.add_episode_button.setText(text_provider("button_add_episode"))
        self.add_chapter_button.setText(text_provider("button_add_chapter"))
        self.add_verse_button.setText(text_provider("button_add_verse"))
        self.save_button.setText(text_provider("button_save"))
        self.delete_button.setText(text_provider("button_delete"))
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")
        self._sync_add_button_row_height()

    def is_dirty(self) -> bool:
        return self._dirty

    def focus_story(self, story_id: int):
        self.focus_story_node("story", story_id)

    def focus_story_node(self, node_type: str, node_id: int):
        if node_type not in {"story", "episode", "chapter", "verse"}:
            return
        target_item = self._find_item_in_tree(node_type, node_id)
        if target_item is None:
            self.refresh()
            target_item = self._find_item_in_tree(node_type, node_id)
        if target_item is not None:
            self.tree.setCurrentItem(target_item)
