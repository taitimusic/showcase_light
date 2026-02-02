from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class DashboardPanel(QWidget):
    def __init__(self, site_service, story_service, chara_service, media_service, item_service, parent=None):
        super().__init__(parent)
        self.site_service = site_service
        self.story_service = story_service
        self.chara_service = chara_service
        self.media_service = media_service
        self.item_service = item_service
        self._current_site_id = None
        self._text_provider = lambda key: key
        label_width = 120
        button_width = 96
        line_height = 28
        self._dirty = False
        self._loading = False

        self.name_input = QLineEdit()
        self.subtitle_input = QLineEdit()
        self.description_input = QTextEdit()
        self.description_input.setFixedHeight(120)
        self.name_input.setMinimumHeight(line_height)
        self.subtitle_input.setMinimumHeight(line_height)

        self.name_title = QLabel("Name")
        self.name_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.subtitle_title = QLabel("Subtitle")
        self.subtitle_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.description_title = QLabel("Description")
        self.description_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        for label in (self.name_title, self.subtitle_title, self.description_title):
            label.setFixedWidth(label_width)

        self.info_group = QGroupBox("Domain Overview")
        info_form = QFormLayout()
        info_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        info_form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        info_form.setHorizontalSpacing(8)
        info_form.setVerticalSpacing(8)
        info_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        info_form.addRow(self.name_title, self.name_input)
        info_form.addRow(self.subtitle_title, self.subtitle_input)
        info_form.addRow(self.description_title, self.description_input)

        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self._save_current)
        self.save_button.setFixedWidth(button_width)
        self.dirty_label = QLabel("")
        self.name_input.textEdited.connect(self._mark_dirty)
        self.subtitle_input.textEdited.connect(self._mark_dirty)
        self.description_input.textChanged.connect(self._mark_dirty)
        button_row = QHBoxLayout()
        button_row.addWidget(self.dirty_label)
        button_row.addStretch()
        button_row.addWidget(self.save_button)

        info_layout = QVBoxLayout()
        info_layout.addLayout(info_form)
        info_layout.addStretch()
        info_layout.addLayout(button_row)
        self.info_group.setLayout(info_layout)

        self.story_count = QLabel("0")
        self.chara_count = QLabel("0")
        self.media_count = QLabel("0")
        self.item_count = QLabel("0")
        self.story_card = self._build_stat_card("Stories", self.story_count)
        self.chara_card = self._build_stat_card("Characters", self.chara_count)
        self.media_card = self._build_stat_card("Media", self.media_count)
        self.item_card = self._build_stat_card("Items", self.item_count)

        stats_layout = QGridLayout()
        stats_layout.addWidget(self.story_card, 0, 0)
        stats_layout.addWidget(self.chara_card, 0, 1)
        stats_layout.addWidget(self.media_card, 0, 2)
        stats_layout.addWidget(self.item_card, 0, 3)

        layout = QVBoxLayout()
        layout.addWidget(self.info_group)
        layout.addLayout(stats_layout)
        layout.addStretch()
        self.setLayout(layout)

    def _build_stat_card(self, title: str, value_label: QLabel) -> QGroupBox:
        group = QGroupBox(title)
        value_label.setObjectName("statValue")
        box = QVBoxLayout()
        box.addWidget(value_label)
        group.setLayout(box)
        return group

    def on_site_changed(self, site_id: int):
        sites = self.site_service.get_all()
        site = next((s for s in sites if s.id == site_id), None)
        self._current_site_id = site_id if site else None
        if site:
            self._loading = True
            self.name_input.setText(site.name)
            self.subtitle_input.setText(site.subtitle or "")
            self.description_input.setPlainText(site.description or "")
            self._loading = False
            self._set_dirty(False)
        else:
            self._loading = True
            self.name_input.setText("")
            self.subtitle_input.setText("")
            self.description_input.setPlainText("")
            self._loading = False
            self._set_dirty(False)

        self.story_count.setText(str(len(self.story_service.get_all())))
        self.chara_count.setText(str(len(self.chara_service.get_all())))
        self.media_count.setText(str(len(self.media_service.get_all())))
        self.item_count.setText(str(len(self.item_service.get_all())))

    def _save_current(self):
        if self._current_site_id is None:
            return
        site = self.site_service.repository.get_by_id(self._current_site_id)
        if not site:
            return
        site.name = self.name_input.text().strip() or site.name
        site.subtitle = self.subtitle_input.text().strip() or None
        site.description = self.description_input.toPlainText().strip() or None
        self.site_service.repository.update(site)
        self._set_dirty(False)
        QTimer.singleShot(0, self._notify_saved)

    def _notify_saved(self):
        window = self.window()
        if hasattr(window, "show_status_message"):
            window.show_status_message(self._text_provider("status_saved"))

    def save_current(self):
        self._save_current()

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
        self.name_title.setText(text_provider("label_domain_name"))
        self.subtitle_title.setText(text_provider("label_domain_subtitle"))
        self.description_title.setText(text_provider("label_domain_description"))
        self.save_button.setText(text_provider("button_save"))
        self.story_card.setTitle(text_provider("label_stories"))
        self.chara_card.setTitle(text_provider("label_characters"))
        self.media_card.setTitle(text_provider("label_media"))
        self.item_card.setTitle(text_provider("label_items"))
        self.info_group.setTitle(text_provider("group_domain_overview"))
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")

    def is_dirty(self) -> bool:
        return self._dirty
