from PyQt6.QtWidgets import (
    QCheckBox,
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


class ExportDialog(QDialog):
    def __init__(self, default_dir: str, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("dialog_export_dat"))

        self.path_input = QLineEdit(default_dir)
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self._browse)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(browse_button)

        self.media_checkbox = QCheckBox(text_provider("label_include_media"))

        self.output_label = QLabel(text_provider("label_output_folder"))
        self.options_label = QLabel(text_provider("label_options"))

        form_layout = QFormLayout()
        form_layout.addRow(self.output_label, path_layout)
        form_layout.addRow(self.options_label, self.media_checkbox)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _browse(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Export Folder")
        if directory:
            self.path_input.setText(directory)

    def get_values(self):
        return {
            "output_dir": self.path_input.text().strip(),
            "include_media": self.media_checkbox.isChecked(),
        }
