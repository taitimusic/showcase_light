from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SearchPanel(QWidget):
    result_activated = pyqtSignal(str, int)

    def __init__(self, story_service, chara_service, item_service, media_service, parent=None):
        super().__init__(parent)
        self.story_service = story_service
        self.chara_service = chara_service
        self.item_service = item_service
        self.media_service = media_service

        self.query_input = QLineEdit()
        self.query_input.returnPressed.connect(self._run_search)
        self.search_button = QPushButton("Search")
        self.search_button.clicked.connect(self._run_search)

        self.keyword_label = QLabel("Keyword")
        self._section_labels = {
            "stories": "Stories",
            "episodes": "Episodes",
            "chapters": "Chapters",
            "verses": "Verses",
            "characters": "Characters",
            "items": "Items",
            "media": "Media",
        }

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.keyword_label)
        top_layout.addWidget(self.query_input, 1)
        top_layout.addWidget(self.search_button)

        self.results_list = QListWidget()
        self.results_list.itemDoubleClicked.connect(self._open_result_item)

        layout = QVBoxLayout()
        layout.addLayout(top_layout)
        layout.addWidget(self.results_list)
        self.setLayout(layout)

    def on_site_changed(self, site_id: int):
        self.results_list.clear()

    def _run_search(self):
        keyword = self.query_input.text().strip()
        self.results_list.clear()
        if not keyword:
            return
        hierarchy = self.story_service.search_hierarchy(keyword)
        charas = self.chara_service.search(keyword)
        items = self.item_service.search(keyword)
        media = self.media_service.search(keyword)

        self._add_section(self._section_labels["characters"], charas, "character", "name")
        self._add_section(self._section_labels["items"], items, "item", "name")
        self._add_section(self._section_labels["media"], media, "media", "name")
        self._add_section(self._section_labels["stories"], hierarchy.get("stories", []), "story")
        self._add_section(self._section_labels["episodes"], hierarchy.get("episodes", []), "episode")
        self._add_section(self._section_labels["chapters"], hierarchy.get("chapters", []), "chapter")
        self._add_section(self._section_labels["verses"], hierarchy.get("verses", []), "verse")

    def _add_section(self, label: str, items: list, item_type: str, attr: str | None = None):
        if not items:
            return
        header = QListWidgetItem(f"-- {label} --")
        header.setFlags(header.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        header.setBackground(QColor("#EEF4FF"))
        header.setForeground(QColor("#334155"))
        font = header.font()
        font.setWeight(QFont.Weight.DemiBold)
        header.setFont(font)
        self.results_list.addItem(header)
        for entry in items:
            if attr:
                value = getattr(entry, attr, "")
                entry_id = getattr(entry, "id", None)
            else:
                value = self._format_hierarchy_label(entry)
                entry_id = entry.get("id") if isinstance(entry, dict) else None
            row = QListWidgetItem(value)
            row.setData(Qt.ItemDataRole.UserRole, item_type)
            row.setData(Qt.ItemDataRole.UserRole + 1, entry_id)
            self.results_list.addItem(row)

    def _format_hierarchy_label(self, entry: dict) -> str:
        title = str(entry.get("title", "")).strip()
        path = str(entry.get("path", "")).strip()
        if path:
            return f"{title}  [{path}]"
        return title

    def _open_result_item(self, item: QListWidgetItem):
        item_type = item.data(Qt.ItemDataRole.UserRole)
        item_id = item.data(Qt.ItemDataRole.UserRole + 1)
        if not item_type or item_id is None:
            return
        self.result_activated.emit(str(item_type), int(item_id))

    def apply_language(self, text_provider):
        self.keyword_label.setText(text_provider("label_keyword"))
        self.search_button.setText(text_provider("button_search"))
        self._section_labels = {
            "stories": text_provider("label_stories"),
            "episodes": text_provider("label_episodes"),
            "chapters": text_provider("label_chapters"),
            "verses": text_provider("label_verses"),
            "characters": text_provider("label_characters"),
            "items": text_provider("label_items"),
            "media": text_provider("label_media"),
        }
