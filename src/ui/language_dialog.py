from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
)

from i18n import Translator


class LanguageDialog(QDialog):
    def __init__(self, translator: Translator, parent=None) -> None:
        super().__init__(parent)
        self.selected_language = "id"
        self.setWindowTitle(translator.t("lang_dialog_title"))
        self.setFixedWidth(360)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        label = QLabel("Pilih bahasa / Choose your language:")
        label.setWordWrap(True)
        layout.addWidget(label)

        self.rb_id = QRadioButton("Bahasa Indonesia")
        self.rb_en = QRadioButton("English")
        self.rb_id.setChecked(True)
        layout.addWidget(self.rb_id)
        layout.addWidget(self.rb_en)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_ok = QPushButton("OK")
        self.btn_ok.setDefault(True)
        self.btn_ok.clicked.connect(self._on_accept)
        btn_row.addWidget(self.btn_ok)
        layout.addLayout(btn_row)

    def _on_accept(self) -> None:
        self.selected_language = "id" if self.rb_id.isChecked() else "en"
        self.accept()
