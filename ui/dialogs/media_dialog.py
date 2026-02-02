from pathlib import Path

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


class MediaDialog(QDialog):
    def __init__(self, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("dialog_add_media"))

        self.file_input = QLineEdit()
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self._browse)

        file_layout = QHBoxLayout()
        file_layout.addWidget(self.file_input)
        file_layout.addWidget(browse_button)

        self.name_input = QLineEdit()
        self.type_input = QComboBox()
        self.type_input.addItems(["auto", "image", "video", "music", "voice", "document"])

        self.file_label = QLabel(text_provider("label_file"))
        self.name_label = QLabel(text_provider("label_name"))
        self.type_label = QLabel(text_provider("label_type"))

        form_layout = QFormLayout()
        form_layout.addRow(self.file_label, file_layout)
        form_layout.addRow(self.name_label, self.name_input)
        form_layout.addRow(self.type_label, self.type_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _browse(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Media")
        if file_path:
            self.file_input.setText(file_path)
            if not self.name_input.text().strip():
                self.name_input.setText(Path(file_path).stem)

    def get_values(self):
        type_value = self.type_input.currentText()
        return {
            "file_path": self.file_input.text().strip(),
            "name": self.name_input.text().strip(),
            "media_type": None if type_value == "auto" else type_value,
        }
