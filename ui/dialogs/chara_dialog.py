from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QTextEdit, QVBoxLayout


class CharaDialog(QDialog):
    def __init__(self, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("dialog_add_character"))

        self.name_input = QLineEdit()
        self.description_input = QTextEdit()
        self.description_input.setFixedHeight(140)

        self.name_label = QLabel(text_provider("label_name"))
        self.description_label = QLabel(text_provider("label_description"))

        form_layout = QFormLayout()
        form_layout.addRow(self.name_label, self.name_input)
        form_layout.addRow(self.description_label, self.description_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def get_values(self):
        return {
            "name": self.name_input.text().strip(),
            "description": self.description_input.toPlainText().strip() or None,
        }
