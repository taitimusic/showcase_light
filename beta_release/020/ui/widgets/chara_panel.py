from pathlib import Path

from PyQt6.QtCore import QTimer, Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QPainter, QPixmap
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
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QStyle,
)

from ui.dialogs.chara_dialog import CharaDialog
from ui.dialogs.media_dialog import MediaDialog
from utils.ffmpeg_locator import ffmpeg_available
from utils.media_processor import MediaProcessor


class CharaPanel(QWidget):
    chara_selection_changed = pyqtSignal(object)
    chara_media_changed = pyqtSignal()
    media_edit_requested = pyqtSignal(int)

    def __init__(self, chara_service, media_service, relation_service, parent=None):
        super().__init__(parent)
        self.chara_service = chara_service
        self.media_service = media_service
        self.relation_service = relation_service
        self._charas = []
        self._text_provider = lambda key: key
        self._current_id = None
        self._linked_media = []
        label_width = 120
        button_width = 96
        line_height = 28
        self._dirty = False
        self._loading = False

        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self._show_chara)

        self.add_button = QPushButton("Add Character")
        self.save_button = QPushButton("Save")
        self.save_button.setFixedWidth(button_width)
        self.delete_button = QPushButton("Delete")
        self.delete_button.setFixedWidth(button_width)
        self.add_media_button = QPushButton("Add Media")
        self.link_media_button = QPushButton("Link Existing")
        self.unlink_media_button = QPushButton("Unlink")
        for button in (self.add_media_button, self.link_media_button, self.unlink_media_button):
            button.setMinimumWidth(120)

        self.name_input = QLineEdit()
        self.description_view = QTextEdit()
        self.description_view.setReadOnly(True)
        self.description_view.setFixedHeight(180)
        self.name_input.setMinimumHeight(line_height)

        self.name_title = QLabel("Name")
        self.name_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.description_title = QLabel("Description")
        self.description_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        for label in (self.name_title, self.description_title):
            label.setFixedWidth(label_width)

        detail_layout = QFormLayout()
        detail_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        detail_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        detail_layout.setHorizontalSpacing(16)
        detail_layout.setVerticalSpacing(8)
        detail_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        detail_layout.addRow(self.name_title, self.name_input)
        detail_layout.addRow(self.description_title, self.description_view)

        self.media_title = QLabel("Linked Media")
        self.media_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.media_list = QListWidget()
        self.media_list.setFixedHeight(160)
        self.media_list.setIconSize(QSize(48, 48))
        self.media_list.currentRowChanged.connect(self._update_media_buttons)
        self.media_list.itemDoubleClicked.connect(self._open_media_editor)
        self.media_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.media_list.customContextMenuRequested.connect(self._show_media_context_menu)

        media_buttons = QHBoxLayout()
        media_buttons.addWidget(self.add_media_button)
        media_buttons.addWidget(self.link_media_button)
        media_buttons.addWidget(self.unlink_media_button)
        media_buttons.addStretch()

        media_container = QWidget()
        media_container_layout = QVBoxLayout()
        media_container_layout.setContentsMargins(0, 0, 0, 0)
        media_container_layout.addWidget(self.media_list)
        media_container_layout.addLayout(media_buttons)
        media_container.setLayout(media_container_layout)

        detail_widget = QWidget()
        detail_container = QVBoxLayout()
        detail_container.setContentsMargins(0, 0, 0, 0)
        detail_container.addLayout(detail_layout)
        detail_layout.addRow(self.media_title, media_container)
        detail_container.addStretch()
        footer_row = QHBoxLayout()
        self.dirty_label = QLabel("")
        footer_row.addWidget(self.dirty_label)
        footer_row.addStretch()
        footer_row.addWidget(self.delete_button)
        footer_row.addWidget(self.save_button)
        detail_container.addLayout(footer_row)
        detail_widget.setLayout(detail_container)

        splitter = QSplitter()
        splitter.addWidget(self.list_widget)
        splitter.addWidget(detail_widget)
        splitter.setStretchFactor(1, 1)

        self.add_button.clicked.connect(self._open_add_dialog)
        self.save_button.clicked.connect(self.save_current)
        self.delete_button.clicked.connect(self._delete_current)
        self.add_media_button.clicked.connect(self._add_media)
        self.link_media_button.clicked.connect(self._link_existing_media)
        self.unlink_media_button.clicked.connect(self._unlink_media)
        self.name_input.textEdited.connect(self._mark_dirty)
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
        self._charas = self.chara_service.get_all()
        self.list_widget.clear()
        for chara in self._charas:
            item = QListWidgetItem(chara.name)
            item.setData(256, chara.id)
            self.list_widget.addItem(item)
        if self._charas:
            self.list_widget.setCurrentRow(0)
        else:
            self._show_chara(-1)

    def _show_chara(self, index: int):
        if 0 <= index < len(self._charas):
            chara = self._charas[index]
            self._loading = True
            self._current_id = chara.id
            self.name_input.setText(chara.name)
            self.description_view.setPlainText(chara.description or "")
            self.description_view.setReadOnly(False)
            self._loading = False
            self._set_dirty(False)
            self._update_delete_button(True)
            self._refresh_linked_media()
            self._update_media_controls(True)
            self.chara_selection_changed.emit({"id": chara.id, "name": chara.name})
            return
        self._loading = True
        self._current_id = None
        self.name_input.setText("")
        self.description_view.setPlainText("")
        self.description_view.setReadOnly(True)
        self._loading = False
        self._set_dirty(False)
        self._update_delete_button(False)
        self._refresh_linked_media()
        self._update_media_controls(False)
        self.chara_selection_changed.emit(None)

    def _open_add_dialog(self):
        dialog = CharaDialog(self._text_provider, self)
        if dialog.exec():
            values = dialog.get_values()
            if values["name"]:
                self.chara_service.create_chara(**values)
                self.refresh()

    def save_current(self):
        if self._current_id is None:
            return
        chara = self.chara_service.repository.get_by_id(self._current_id)
        if not chara:
            return
        chara.name = self.name_input.text().strip() or chara.name
        chara.description = self.description_view.toPlainText().strip() or None
        self.chara_service.repository.update(chara)
        self._set_dirty(False)
        QTimer.singleShot(0, self._notify_saved)

    def _update_delete_button(self, enabled: bool):
        self.delete_button.setEnabled(enabled)

    def _update_media_controls(self, enabled: bool):
        for button in (self.add_media_button, self.link_media_button, self.unlink_media_button):
            button.setEnabled(enabled)
        if not enabled:
            self.media_list.clear()

    def _update_media_buttons(self, index: int):
        if not self._current_id:
            self.unlink_media_button.setEnabled(False)
            return
        self.unlink_media_button.setEnabled(0 <= index < len(self._linked_media))

    def _confirm_delete(self) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_delete_title"))
        message.setText(self._text_provider("confirm_delete_character_body"))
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
        for media_id in self.relation_service.get_media_ids_for_chara(self._current_id):
            self.relation_service.unlink_media_from_chara(self._current_id, media_id)
        self.chara_service.delete_chara(self._current_id)
        self.refresh()
        self._set_dirty(False)
        self.chara_media_changed.emit()

    def _refresh_linked_media(self):
        self._linked_media = []
        self.media_list.clear()
        if not self._current_id:
            return
        media_ids = self.relation_service.get_media_ids_for_chara(self._current_id)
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
            self.media_list.addItem(item)
        self._update_media_buttons(self.media_list.currentRow())

    def refresh_linked_media(self):
        self._refresh_linked_media()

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

    def _open_media_editor(self, item: QListWidgetItem):
        media_id = item.data(256)
        if media_id is None:
            return
        self.media_edit_requested.emit(media_id)

    def _show_media_context_menu(self, pos):
        item = self.media_list.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        action = menu.addAction(self._text_provider("action_edit_media"))
        if menu.exec(self.media_list.viewport().mapToGlobal(pos)) == action:
            self._open_media_editor(item)

    def _add_media(self):
        if not self._current_id:
            return
        dialog = MediaDialog(self._text_provider, self)
        if not dialog.exec():
            return
        values = dialog.get_values()
        if not values["file_path"] or not values["name"]:
            return
        processor = MediaProcessor()
        file_info = processor.get_file_info(values["file_path"])
        media_type = values["media_type"] or file_info["media_type"]
        media = self.media_service.register_media(**values)
        if media_type == "video" and not ffmpeg_available():
            QMessageBox.information(
                self,
                "ffmpeg not available",
                "ffmpeg was not found, so video thumbnails and metadata were skipped.",
            )
        self.relation_service.link_media_to_chara(self._current_id, media.id)
        self._refresh_linked_media()
        self.chara_media_changed.emit()

    def _link_existing_media(self):
        if not self._current_id:
            return
        media_items = self.media_service.get_all()
        if not media_items:
            QMessageBox.information(
                self,
                self._text_provider("info_no_media_title"),
                self._text_provider("info_no_media_body"),
            )
            return
        options = [f"{media.name} ({media.media_type})" for media in media_items]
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
        media = media_items[selected_index]
        self.relation_service.link_media_to_chara(self._current_id, media.id)
        self._refresh_linked_media()
        self.chara_media_changed.emit()

    def _confirm_unlink(self) -> bool:
        message = QMessageBox(self)
        message.setWindowTitle(self._text_provider("confirm_unlink_title"))
        message.setText(self._text_provider("confirm_unlink_media_body"))
        remove_button = message.addButton(
            self._text_provider("button_unlink"),
            QMessageBox.ButtonRole.DestructiveRole,
        )
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        return message.clickedButton() == remove_button

    def _unlink_media(self):
        if not self._current_id:
            return
        index = self.media_list.currentRow()
        if not (0 <= index < len(self._linked_media)):
            return
        if not self._confirm_unlink():
            return
        media = self._linked_media[index]
        self.relation_service.unlink_media_from_chara(self._current_id, media.id)
        self._refresh_linked_media()
        self.chara_media_changed.emit()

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
        self.description_title.setText(text_provider("label_description"))
        self.media_title.setText(text_provider("label_linked_media"))
        self.add_button.setText(text_provider("button_add_character"))
        self.save_button.setText(text_provider("button_save"))
        self.delete_button.setText(text_provider("button_delete"))
        self.add_media_button.setText(text_provider("button_add_media"))
        self.link_media_button.setText(text_provider("button_link_media"))
        self.unlink_media_button.setText(text_provider("button_unlink"))
        self.dirty_label.setText(text_provider("status_unsaved") if self._dirty else "")

    def is_dirty(self) -> bool:
        return self._dirty

    def focus_chara(self, chara_id: int):
        for index, chara in enumerate(self._charas):
            if chara.id == chara_id:
                self.list_widget.setCurrentRow(index)
                return
