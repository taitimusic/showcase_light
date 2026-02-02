import tempfile
from pathlib import Path

from PyQt6.QtCore import QTimer, Qt, QUrl, QSize, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QIcon, QPainter, QPixmap
try:
    from PyQt6.QtSvg import QSvgRenderer
except Exception:  # pragma: no cover - optional dependency
    QSvgRenderer = None
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QInputDialog,
    QPushButton,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QStyle,
)

from ui.dialogs.media_dialog import MediaDialog


class MediaPanel(QWidget):
    media_links_changed = pyqtSignal()
    chara_edit_requested = pyqtSignal(int)

    def __init__(self, media_service, relation_service, chara_service, parent=None):
        super().__init__(parent)
        self.media_service = media_service
        self.relation_service = relation_service
        self.chara_service = chara_service
        self._media_items = []
        self._text_provider = lambda key: key
        self._current_id = None
        self._linked_charas = []
        self._filter_chara_id = None
        self._filter_chara_name = None
        label_width = 120
        button_width = 96
        line_height = 28
        self._dirty = False
        self._loading = False

        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self._show_media)
        self.list_widget.itemDoubleClicked.connect(self._open_media)
        self.list_widget.setIconSize(QSize(48, 48))

        self.add_button = QPushButton("Add Media")
        self.export_button = QPushButton("Export Selected")
        self.filter_label = QLabel("")
        self.clear_filter_button = QPushButton("Clear")
        self.save_button = QPushButton("Save")
        self.save_button.setFixedWidth(button_width)
        self.delete_button = QPushButton("Delete")
        self.delete_button.setFixedWidth(button_width)

        self.name_input = QLineEdit()
        self.type_input = QLineEdit()
        self.file_input = QLineEdit()
        self.meta_view = QTextEdit()
        self.meta_view.setReadOnly(True)
        self.meta_view.setFixedHeight(line_height)
        self.type_input.setReadOnly(True)
        self.file_input.setReadOnly(True)
        for input_field in (self.name_input, self.type_input, self.file_input):
            input_field.setMinimumHeight(line_height)

        self.name_title = QLabel("Name")
        self.name_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.type_title = QLabel("Type")
        self.type_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.file_title = QLabel("Filename")
        self.file_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.meta_title = QLabel("Metadata")
        self.meta_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        for label in (self.name_title, self.type_title, self.file_title, self.meta_title):
            label.setFixedWidth(label_width)

        detail_layout = QFormLayout()
        detail_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        detail_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        detail_layout.setHorizontalSpacing(8)
        detail_layout.setVerticalSpacing(8)
        detail_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        detail_layout.addRow(self.name_title, self.name_input)
        detail_layout.addRow(self.type_title, self.type_input)
        detail_layout.addRow(self.file_title, self.file_input)
        detail_layout.addRow(self.meta_title, self.meta_view)

        self.linked_title = QLabel("Linked Characters")
        self.linked_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.linked_list = QListWidget()
        self.linked_list.setFixedHeight(line_height * 2)
        self.linked_list.currentRowChanged.connect(self._update_link_buttons)
        self.linked_list.itemDoubleClicked.connect(self._open_chara_editor)
        self.linked_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.linked_list.customContextMenuRequested.connect(self._show_chara_context_menu)

        self.link_chara_button = QPushButton("Link Character")
        self.unlink_chara_button = QPushButton("Unlink")
        link_buttons = QHBoxLayout()
        link_buttons.addWidget(self.link_chara_button)
        link_buttons.addWidget(self.unlink_chara_button)
        link_buttons.addStretch()

        detail_widget = QWidget()
        detail_container = QVBoxLayout()
        detail_container.setContentsMargins(0, 0, 0, 0)
        detail_container.addLayout(detail_layout)
        linked_container = QWidget()
        linked_container_layout = QVBoxLayout()
        linked_container_layout.setContentsMargins(0, 0, 0, 0)
        linked_container_layout.addWidget(self.linked_list)
        linked_container_layout.addLayout(link_buttons)
        linked_container.setLayout(linked_container_layout)
        detail_layout.addRow(self.linked_title, linked_container)
        detail_container.addStretch()
        footer_row = QHBoxLayout()
        self.dirty_label = QLabel("")
        footer_row.addWidget(self.dirty_label)
        footer_row.addStretch()
        footer_row.addWidget(self.delete_button)
        footer_row.addWidget(self.save_button)
        detail_container.addLayout(footer_row)
        detail_widget.setLayout(detail_container)

        self.add_button.clicked.connect(self._add_media)
        self.export_button.clicked.connect(self._export_selected)
        self.clear_filter_button.clicked.connect(self.clear_character_filter)
        self.save_button.clicked.connect(self.save_current)
        self.delete_button.clicked.connect(self._delete_current)
        self.link_chara_button.clicked.connect(self._link_character)
        self.unlink_chara_button.clicked.connect(self._unlink_character)
        self.name_input.textEdited.connect(self._mark_dirty)
        self.meta_view.textChanged.connect(self._mark_dirty)

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.add_button)
        top_layout.addWidget(self.export_button)
        top_layout.addStretch()
        top_layout.addWidget(self.filter_label)
        top_layout.addWidget(self.clear_filter_button)

        layout = QVBoxLayout()
        layout.addLayout(top_layout)
        layout.addWidget(self.list_widget, 2)
        layout.addWidget(detail_widget, 1)
        self.setLayout(layout)
        self._update_filter_ui()
        self.delete_button.setEnabled(False)

    def on_site_changed(self, site_id: int):
        self.clear_character_filter()
        self.refresh()

    def refresh(self):
        if self._filter_chara_id is None:
            self._media_items = self.media_service.get_all()
        else:
            media_ids = self.relation_service.get_media_ids_for_chara(self._filter_chara_id)
            if media_ids:
                self._media_items = self.media_service.repository.get_by_ids(media_ids)
                self._media_items.sort(key=lambda media: media.name.lower())
            else:
                self._media_items = []
        self.list_widget.clear()
        for media in self._media_items:
            label = f"{media.name} ({self._format_extension(media)})"
            entry = QListWidgetItem(label)
            entry.setData(256, media.id)
            icon = self._build_media_icon(media.id, media.media_type)
            if icon:
                entry.setIcon(icon)
            self.list_widget.addItem(entry)
        if self._media_items:
            self.list_widget.setCurrentRow(0)
        else:
            self._show_media(-1)

    def _show_media(self, index: int):
        if 0 <= index < len(self._media_items):
            media = self._media_items[index]
            self._loading = True
            self._current_id = media.id
            self.name_input.setText(media.name)
            self.type_input.setText(media.media_type)
            self.file_input.setText(media.original_filename or "")
            self.meta_view.setPlainText(media.metadata_json or "")
            self.meta_view.setReadOnly(False)
            self._loading = False
            self._set_dirty(False)
            self._refresh_linked_charas()
            self._update_link_controls(True)
            self.delete_button.setEnabled(True)
            return
        self._loading = True
        self._current_id = None
        self.name_input.setText("")
        self.type_input.setText("")
        self.file_input.setText("")
        self.meta_view.setPlainText("")
        self.meta_view.setReadOnly(True)
        self._loading = False
        self._set_dirty(False)
        self._refresh_linked_charas()
        self._update_link_controls(False)
        self.delete_button.setEnabled(False)

    def _format_extension(self, media) -> str:
        extension = (media.file_extension or "").strip()
        if not extension and media.original_filename:
            extension = Path(media.original_filename).suffix
        extension = extension.lstrip(".").lower()
        return extension or "file"

    def _add_media(self):
        dialog = MediaDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["file_path"] and values["name"]:
                self.media_service.register_media(**values)
                self.refresh()

    def apply_language(self, text_provider):
        self._text_provider = text_provider
        self.name_title.setText(text_provider("label_name"))
        self.type_title.setText(text_provider("label_type"))
        self.file_title.setText(text_provider("label_filename"))
        self.meta_title.setText(text_provider("label_metadata"))
        self.add_button.setText(text_provider("button_add_media"))
        self.export_button.setText(text_provider("button_export_selected"))
        self.save_button.setText(text_provider("button_save"))
        self.delete_button.setText(text_provider("button_delete"))
        self.clear_filter_button.setText(text_provider("button_clear_filter"))
        self.linked_title.setText(text_provider("label_linked_characters"))
        self.link_chara_button.setText(text_provider("button_link_character"))
        self.unlink_chara_button.setText(text_provider("button_unlink"))
        self._update_filter_ui()
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")

    def set_character_filter(self, chara_id: int | None, chara_name: str | None = None):
        self._filter_chara_id = chara_id
        self._filter_chara_name = chara_name
        self._update_filter_ui()
        self.refresh()

    def clear_character_filter(self):
        self.set_character_filter(None, None)

    def _update_filter_ui(self):
        if self._filter_chara_id is None:
            self.filter_label.setText("")
            self.clear_filter_button.setVisible(False)
            return
        label = self._text_provider("label_media_filter")
        name = self._filter_chara_name or ""
        self.filter_label.setText(f"{label}: {name}".strip())
        self.clear_filter_button.setVisible(True)

    def _refresh_linked_charas(self):
        self._linked_charas = []
        self.linked_list.clear()
        if not self._current_id:
            return
        chara_ids = self.relation_service.get_chara_ids_for_media(self._current_id)
        if not chara_ids:
            return
        self._linked_charas = self.chara_service.repository.get_by_ids(chara_ids)
        self._linked_charas.sort(key=lambda chara: chara.name.lower())
        for chara in self._linked_charas:
            item = QListWidgetItem(chara.name)
            item.setData(256, chara.id)
            self.linked_list.addItem(item)
        self._update_link_buttons(self.linked_list.currentRow())

    def _update_link_controls(self, enabled: bool):
        self.link_chara_button.setEnabled(enabled)
        self.unlink_chara_button.setEnabled(False)
        if not enabled:
            self.linked_list.clear()

    def _update_link_buttons(self, index: int):
        if not self._current_id:
            self.unlink_chara_button.setEnabled(False)
            return
        self.unlink_chara_button.setEnabled(0 <= index < len(self._linked_charas))

    def _open_chara_editor(self, item: QListWidgetItem):
        chara_id = item.data(256)
        if chara_id is None:
            return
        self.chara_edit_requested.emit(chara_id)

    def _show_chara_context_menu(self, pos):
        item = self.linked_list.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        action = menu.addAction(self._text_provider("action_edit_character"))
        if menu.exec(self.linked_list.viewport().mapToGlobal(pos)) == action:
            self._open_chara_editor(item)

    def _link_character(self):
        if not self._current_id:
            return
        charas = self.chara_service.get_all()
        if not charas:
            QMessageBox.information(
                self,
                self._text_provider("info_no_characters_title"),
                self._text_provider("info_no_characters_body"),
            )
            return
        options = [chara.name for chara in charas]
        choice, ok = QInputDialog.getItem(
            self,
            self._text_provider("dialog_link_character"),
            self._text_provider("label_characters"),
            options,
            0,
            False,
        )
        if not ok or not choice:
            return
        selected_index = options.index(choice)
        chara = charas[selected_index]
        self.relation_service.link_media_to_chara(chara.id, self._current_id)
        self._refresh_linked_charas()
        self.media_links_changed.emit()

    def _confirm_unlink(self) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_unlink_title"))
        message.setText(self._text_provider("confirm_unlink_character_body"))
        remove_button = message.addButton(
            self._text_provider("button_unlink"),
            QMessageBox.ButtonRole.DestructiveRole,
        )
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        return message.clickedButton() == remove_button

    def _unlink_character(self):
        if not self._current_id:
            return
        index = self.linked_list.currentRow()
        if not (0 <= index < len(self._linked_charas)):
            return
        if not self._confirm_unlink():
            return
        chara = self._linked_charas[index]
        self.relation_service.unlink_media_from_chara(chara.id, self._current_id)
        self._refresh_linked_charas()
        self.media_links_changed.emit()

    def _confirm_delete(self) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_delete_title"))
        message.setText(self._text_provider("confirm_delete_media_body"))
        delete_button = message.addButton(
            self._text_provider("button_delete"),
            QMessageBox.ButtonRole.DestructiveRole,
        )
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        return message.clickedButton() == delete_button

    def _delete_current(self):
        if self._current_id is None:
            return
        if not self._confirm_delete():
            return
        for chara_id in self.relation_service.get_chara_ids_for_media(self._current_id):
            self.relation_service.unlink_media_from_chara(chara_id, self._current_id)
        self.media_service.delete_media(self._current_id)
        self.refresh()
        self._set_dirty(False)
        self.media_links_changed.emit()

    def _export_selected(self):
        current = self.list_widget.currentRow()
        if current < 0 or current >= len(self._media_items):
            return
        media = self._media_items[current]
        output_dir = QFileDialog.getExistingDirectory(self, "Select Export Folder")
        if output_dir:
            self.media_service.export_file(media.id, output_dir)

    def _open_media(self, item: QListWidgetItem):
        row = self.list_widget.row(item)
        if row < 0 or row >= len(self._media_items):
            return
        media = self._media_items[row]
        temp_dir = tempfile.gettempdir()
        file_path = self.media_service.export_file(media.id, temp_dir)
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))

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

    def save_current(self):
        if self._current_id is None:
            return
        media = self.media_service.repository.get_by_id(self._current_id)
        if not media:
            return
        media.name = self.name_input.text().strip() or media.name
        media.metadata_json = self.meta_view.toPlainText().strip() or None
        self.media_service.repository.update(media)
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

    def is_dirty(self) -> bool:
        return self._dirty

    def focus_media(self, media_id: int):
        for index, media in enumerate(self._media_items):
            if media.id == media_id:
                self.list_widget.setCurrentRow(index)
                return
