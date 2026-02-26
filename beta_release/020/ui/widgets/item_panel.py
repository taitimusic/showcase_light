from pathlib import Path

from PyQt6.QtCore import QTimer, Qt, QSize, pyqtSignal
from PyQt6.QtGui import QIcon, QPainter, QPixmap
try:
    from PyQt6.QtSvg import QSvgRenderer
except Exception:  # pragma: no cover - optional dependency
    QSvgRenderer = None
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QLineEdit,
    QSplitter,
    QStyle,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.dialogs.item_dialog import ItemDialog


class ItemPanel(QWidget):
    media_edit_requested = pyqtSignal(int)

    def __init__(self, item_service, media_service, relation_service, parent=None):
        super().__init__(parent)
        self.item_service = item_service
        self.media_service = media_service
        self.relation_service = relation_service
        self._items = []
        self._text_provider = lambda key: key
        self._current_id = None
        self._linked_media = []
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
        self.link_media_button = QPushButton("Link Media")
        self.unlink_media_button = QPushButton("Unlink")
        self.link_media_button.setMinimumWidth(120)
        self.unlink_media_button.setMinimumWidth(120)
        self.link_media_button.setEnabled(False)
        self.unlink_media_button.setEnabled(False)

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
        self.linked_media_title = QLabel("Linked Media")
        self.linked_media_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.linked_media_title.setFixedWidth(label_width)

        self.linked_media_list = QListWidget()
        self.linked_media_list.setFixedHeight(line_height * 4)
        self.linked_media_list.setIconSize(QSize(48, 48))
        self.linked_media_list.currentRowChanged.connect(self._update_unlink_button)
        self.linked_media_list.itemDoubleClicked.connect(self._open_media_editor)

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

        linked_container = QWidget()
        linked_container_layout = QVBoxLayout()
        linked_container_layout.setContentsMargins(0, 0, 0, 0)
        linked_container_layout.addWidget(self.linked_media_list)
        media_buttons = QHBoxLayout()
        media_buttons.addWidget(self.link_media_button)
        media_buttons.addWidget(self.unlink_media_button)
        media_buttons.addStretch()
        linked_container_layout.addLayout(media_buttons)
        linked_container.setLayout(linked_container_layout)
        detail_layout.addRow(self.linked_media_title, linked_container)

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
        self.link_media_button.clicked.connect(self._link_existing_media)
        self.unlink_media_button.clicked.connect(self._unlink_media)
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
            self._update_link_controls(True)
            self._refresh_linked_media()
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
        self._refresh_linked_media()
        self._update_link_controls(False)

    def _open_add_dialog(self):
        dialog = ItemDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["name"]:
                self.item_service.create_item(**values)
                self.refresh()

    def _link_existing_media(self):
        if self._current_id is None:
            return
        media_items = self.media_service.get_all()
        if not media_items:
            QMessageBox.information(
                self,
                self._text_provider("info_no_media_title"),
                self._text_provider("info_no_media_body"),
            )
            return
        linked_ids = set(self.relation_service.get_media_ids_for_item(self._current_id))
        candidates = [media for media in media_items if media.id not in linked_ids]
        if not candidates:
            QMessageBox.information(
                self,
                self._text_provider("info_no_media_title"),
                self._text_provider("info_no_media_body"),
            )
            return

        options = [f"{media.name} ({media.media_type}) [#{media.id}]" for media in candidates]
        choice, ok = QInputDialog.getItem(
            self,
            self._text_provider("dialog_link_media"),
            self._text_provider("label_media"),
            options,
            0,
            False,
        )
        if not ok or not choice:
            return

        selected_index = options.index(choice)
        media = candidates[selected_index]
        try:
            self.relation_service.link_media_to_item(self._current_id, media.id)
        except Exception as exc:
            QMessageBox.warning(self, self._text_provider("dialog_link_media"), str(exc))
            return
        self._refresh_linked_media()

        window = self.window()
        if hasattr(window, "show_status_message"):
            window.show_status_message(self._text_provider("status_saved"))

    def _confirm_unlink_media(self) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_unlink_title"))
        message.setText(self._text_provider("confirm_unlink_item_media_body"))
        remove_button = message.addButton(
            self._text_provider("button_unlink"),
            QMessageBox.ButtonRole.DestructiveRole,
        )
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        return message.clickedButton() == remove_button

    def _unlink_media(self):
        if self._current_id is None:
            return
        index = self.linked_media_list.currentRow()
        if not (0 <= index < len(self._linked_media)):
            return
        if not self._confirm_unlink_media():
            return
        media = self._linked_media[index]
        self.relation_service.unlink_media_from_item(self._current_id, media.id)
        self._refresh_linked_media()
        window = self.window()
        if hasattr(window, "show_status_message"):
            window.show_status_message(self._text_provider("status_saved"))

    def _open_media_editor(self, item: QListWidgetItem):
        media_id = item.data(256)
        if media_id is None:
            return
        self.media_edit_requested.emit(media_id)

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

    def _refresh_linked_media(self):
        self._linked_media = []
        self.linked_media_list.clear()
        if self._current_id is None:
            return
        media_ids = self.relation_service.get_media_ids_for_item(self._current_id)
        if not media_ids:
            return
        self._linked_media = self.media_service.repository.get_by_ids(media_ids)
        self._linked_media.sort(key=lambda media: media.name.lower())
        for media in self._linked_media:
            label = f"{media.name} ({self._format_extension(media)})"
            item = QListWidgetItem(label)
            item.setData(256, media.id)
            icon = self._build_media_icon(media.id, media.media_type)
            if icon:
                item.setIcon(icon)
            self.linked_media_list.addItem(item)
        self._update_unlink_button(self.linked_media_list.currentRow())

    def _format_extension(self, media) -> str:
        extension = (media.file_extension or "").strip()
        if not extension and media.original_filename:
            extension = Path(media.original_filename).suffix
        extension = extension.lstrip(".").lower()
        return extension or "file"

    def _build_media_icon(self, media_id: int, media_type: str | None) -> QIcon | None:
        data = self.media_service.get_thumbnail_bytes(media_id)
        if data:
            pixmap = QPixmap()
            if pixmap.loadFromData(data):
                pixmap = pixmap.scaled(
                    QSize(48, 48),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                return QIcon(pixmap)
        icon = self._load_svg_icon(media_type)
        if icon:
            return icon
        style = self.style()
        if media_type in ("music", "voice"):
            return style.standardIcon(QStyle.StandardPixmap.SP_MediaVolume)
        if media_type == "video":
            return style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay)
        return style.standardIcon(QStyle.StandardPixmap.SP_FileIcon)

    def _load_svg_icon(self, media_type: str | None) -> QIcon | None:
        if QSvgRenderer is None:
            return None
        icon_map = {
            "music": "music_icon.svg",
            "voice": "music_icon.svg",
            "video": "video_icon.svg",
            "image": "image_icon.svg",
            "document": "document_icon.svg",
        }
        filename = icon_map.get(media_type or "document")
        icon_path = Path(__file__).resolve().parents[1] / "resources" / "icons" / filename
        if not icon_path.exists():
            return None
        renderer = QSvgRenderer(str(icon_path))
        if not renderer.isValid():
            return None
        size = QSize(48, 48)
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        return QIcon(pixmap)

    def _update_link_controls(self, enabled: bool):
        self.link_media_button.setEnabled(enabled)
        if not enabled:
            self.unlink_media_button.setEnabled(False)
            self._linked_media = []
            self.linked_media_list.clear()
            return
        self._update_unlink_button(self.linked_media_list.currentRow())

    def _update_unlink_button(self, index: int):
        if self._current_id is None:
            self.unlink_media_button.setEnabled(False)
            return
        self.unlink_media_button.setEnabled(0 <= index < len(self._linked_media))

    def focus_item(self, item_id: int):
        for index, item in enumerate(self._items):
            if item.id == item_id:
                self.list_widget.setCurrentRow(index)
                return
        self.refresh()
        for index, item in enumerate(self._items):
            if item.id == item_id:
                self.list_widget.setCurrentRow(index)
                return

    def apply_language(self, text_provider):
        self._text_provider = text_provider
        self.name_title.setText(text_provider("label_name"))
        self.url_title.setText(text_provider("label_url"))
        self.platform_title.setText(text_provider("label_platform"))
        self.price_title.setText(text_provider("label_price"))
        self.description_title.setText(text_provider("label_description"))
        self.linked_media_title.setText(text_provider("label_linked_media"))
        self.add_button.setText(text_provider("button_add_item"))
        self.link_media_button.setText(text_provider("dialog_link_media"))
        self.unlink_media_button.setText(text_provider("button_unlink"))
        self.save_button.setText(text_provider("button_save"))
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")

    def is_dirty(self) -> bool:
        return self._dirty
