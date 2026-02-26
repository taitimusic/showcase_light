from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config import EXPORT_DIR
from ui.dialogs.domain_dialog import DomainDialog
from ui.dialogs.export_dialog import ExportDialog
from ui.dialogs.settings_dialog import SettingsDialog
from ui.translator import language_options, translate
from ui.widgets.chara_panel import CharaPanel
from ui.widgets.dashboard_panel import DashboardPanel
from ui.widgets.domain_selector import DomainSelector
from ui.widgets.item_panel import ItemPanel
from ui.widgets.media_panel import MediaPanel
from ui.widgets.search_panel import SearchPanel
from ui.widgets.story_panel import StoryPanel


class MainWindow(QMainWindow):
    def __init__(self, services, context, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Showcase")
        self.resize(1200, 800)

        self.services = services
        self.context = context

        self.domain_selector = DomainSelector()
        self.domain_selector.site_changed.connect(self._handle_site_change)
        self.domain_selector.add_clicked.connect(self._open_domain_dialog)

        self.dashboard_panel = DashboardPanel(
            services["site"],
            services["story"],
            services["chara"],
            services["media"],
            services["item"],
        )
        self.story_panel = StoryPanel(services["story"])
        self.chara_panel = CharaPanel(services["chara"], services["media"], services["relation"])
        self.media_panel = MediaPanel(
            services["media"], services["relation"], services["chara"], services["item"]
        )
        self.item_panel = ItemPanel(services["item"], services["media"], services["relation"])
        self.search_panel = SearchPanel(
            services["story"], services["chara"], services["item"], services["media"]
        )

        self._build_menu()

        self.chara_panel.chara_selection_changed.connect(self._handle_chara_selection)
        self.chara_panel.chara_media_changed.connect(self._handle_chara_media_changed)
        self.chara_panel.media_edit_requested.connect(self._open_media_from_chara)
        self.item_panel.media_edit_requested.connect(self._open_media_from_item)
        self.media_panel.media_links_changed.connect(self._handle_media_links_changed)
        self.media_panel.chara_edit_requested.connect(self._open_chara_from_media)
        self.search_panel.result_activated.connect(self._open_from_search_result)

        for panel in [
            self.dashboard_panel,
            self.story_panel,
            self.chara_panel,
            self.media_panel,
            self.item_panel,
            self.search_panel,
        ]:
            self.context.register_observer(panel)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.dashboard_panel, "Overview")
        self.tabs.addTab(self.story_panel, "Stories")
        self.tabs.addTab(self.chara_panel, "Characters")
        self.tabs.addTab(self.media_panel, "Media")
        self.tabs.addTab(self.item_panel, "Items")
        self.tabs.addTab(self.search_panel, "Search")
        self._tab_titles = {}
        self._last_tab_index = 0
        self._suppress_tab_change = False
        self.tabs.currentChanged.connect(self._handle_tab_change)

        container = QWidget()
        layout = QVBoxLayout()
        layout.addWidget(self.domain_selector)
        layout.addWidget(self.tabs)
        container.setLayout(layout)
        self.setCentralWidget(container)

        status = QStatusBar()
        status.setSizeGripEnabled(False)
        self.setStatusBar(status)
        self.status_label = QLabel("Ready")
        status.addWidget(self.status_label, 1)
        self._load_sites()
        self._apply_language(self._get_language())

    def show_status_message(self, message: str, duration_ms: int = 2500):
        self.statusBar().showMessage(message, duration_ms)

    def _build_menu(self):
        self.menu_bar = self.menuBar()
        self.file_menu = self.menu_bar.addMenu("File")
        self.edit_menu = self.menu_bar.addMenu("Edit")
        self.view_menu = self.menu_bar.addMenu("View")
        self.export_menu = self.menu_bar.addMenu("Export")
        self.tools_menu = self.menu_bar.addMenu("Tools")
        self.help_menu = self.menu_bar.addMenu("Help")
        self.settings_menu = self.menu_bar.addMenu("Settings")

        self.export_action = QAction("Export DAT", self)
        self.export_action.triggered.connect(self._open_export_dialog)
        self.export_menu.addAction(self.export_action)

        self.save_action = QAction("Save", self)
        self.save_action.setShortcut("Ctrl+S")
        self.save_action.triggered.connect(self._save_current_tab)
        self.file_menu.addAction(self.save_action)

        self.exit_action = QAction("Exit", self)
        self.exit_action.triggered.connect(self.close)
        self.file_menu.addAction(self.exit_action)

        self.settings_action = QAction("Settings", self)
        self.settings_action.triggered.connect(self._open_settings_dialog)
        self.settings_menu.addAction(self.settings_action)

    def _load_sites(self):
        sites = self.services["site"].get_all()
        self.domain_selector.set_sites(sites)
        if not sites:
            self.status_label.setText("Add a domain to start.")

    def _handle_site_change(self, site_id: int):
        self.context.set_current_site(site_id)
        counts = (
            len(self.services["story"].get_all()),
            len(self.services["chara"].get_all()),
            len(self.services["media"].get_all()),
            len(self.services["item"].get_all()),
        )
        self.status_label.setText(
            f"Stories: {counts[0]} | Characters: {counts[1]} | Media: {counts[2]} | Items: {counts[3]}"
        )

    def _handle_chara_selection(self, payload: object):
        if not payload:
            self.media_panel.clear_character_filter()
            return
        self.media_panel.set_character_filter(payload["id"], payload["name"])

    def _handle_chara_media_changed(self):
        self.media_panel.refresh()

    def _open_media_from_chara(self, media_id: int):
        self.tabs.setCurrentWidget(self.media_panel)
        self.media_panel.focus_media(media_id)

    def _open_media_from_item(self, media_id: int):
        self.tabs.setCurrentWidget(self.media_panel)
        self.media_panel.focus_media(media_id)

    def _handle_media_links_changed(self):
        self.chara_panel.refresh_linked_media()

    def _open_chara_from_media(self, chara_id: int):
        self.tabs.setCurrentWidget(self.chara_panel)
        self.chara_panel.focus_chara(chara_id)

    def _open_from_search_result(self, item_type: str, item_id: int):
        target_panel = None
        focus_callback = None
        if item_type in {"story", "episode", "chapter", "verse"}:
            target_panel = self.story_panel
            focus_callback = lambda target_id: self.story_panel.focus_story_node(item_type, target_id)
        elif item_type == "character":
            target_panel = self.chara_panel
            focus_callback = self.chara_panel.focus_chara
        elif item_type == "item":
            target_panel = self.item_panel
            focus_callback = self.item_panel.focus_item
        elif item_type == "media":
            target_panel = self.media_panel
            focus_callback = self.media_panel.focus_media
        if target_panel is None or focus_callback is None:
            return
        self.tabs.setCurrentWidget(target_panel)
        if self.tabs.currentWidget() is target_panel:
            focus_callback(item_id)

    def _open_domain_dialog(self):
        language = self._get_language()
        dialog = DomainDialog(lambda key: translate(key, language), self)
        if dialog.exec():
            values = dialog.get_values()
            if values["name"] and values["domain"]:
                self.services["site"].create_site(**values)
                self._load_sites()

    def _open_export_dialog(self):
        language = self._get_language()
        dialog = ExportDialog(str(EXPORT_DIR), lambda key: translate(key, language), self)
        if dialog.exec():
            values = dialog.get_values()
            if values["output_dir"]:
                summary = self.services["export"].export_site(
                    values["output_dir"], values["include_media"]
                )
                self.status_label.setText(
                    f"Exported to: {summary.get('output_path', values['output_dir'])} | "
                    f"sites={summary['sites']}, stories={summary['stories']}, "
                    f"episodes={summary['episodes']}, chapters={summary['chapters']}, "
                    f"verses={summary['verses']}, story_bundle_json={summary['story_bundle_json']}, "
                    f"story_book_md={summary['story_book_md']}, charas={summary['charas']}, "
                    f"chara_packages={summary['chara_packages']}, "
                    f"chara_package_media_files={summary['chara_package_media_files']}, "
                    f"items={summary['items']}, media={summary['media']}"
                )

    def _open_settings_dialog(self):
        current_language = self._get_language()
        dialog = SettingsDialog(current_language, lambda key: translate(key, current_language), self)
        if dialog.exec():
            values = dialog.get_values()
            if values["language"]:
                settings = QSettings()
                settings.setValue("language", values["language"])
                self._apply_language(values["language"])

    def _get_language(self) -> str:
        settings = QSettings()
        return settings.value("language", "en")

    def _apply_language(self, language: str):
        text = lambda key: translate(key, language)
        self.file_menu.setTitle(text("menu_file"))
        self.edit_menu.setTitle(text("menu_edit"))
        self.view_menu.setTitle(text("menu_view"))
        self.export_menu.setTitle(text("menu_export"))
        self.tools_menu.setTitle(text("menu_tools"))
        self.help_menu.setTitle(text("menu_help"))
        self.settings_menu.setTitle(text("menu_settings"))
        self.export_action.setText(text("action_export_dat"))
        self.save_action.setText(text("action_save"))
        self.exit_action.setText(text("action_exit"))
        self.settings_action.setText(text("action_settings"))

        self.tabs.setTabText(0, text("tab_overview"))
        self.tabs.setTabText(1, text("tab_stories"))
        self.tabs.setTabText(2, text("tab_characters"))
        self.tabs.setTabText(3, text("tab_media"))
        self.tabs.setTabText(4, text("tab_items"))
        self.tabs.setTabText(5, text("tab_search"))

        self.domain_selector.apply_language(text)
        self.dashboard_panel.apply_language(text)
        self.story_panel.apply_language(text)
        self.chara_panel.apply_language(text)
        self.item_panel.apply_language(text)
        self.media_panel.apply_language(text)
        self.search_panel.apply_language(text)

        self.status_label.setText(text("status_ready"))

        self._tab_titles = {
            self.dashboard_panel: text("tab_overview"),
            self.story_panel: text("tab_stories"),
            self.chara_panel: text("tab_characters"),
            self.media_panel: text("tab_media"),
            self.item_panel: text("tab_items"),
            self.search_panel: text("tab_search"),
        }
        self._refresh_tab_dirty()

    def update_tab_dirty(self, widget, dirty: bool):
        index = self.tabs.indexOf(widget)
        if index < 0:
            return
        base = self._tab_titles.get(widget, self.tabs.tabText(index).rstrip("*"))
        self._tab_titles[widget] = base
        self.tabs.setTabText(index, f"{base}*" if dirty else base)

    def _refresh_tab_dirty(self):
        for widget in [
            self.dashboard_panel,
            self.story_panel,
            self.chara_panel,
            self.media_panel,
            self.item_panel,
        ]:
            dirty = widget.is_dirty() if hasattr(widget, "is_dirty") else False
            self.update_tab_dirty(widget, dirty)

    def _handle_tab_change(self, new_index: int):
        if self._suppress_tab_change:
            self._last_tab_index = new_index
            return
        if self._last_tab_index == new_index:
            return
        current_widget = self.tabs.widget(self._last_tab_index)
        is_dirty = hasattr(current_widget, "is_dirty") and current_widget.is_dirty()
        if not is_dirty:
            self._last_tab_index = new_index
            return

        response = self._confirm_unsaved_changes()
        if response == QMessageBox.StandardButton.Save:
            if not self._safe_save(current_widget):
                self._suppress_tab_change = True
                self.tabs.setCurrentIndex(self._last_tab_index)
                self._suppress_tab_change = False
                return
            self._last_tab_index = new_index
        elif response == QMessageBox.StandardButton.Discard:
            if hasattr(current_widget, "_set_dirty"):
                current_widget._set_dirty(False)
            else:
                self.update_tab_dirty(current_widget, False)
            self._last_tab_index = new_index
        else:
            self._suppress_tab_change = True
            self.tabs.setCurrentIndex(self._last_tab_index)
            self._suppress_tab_change = False

    def _save_current_tab(self):
        widget = self.tabs.currentWidget()
        if hasattr(widget, "save_current"):
            self._safe_save(widget)

    def closeEvent(self, event):
        if self._has_unsaved_changes():
            response = self._confirm_unsaved_changes()
            if response == QMessageBox.StandardButton.Save:
                if self._save_all_dirty():
                    event.accept()
                else:
                    event.ignore()
            elif response == QMessageBox.StandardButton.Discard:
                event.accept()
            else:
                event.ignore()
            return
        event.accept()

    def _has_unsaved_changes(self) -> bool:
        for widget in [
            self.dashboard_panel,
            self.story_panel,
            self.chara_panel,
            self.media_panel,
            self.item_panel,
        ]:
            if hasattr(widget, "is_dirty") and widget.is_dirty():
                return True
        return False

    def _save_all_dirty(self) -> bool:
        for widget in [
            self.dashboard_panel,
            self.story_panel,
            self.chara_panel,
            self.media_panel,
            self.item_panel,
        ]:
            if hasattr(widget, "is_dirty") and widget.is_dirty():
                if not self._safe_save(widget):
                    return False
        return True

    def _safe_save(self, widget) -> bool:
        try:
            if hasattr(widget, "save_current"):
                widget.save_current()
            return True
        except Exception as exc:
            detail = f"{exc.__class__.__name__}: {exc}"
            self._write_error_log(detail)
            QMessageBox.critical(
                self,
                translate("error_save_title", self._get_language()),
                f"{translate('error_save_body', self._get_language())}\n\n{detail}",
            )
            return False

    def _build_unsaved_message(self) -> str:
        language = self._get_language()
        body = translate("confirm_unsaved_body", language)
        tabs = self._unsaved_tab_names()
        if not tabs:
            return body
        prefix = translate("confirm_unsaved_list_prefix", language)
        items = "\n".join(f"- {name}" for name in tabs)
        return f"{body}\n\n{prefix}\n{items}"

    def _unsaved_tab_names(self) -> list[str]:
        names = []
        for widget in [
            self.dashboard_panel,
            self.story_panel,
            self.chara_panel,
            self.media_panel,
            self.item_panel,
        ]:
            if hasattr(widget, "is_dirty") and widget.is_dirty():
                base = self._tab_titles.get(widget)
                if base:
                    names.append(base)
        return names

    def _confirm_unsaved_changes(self) -> QMessageBox.StandardButton:
        language = self._get_language()
        message = QMessageBox(self)
        message.setWindowTitle(translate("confirm_unsaved_title", language))
        message.setText(translate("confirm_unsaved_body", language))
        details = self._build_unsaved_message()
        message.setDetailedText(details)
        copy_button = message.addButton(
            translate("button_copy_list", language), QMessageBox.ButtonRole.ActionRole
        )
        message.setStandardButtons(
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel
        )
        message.exec()
        if message.clickedButton() == copy_button:
            self._copy_to_clipboard(details)
        return message.standardButton(message.clickedButton())

    def _copy_to_clipboard(self, text: str):
        if not text:
            return
        clipboard = self.application().clipboard()
        clipboard.setText(text)

    def _write_error_log(self, detail: str):
        from datetime import datetime
        from pathlib import Path

        log_dir = Path("logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = log_dir / f"save_error_{timestamp}.log"
        path.write_text(detail + "\n", encoding="utf-8")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F5:
            self._load_sites()
        else:
            super().keyPressEvent(event)
