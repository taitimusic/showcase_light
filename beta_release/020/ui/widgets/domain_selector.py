from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QComboBox, QWidget


class DomainSelector(QWidget):
    site_changed = pyqtSignal(int)
    add_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.label = QLabel("Domain")
        self.combo = QComboBox()
        self.combo.currentIndexChanged.connect(self._handle_change)

        self.add_button = QPushButton("Add")
        self.add_button.clicked.connect(self.add_clicked.emit)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label)
        layout.addWidget(self.combo, 1)
        layout.addWidget(self.add_button)
        self.setLayout(layout)

        self._site_ids = []

    def set_sites(self, sites):
        self.combo.blockSignals(True)
        self.combo.clear()
        self._site_ids = [site.id for site in sites]
        for site in sites:
            self.combo.addItem(site.display_label())
        self.combo.blockSignals(False)
        if sites:
            self.combo.setCurrentIndex(0)
            self.site_changed.emit(sites[0].id)

    def _handle_change(self, index: int):
        if 0 <= index < len(self._site_ids):
            self.site_changed.emit(self._site_ids[index])

    def apply_language(self, text_provider):
        self.label.setText(text_provider("label_domain"))
        self.add_button.setText(text_provider("button_add"))
