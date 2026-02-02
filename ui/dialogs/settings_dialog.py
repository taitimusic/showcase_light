from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from config import CURRENT_DB_FILE, DATA_DIR, DEFAULT_DB_NAME, get_db_path
from models.base import init_db_at
from ui.translator import language_options


class SettingsDialog(QDialog):
    def __init__(self, current_language: str, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("menu_settings"))
        self.setObjectName("settingsDialog")
        self._text = text_provider

        self.language_combo = QComboBox()
        for code, label in language_options():
            self.language_combo.addItem(label, code)

        index = self.language_combo.findData(current_language)
        if index >= 0:
            self.language_combo.setCurrentIndex(index)

        self.backup_info = QTextEdit()
        self.backup_info.setReadOnly(True)
        self.backup_info.setFixedHeight(120)
        self.backup_info.setPlainText(self._text("backup_text"))

        self.current_db_label = QLabel(self._text("label_current_db"))
        self.new_db_label = QLabel(self._text("label_new_db"))
        self.backup_label = QLabel(self._text("label_backup"))
        self.current_db_path_label = QLabel(self._text("label_current_db_path"))
        self.current_db_path_value = QLineEdit()
        self.current_db_path_value.setReadOnly(True)

        self.db_combo = QComboBox()
        self._refresh_db_list()

        self.switch_button = QPushButton(self._text("button_switch_db"))
        self.switch_button.clicked.connect(self._switch_db)

        self.new_db_input = QLineEdit()
        self.create_button = QPushButton(self._text("button_create_db"))
        self.create_button.clicked.connect(self._create_db)

        form_layout = QFormLayout()
        form_layout.addRow(text_provider("label_language"), self.language_combo)

        db_row = QHBoxLayout()
        db_row.addWidget(self.db_combo, 1)
        db_row.addWidget(self.switch_button)
        form_layout.addRow(self.current_db_label, db_row)
        form_layout.addRow(self.current_db_path_label, self.current_db_path_value)

        create_row = QHBoxLayout()
        create_row.addWidget(self.new_db_input, 1)
        create_row.addWidget(self.create_button)
        form_layout.addRow(self.new_db_label, create_row)

        form_layout.addRow(self.backup_label, self.backup_info)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def get_values(self):
        return {
            "language": self.language_combo.currentData(),
        }

    def _refresh_db_list(self):
        self.db_combo.clear()
        db_files = sorted(DATA_DIR.glob("*.db"))
        if not db_files:
            db_files = [DATA_DIR / DEFAULT_DB_NAME]
        current = DEFAULT_DB_NAME
        if CURRENT_DB_FILE.exists():
            current = CURRENT_DB_FILE.read_text(encoding="utf-8").strip() or DEFAULT_DB_NAME
        for db_path in db_files:
            self.db_combo.addItem(db_path.name)
        index = self.db_combo.findText(current)
        if index >= 0:
            self.db_combo.setCurrentIndex(index)
        self._set_current_db_path()

    def _set_current_db_path(self):
        self.current_db_path_value.setText(str(get_db_path()))

    def _create_db(self):
        name = self.new_db_input.text().strip()
        if not name or not name.replace("_", "").isalnum():
            QMessageBox.warning(
                self, self._text("error_invalid_db_name_title"), self._text("error_invalid_db_name_body")
            )
            return
        if not name.endswith(".db"):
            name = f"{name}.db"
        db_path = DATA_DIR / name
        if db_path.exists():
            QMessageBox.warning(
                self, self._text("error_db_exists_title"), self._text("error_db_exists_body")
            )
            return
        init_db_at(db_path)
        CURRENT_DB_FILE.write_text(name, encoding="utf-8")
        self._refresh_db_list()
        self._prompt_restart()

    def _switch_db(self):
        name = self.db_combo.currentText().strip()
        if not name:
            return
        if not (DATA_DIR / name).exists():
            QMessageBox.warning(
                self, self._text("error_db_missing_title"), self._text("error_db_missing_body")
            )
            return
        CURRENT_DB_FILE.write_text(name, encoding="utf-8")
        self._prompt_restart()

    def _prompt_restart(self):
        message = QMessageBox(self)
        message.setWindowTitle(self._text("info_restart_title"))
        message.setText(self._text("info_restart_body"))
        restart_button = message.addButton(self._text("button_restart_now"), QMessageBox.ButtonRole.AcceptRole)
        message.addButton(QMessageBox.StandardButton.Cancel)
        message.exec()
        if message.clickedButton() == restart_button:
            self._restart_app()

    def _restart_app(self):
        import sys
        import os

        python = sys.executable
        os.execl(python, python, *sys.argv)
