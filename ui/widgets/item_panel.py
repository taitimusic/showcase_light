from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QLineEdit,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.dialogs.item_dialog import ItemDialog


class ItemPanel(QWidget):
    def __init__(self, item_service, parent=None):
        super().__init__(parent)
        self.item_service = item_service
        self._items = []
        self._text_provider = lambda key: key
        self._current_id = None
        label_width = 120
        button_width = 96
        line_height = 28
        self._dirty = False
        self._loading = False

        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self._show_item)

        self.add_button = QPushButton("Add Item")
        self.save_button = QPushButton("Save")
        self.save_button.setFixedWidth(button_width)

        self.name_input = QLineEdit()
        self.url_input = QLineEdit()
        self.platform_input = QLineEdit()
        self.price_input = QLineEdit()
        self.description_view = QTextEdit()
        self.description_view.setReadOnly(True)
        self.description_view.setFixedHeight(180)
        for input_field in (
            self.name_input,
            self.url_input,
            self.platform_input,
            self.price_input,
        ):
            input_field.setMinimumHeight(line_height)

        self.name_title = QLabel("Name")
        self.name_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.url_title = QLabel("URL")
        self.url_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.platform_title = QLabel("Platform")
        self.platform_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.price_title = QLabel("Price")
        self.price_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.description_title = QLabel("Description")
        self.description_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        for label in (
            self.name_title,
            self.url_title,
            self.platform_title,
            self.price_title,
            self.description_title,
        ):
            label.setFixedWidth(label_width)

        detail_layout = QFormLayout()
        detail_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        detail_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        detail_layout.setHorizontalSpacing(8)
        detail_layout.setVerticalSpacing(8)
        detail_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        detail_layout.addRow(self.name_title, self.name_input)
        detail_layout.addRow(self.url_title, self.url_input)
        detail_layout.addRow(self.platform_title, self.platform_input)
        detail_layout.addRow(self.price_title, self.price_input)
        detail_layout.addRow(self.description_title, self.description_view)

        detail_widget = QWidget()
        detail_container = QVBoxLayout()
        detail_container.setContentsMargins(0, 0, 0, 0)
        detail_container.addLayout(detail_layout)
        detail_container.addStretch()
        footer_row = QHBoxLayout()
        self.dirty_label = QLabel("")
        footer_row.addWidget(self.dirty_label)
        footer_row.addStretch()
        footer_row.addWidget(self.save_button)
        detail_container.addLayout(footer_row)
        detail_widget.setLayout(detail_container)

        splitter = QSplitter()
        splitter.addWidget(self.list_widget)
        splitter.addWidget(detail_widget)
        splitter.setStretchFactor(1, 1)

        self.add_button.clicked.connect(self._open_add_dialog)
        self.save_button.clicked.connect(self.save_current)
        for input_field in (
            self.name_input,
            self.url_input,
            self.platform_input,
            self.price_input,
        ):
            input_field.textEdited.connect(self._mark_dirty)
        self.description_view.textChanged.connect(self._mark_dirty)

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.add_button)
        top_layout.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(top_layout)
        layout.addWidget(splitter)
        self.setLayout(layout)

    def on_site_changed(self, site_id: int):
        self.refresh()

    def refresh(self):
        self._items = self.item_service.get_all()
        self.list_widget.clear()
        for item in self._items:
            entry = QListWidgetItem(item.name)
            entry.setData(256, item.id)
            self.list_widget.addItem(entry)
        if self._items:
            self.list_widget.setCurrentRow(0)
        else:
            self._show_item(-1)

    def _show_item(self, index: int):
        if 0 <= index < len(self._items):
            item = self._items[index]
            self._loading = True
            self._current_id = item.id
            self.name_input.setText(item.name)
            self.url_input.setText(item.url or "")
            self.platform_input.setText(item.platform or "")
            self.price_input.setText(item.price or "")
            self.description_view.setPlainText(item.description or "")
            self.description_view.setReadOnly(False)
            self._loading = False
            self._set_dirty(False)
            return
        self._loading = True
        self._current_id = None
        self.name_input.setText("")
        self.url_input.setText("")
        self.platform_input.setText("")
        self.price_input.setText("")
        self.description_view.setPlainText("")
        self.description_view.setReadOnly(True)
        self._loading = False
        self._set_dirty(False)

    def _open_add_dialog(self):
        dialog = ItemDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["name"]:
                self.item_service.create_item(**values)
                self.refresh()

    def save_current(self):
        if self._current_id is None:
            return
        item = self.item_service.repository.get_by_id(self._current_id)
        if not item:
            return
        item.name = self.name_input.text().strip() or item.name
        item.url = self.url_input.text().strip() or None
        item.platform = self.platform_input.text().strip() or None
        item.price = self.price_input.text().strip() or None
        item.description = self.description_view.toPlainText().strip() or None
        self.item_service.repository.update(item)
        self._set_dirty(False)
        QTimer.singleShot(0, self._notify_saved)

    def _notify_saved(self):
        window = self.window()
        if hasattr(window, "show_status_message"):
            window.show_status_message(self._text_provider("status_saved"))
        self.refresh()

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
        self.name_title.setText(text_provider("label_name"))
        self.url_title.setText(text_provider("label_url"))
        self.platform_title.setText(text_provider("label_platform"))
        self.price_title.setText(text_provider("label_price"))
        self.description_title.setText(text_provider("label_description"))
        self.add_button.setText(text_provider("button_add_item"))
        self.save_button.setText(text_provider("button_save"))
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")

    def is_dirty(self) -> bool:
        return self._dirty
