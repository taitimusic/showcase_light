from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QTextEdit, QVBoxLayout


class EpisodeDialog(QDialog):
    def __init__(self, text_provider, parent=None):
        super().__init__(parent)
        self.setWindowTitle(text_provider("dialog_add_episode"))

        self.title_input = QLineEdit()
        self.summary_input = QTextEdit()
        self.summary_input.setFixedHeight(140)

        self.title_label = QLabel(text_provider("label_title"))
        self.summary_label = QLabel(text_provider("label_summary"))

        form_layout = QFormLayout()
        form_layout.addRow(self.title_label, self.title_input)
        form_layout.addRow(self.summary_label, self.summary_input)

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
            "summary": self.summary_input.toPlainText().strip() or None,
        }
