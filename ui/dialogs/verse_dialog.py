from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QTextEdit, QVBoxLayout


class VerseDialog(QDialog):
    def __init__(self, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("dialog_add_verse"))

        self.title_input = QLineEdit()
        self.body_input = QTextEdit()
        self.body_input.setFixedHeight(160)

        self.title_label = QLabel(text_provider("label_title"))
        self.body_label = QLabel(text_provider("label_body"))

        form_layout = QFormLayout()
        form_layout.addRow(self.title_label, self.title_input)
        form_layout.addRow(self.body_label, self.body_input)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form_layout)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def get_values(self):
        return {
            "title": self.title_input.text().strip(),
            "body": self.body_input.toPlainText().strip() or None,
        }
