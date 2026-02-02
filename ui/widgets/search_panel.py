from PyQt6.QtCore import Qt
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
    def __init__(self, story_service, chara_service, item_service, parent=None):
        super().__init__(parent)
        self.story_service = story_service
        self.chara_service = chara_service
        self.item_service = item_service

        self.query_input = QLineEdit()
        self.search_button = QPushButton("Search")
        self.search_button.clicked.connect(self._run_search)

        self.keyword_label = QLabel("Keyword")

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.keyword_label)
        top_layout.addWidget(self.query_input, 1)
        top_layout.addWidget(self.search_button)

        self.results_list = QListWidget()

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
        stories = self.story_service.search(keyword)
        charas = self.chara_service.search(keyword)
        items = self.item_service.search(keyword)

        self._add_section("Stories", stories, "title")
        self._add_section("Characters", charas, "name")
        self._add_section("Items", items, "name")

    def _add_section(self, label: str, items: list, attr: str):
        if not items:
            return
        header = QListWidgetItem(f"-- {label} --")
        header.setFlags(header.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        self.results_list.addItem(header)
        for item in items:
            value = getattr(item, attr, "")
            self.results_list.addItem(QListWidgetItem(value))

    def apply_language(self, text_provider):
        self.keyword_label.setText(text_provider("label_keyword"))
        self.search_button.setText(text_provider("button_search"))
