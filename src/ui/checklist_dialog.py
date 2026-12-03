from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from i18n import Translator


class ChecklistDialog(QDialog):
    def __init__(
        self,
        app_name: str,
        items: list[str],
        translator: Translator,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.translator = translator
        self.checkboxes: list[QCheckBox] = []

        self.setWindowTitle(translator.t("popup_title", app=app_name))
        self.setMinimumWidth(420)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel(translator.t("popup_header", app=app_name))
        header_font = QFont()
        header_font.setPointSize(12)
        header_font.setBold(True)
        header.setFont(header_font)
        header.setWordWrap(True)
        layout.addWidget(header)

        subtitle = QLabel(translator.t("popup_subtitle"))
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setMaximumHeight(260)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(4, 4, 4, 4)
        container_layout.setSpacing(8)

        if not items:
            empty_label = QLabel(translator.t("popup_empty"))
            empty_label.setWordWrap(True)
            container_layout.addWidget(empty_label)
        else:
            for item_text in items:
                cb = QCheckBox(item_text)
                cb.stateChanged.connect(self._update_continue_state)
                self.checkboxes.append(cb)
                container_layout.addWidget(cb)

        container_layout.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_cancel = QPushButton(translator.t("btn_cancel"))
        self.btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_cancel)

        self.btn_continue = QPushButton(translator.t("btn_continue"))
        self.btn_continue.setDefault(True)
        self.btn_continue.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_continue)

        layout.addLayout(btn_row)
        self._update_continue_state()

    def _update_continue_state(self) -> None:
        all_checked = all(cb.isChecked() for cb in self.checkboxes)
        self.btn_continue.setEnabled(all_checked)
