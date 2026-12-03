from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QFileInfo, QTime, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFileIconProvider,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from config import ConfigManager, DEFAULT_ACTIVE_HOURS
from i18n import Translator


def _str_to_qtime(value: str, fallback: str) -> QTime:
    parsed = QTime.fromString(value, "HH:mm")
    if parsed.isValid():
        return parsed
    return QTime.fromString(fallback, "HH:mm")


class AppEditorDialog(QDialog):
    def __init__(
        self,
        translator: Translator,
        existing_names: set[str],
        app_entry: dict[str, Any] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.translator = translator
        self.existing_names = existing_names
        self.editing_original_name = (app_entry.get("name", "").lower() if app_entry else "")
        self.result_entry: dict[str, Any] | None = None

        self.setWindowTitle(translator.t("app_dialog_title"))
        self.setMinimumWidth(440)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        # .exe input row
        layout.addWidget(QLabel(translator.t("app_exe_label")))
        exe_row = QHBoxLayout()
        self.exe_input = QLineEdit()
        self.exe_input.setPlaceholderText(translator.t("app_exe_placeholder"))
        exe_row.addWidget(self.exe_input)

        btn_browse = QPushButton(translator.t("btn_browse"))
        btn_browse.clicked.connect(self._browse_exe)
        exe_row.addWidget(btn_browse)
        layout.addLayout(exe_row)

        # Enabled toggle
        self.cb_enabled = QCheckBox(translator.t("app_enabled_label"))
        self.cb_enabled.setChecked(True)
        layout.addWidget(self.cb_enabled)

        # Mode selector
        layout.addWidget(QLabel(translator.t("app_mode_label")))
        mode_row = QHBoxLayout()
        self.checklist_mode_group = QButtonGroup(self)
        self.rb_global = QRadioButton(translator.t("mode_global"))
        self.rb_custom = QRadioButton(translator.t("mode_custom"))
        self.checklist_mode_group.addButton(self.rb_global)
        self.checklist_mode_group.addButton(self.rb_custom)
        self.rb_global.setChecked(True)
        self.rb_global.toggled.connect(self._toggle_custom_section)
        mode_row.addWidget(self.rb_global)
        mode_row.addWidget(self.rb_custom)
        mode_row.addStretch()
        layout.addLayout(mode_row)

        # Custom checklist section
        self.custom_container = QWidget()
        custom_layout = QVBoxLayout(self.custom_container)
        custom_layout.setContentsMargins(0, 4, 0, 0)
        custom_layout.setSpacing(6)

        custom_layout.addWidget(QLabel(translator.t("app_custom_label")))
        self.custom_list = QListWidget()
        self.custom_list.setMaximumHeight(160)
        self.custom_list.itemDoubleClicked.connect(lambda _: self._edit_custom_item())
        custom_layout.addWidget(self.custom_list)

        add_row = QHBoxLayout()
        self.custom_input = QLineEdit()
        self.custom_input.setPlaceholderText(translator.t("add_item_placeholder"))
        self.custom_input.returnPressed.connect(self._add_custom_item)
        add_row.addWidget(self.custom_input)

        btn_add_item = QPushButton(translator.t("btn_add"))
        btn_add_item.clicked.connect(self._add_custom_item)
        add_row.addWidget(btn_add_item)

        btn_edit_item = QPushButton(translator.t("btn_edit"))
        btn_edit_item.clicked.connect(self._edit_custom_item)
        add_row.addWidget(btn_edit_item)

        btn_remove_item = QPushButton(translator.t("btn_remove"))
        btn_remove_item.clicked.connect(self._remove_custom_item)
        add_row.addWidget(btn_remove_item)
        custom_layout.addLayout(add_row)

        layout.addWidget(self.custom_container)

        # Active hours schedule mode
        layout.addWidget(QLabel(translator.t("app_schedule_label")))
        sched_mode_row = QHBoxLayout()
        self.schedule_mode_group = QButtonGroup(self)
        self.rb_sched_global = QRadioButton(translator.t("mode_global"))
        self.rb_sched_custom = QRadioButton(translator.t("mode_custom"))
        self.schedule_mode_group.addButton(self.rb_sched_global)
        self.schedule_mode_group.addButton(self.rb_sched_custom)
        self.rb_sched_global.setChecked(True)
        self.rb_sched_global.toggled.connect(self._toggle_schedule_section)
        sched_mode_row.addWidget(self.rb_sched_global)
        sched_mode_row.addWidget(self.rb_sched_custom)
        sched_mode_row.addStretch()
        layout.addLayout(sched_mode_row)

        self.sched_container = QWidget()
        sched_layout = QVBoxLayout(self.sched_container)
        sched_layout.setContentsMargins(0, 4, 0, 0)
        sched_layout.setSpacing(6)

        self.cb_app_active_hours = QCheckBox(translator.t("settings_active_hours"))
        self.cb_app_active_hours.toggled.connect(self._toggle_app_time_inputs)
        sched_layout.addWidget(self.cb_app_active_hours)

        app_time_row = QHBoxLayout()
        app_time_row.addWidget(QLabel(translator.t("settings_active_from")))
        self.app_time_start = QTimeEdit(_str_to_qtime(DEFAULT_ACTIVE_HOURS["start"], "08:00"))
        self.app_time_start.setDisplayFormat("HH:mm")
        app_time_row.addWidget(self.app_time_start)
        app_time_row.addWidget(QLabel(translator.t("settings_active_to")))
        self.app_time_end = QTimeEdit(_str_to_qtime(DEFAULT_ACTIVE_HOURS["end"], "21:00"))
        self.app_time_end.setDisplayFormat("HH:mm")
        app_time_row.addWidget(self.app_time_end)
        app_time_row.addStretch()
        sched_layout.addLayout(app_time_row)

        layout.addWidget(self.sched_container)

        # Dialog buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton(translator.t("btn_cancel"))
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_save = QPushButton(translator.t("btn_save"))
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

        if app_entry:
            self.exe_input.setText(app_entry.get("path") or app_entry.get("name", ""))
            self.cb_enabled.setChecked(bool(app_entry.get("enabled", True)))
            if app_entry.get("mode") == "custom":
                self.rb_custom.setChecked(True)
            for item in app_entry.get("checklist", []):
                self.custom_list.addItem(item)
            if app_entry.get("schedule_mode") == "custom":
                self.rb_sched_custom.setChecked(True)
            ah = app_entry.get("active_hours") or DEFAULT_ACTIVE_HOURS
            self.cb_app_active_hours.setChecked(bool(ah.get("enabled", False)))
            self.app_time_start.setTime(_str_to_qtime(str(ah.get("start", "08:00")), "08:00"))
            self.app_time_end.setTime(_str_to_qtime(str(ah.get("end", "21:00")), "21:00"))

        self._toggle_custom_section()
        self._toggle_schedule_section()
        self._toggle_app_time_inputs()

    def _browse_exe(self) -> None:
        if sys.platform == "win32":
            file_filter = "Executable Files (*.exe)"
        elif sys.platform == "darwin":
            file_filter = "Applications (*.app);;All Files (*)"
        else:
            file_filter = "All Files (*)"

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            self.translator.t("btn_browse"),
            "",
            file_filter,
        )
        if file_path:
            self.exe_input.setText(file_path)

    def _toggle_custom_section(self) -> None:
        self.custom_container.setVisible(self.rb_custom.isChecked())
        self.adjustSize()

    def _toggle_schedule_section(self) -> None:
        self.sched_container.setVisible(self.rb_sched_custom.isChecked())
        self.adjustSize()

    def _toggle_app_time_inputs(self) -> None:
        enabled = self.cb_app_active_hours.isChecked()
        self.app_time_start.setEnabled(enabled)
        self.app_time_end.setEnabled(enabled)

    def _add_custom_item(self) -> None:
        text = self.custom_input.text().strip()
        if text:
            self.custom_list.addItem(text)
            self.custom_input.clear()

    def _edit_custom_item(self) -> None:
        item = self.custom_list.currentItem()
        if not item:
            return
        new_text, ok = QInputDialog.getText(
            self,
            self.translator.t("edit_item_title"),
            self.translator.t("edit_item_label"),
            text=item.text(),
        )
        if ok and new_text.strip():
            item.setText(new_text.strip())

    def _remove_custom_item(self) -> None:
        for item in self.custom_list.selectedItems():
            self.custom_list.takeItem(self.custom_list.row(item))

    def _on_save(self) -> None:
        raw = self.exe_input.text().strip()
        if not raw:
            QMessageBox.warning(self, self.translator.t("app_title"), self.translator.t("err_empty_exe"))
            return

        path_obj = Path(raw)
        exe_name = path_obj.name
        if sys.platform == "win32" and not exe_name.lower().endswith(".exe"):
            exe_name += ".exe"
        exe_path = str(path_obj) if path_obj.is_absolute() else ""

        if exe_name.lower() in self.existing_names and exe_name.lower() != self.editing_original_name:
            QMessageBox.warning(
                self, self.translator.t("app_title"), self.translator.t("err_duplicate_exe")
            )
            return

        mode = "custom" if self.rb_custom.isChecked() else "global"
        custom_items = [self.custom_list.item(i).text() for i in range(self.custom_list.count())]
        if mode == "custom" and not custom_items:
            QMessageBox.warning(
                self, self.translator.t("app_title"), self.translator.t("err_empty_custom")
            )
            return

        self.result_entry = {
            "name": exe_name,
            "path": exe_path,
            "enabled": self.cb_enabled.isChecked(),
            "mode": mode,
            "checklist": custom_items,
            "schedule_mode": "custom" if self.rb_sched_custom.isChecked() else "global",
            "active_hours": {
                "enabled": self.cb_app_active_hours.isChecked(),
                "start": self.app_time_start.time().toString("HH:mm"),
                "end": self.app_time_end.time().toString("HH:mm"),
            },
        }
        self.accept()


class MainWindow(QMainWindow):
    theme_changed = Signal(str)
    language_changed = Signal(str)
    startup_changed = Signal(bool)
    minimized_to_tray = Signal()

    def __init__(self, config: ConfigManager, translator: Translator) -> None:
        super().__init__()
        self.config = config
        self.translator = translator
        self._force_quit = False
        self._icon_provider = QFileIconProvider()

        self.resize(620, 460)
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self._build_apps_tab()
        self._build_global_tab()
        self._build_settings_tab()
        self.retranslate()
        self._refresh_apps_table()
        self._refresh_global_list()

    def _build_apps_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.lbl_apps_hint = QLabel()
        self.lbl_apps_hint.setWordWrap(True)
        layout.addWidget(self.lbl_apps_hint)

        self.apps_table = QTableWidget(0, 3)
        self.apps_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.apps_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.apps_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.apps_table.verticalHeader().setVisible(False)
        self.apps_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.apps_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.apps_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.apps_table.doubleClicked.connect(self._edit_selected_app)
        layout.addWidget(self.apps_table)

        btn_row = QHBoxLayout()
        self.btn_add_app = QPushButton()
        self.btn_add_app.clicked.connect(self._add_app)
        btn_row.addWidget(self.btn_add_app)

        self.btn_edit_app = QPushButton()
        self.btn_edit_app.clicked.connect(self._edit_selected_app)
        btn_row.addWidget(self.btn_edit_app)

        self.btn_remove_app = QPushButton()
        self.btn_remove_app.clicked.connect(self._remove_selected_app)
        btn_row.addWidget(self.btn_remove_app)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.tabs.addTab(tab, "")

    def _build_global_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.lbl_global_hint = QLabel()
        self.lbl_global_hint.setWordWrap(True)
        layout.addWidget(self.lbl_global_hint)

        self.global_list = QListWidget()
        self.global_list.itemDoubleClicked.connect(lambda _: self._edit_global_item())
        layout.addWidget(self.global_list)

        input_row = QHBoxLayout()
        self.global_input = QLineEdit()
        self.global_input.returnPressed.connect(self._add_global_item)
        input_row.addWidget(self.global_input)

        self.btn_add_global = QPushButton()
        self.btn_add_global.clicked.connect(self._add_global_item)
        input_row.addWidget(self.btn_add_global)

        self.btn_edit_global = QPushButton()
        self.btn_edit_global.clicked.connect(self._edit_global_item)
        input_row.addWidget(self.btn_edit_global)

        self.btn_remove_global = QPushButton()
        self.btn_remove_global.clicked.connect(self._remove_global_item)
        input_row.addWidget(self.btn_remove_global)
        layout.addLayout(input_row)

        self.tabs.addTab(tab, "")

    def _build_settings_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(12)

        self.lbl_lang = QLabel()
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("Bahasa Indonesia", "id")
        self.combo_lang.addItem("English", "en")
        idx = self.combo_lang.findData(self.config.language or "id")
        self.combo_lang.setCurrentIndex(max(idx, 0))
        self.combo_lang.currentIndexChanged.connect(self._on_lang_changed)
        form.addRow(self.lbl_lang, self.combo_lang)

        self.lbl_theme = QLabel()
        self.combo_theme = QComboBox()
        self.combo_theme.addItem("", "system")
        self.combo_theme.addItem("", "light")
        self.combo_theme.addItem("", "dark")
        theme_idx = self.combo_theme.findData(self.config.theme)
        self.combo_theme.setCurrentIndex(max(theme_idx, 0))
        self.combo_theme.currentIndexChanged.connect(self._on_theme_changed)
        form.addRow(self.lbl_theme, self.combo_theme)

        layout.addLayout(form)

        self.cb_startup = QCheckBox()
        self.cb_startup.setChecked(self.config.run_on_startup)
        self.cb_startup.toggled.connect(self._on_startup_toggled)
        layout.addWidget(self.cb_startup)

        # Global active hours
        ah = self.config.active_hours
        self.cb_active_hours = QCheckBox()
        self.cb_active_hours.setChecked(bool(ah.get("enabled", False)))
        self.cb_active_hours.toggled.connect(self._on_active_hours_changed)
        layout.addWidget(self.cb_active_hours)

        time_row = QHBoxLayout()
        self.lbl_active_from = QLabel()
        time_row.addWidget(self.lbl_active_from)
        self.time_start = QTimeEdit(_str_to_qtime(str(ah.get("start", "08:00")), "08:00"))
        self.time_start.setDisplayFormat("HH:mm")
        self.time_start.timeChanged.connect(self._on_active_hours_changed)
        time_row.addWidget(self.time_start)

        self.lbl_active_to = QLabel()
        time_row.addWidget(self.lbl_active_to)
        self.time_end = QTimeEdit(_str_to_qtime(str(ah.get("end", "21:00")), "21:00"))
        self.time_end.setDisplayFormat("HH:mm")
        self.time_end.timeChanged.connect(self._on_active_hours_changed)
        time_row.addWidget(self.time_end)
        time_row.addStretch()
        layout.addLayout(time_row)

        self.lbl_active_hint = QLabel()
        self.lbl_active_hint.setWordWrap(True)
        layout.addWidget(self.lbl_active_hint)

        self._sync_active_hours_inputs()

        layout.addStretch()

        self.lbl_config_path = QLabel()
        self.lbl_config_path.setWordWrap(True)
        self.lbl_config_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.lbl_config_path)

        self.tabs.addTab(tab, "")

    def retranslate(self) -> None:
        t = self.translator.t
        self.setWindowTitle(t("app_title"))

        self.tabs.setTabText(0, t("tab_apps"))
        self.tabs.setTabText(1, t("tab_global"))
        self.tabs.setTabText(2, t("tab_settings"))

        self.lbl_apps_hint.setText(t("apps_hint"))
        self.apps_table.setHorizontalHeaderLabels([t("col_app"), t("col_mode"), t("col_status")])
        self.btn_add_app.setText(t("btn_add"))
        self.btn_edit_app.setText(t("btn_edit"))
        self.btn_remove_app.setText(t("btn_remove"))

        self.lbl_global_hint.setText(t("global_hint"))
        self.global_input.setPlaceholderText(t("add_item_placeholder"))
        self.btn_add_global.setText(t("btn_add"))
        self.btn_edit_global.setText(t("btn_edit"))
        self.btn_remove_global.setText(t("btn_remove"))

        self.lbl_lang.setText(t("settings_language"))
        self.lbl_theme.setText(t("settings_theme"))
        self.combo_theme.setItemText(0, t("theme_system"))
        self.combo_theme.setItemText(1, t("theme_light"))
        self.combo_theme.setItemText(2, t("theme_dark"))
        self.cb_startup.setText(t("settings_startup"))
        self.cb_active_hours.setText(t("settings_active_hours"))
        self.lbl_active_from.setText(t("settings_active_from"))
        self.lbl_active_to.setText(t("settings_active_to"))
        self.lbl_active_hint.setText(t("settings_active_hint"))
        self.lbl_config_path.setText(f"{t('settings_config_path')} {self.config.path}")

        self._refresh_apps_table()

    def _get_exe_icon(self, app: dict[str, Any]) -> QIcon:
        exe_path = (app.get("path") or "").strip()
        if exe_path and Path(exe_path).exists():
            return self._icon_provider.icon(QFileInfo(exe_path))
        exe_name = (app.get("name") or "").strip()
        resolved = shutil.which(exe_name) if exe_name else None
        if resolved:
            return self._icon_provider.icon(QFileInfo(resolved))
        return self._icon_provider.icon(QFileIconProvider.IconType.File)

    def _refresh_apps_table(self) -> None:
        t = self.translator.t
        apps = self.config.apps
        self.apps_table.setRowCount(len(apps))
        for row, app in enumerate(apps):
            name_text = app.get("name", "")
            mode_text = t("mode_custom" if app.get("mode") == "custom" else "mode_global")
            status_text = t("status_active" if app.get("enabled", True) else "status_paused")

            name_item = QTableWidgetItem(self._get_exe_icon(app), name_text)
            self.apps_table.setItem(row, 0, name_item)
            self.apps_table.setItem(row, 1, QTableWidgetItem(mode_text))
            self.apps_table.setItem(row, 2, QTableWidgetItem(status_text))

    def _refresh_global_list(self) -> None:
        self.global_list.clear()
        for item in self.config.global_checklist:
            self.global_list.addItem(item)

    def _add_app(self) -> None:
        existing = {a.get("name", "").lower() for a in self.config.apps}
        dialog = AppEditorDialog(self.translator, existing, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.result_entry:
            apps = self.config.apps
            apps.append(dialog.result_entry)
            self.config.apps = apps
            self._refresh_apps_table()

    def _edit_selected_app(self) -> None:
        row = self.apps_table.currentRow()
        apps = self.config.apps
        if row < 0 or row >= len(apps):
            return
        existing = {a.get("name", "").lower() for a in apps}
        dialog = AppEditorDialog(self.translator, existing, app_entry=apps[row], parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.result_entry:
            apps[row] = dialog.result_entry
            self.config.apps = apps
            self._refresh_apps_table()

    def _remove_selected_app(self) -> None:
        row = self.apps_table.currentRow()
        apps = self.config.apps
        if row < 0 or row >= len(apps):
            return
        apps.pop(row)
        self.config.apps = apps
        self._refresh_apps_table()

    def _add_global_item(self) -> None:
        text = self.global_input.text().strip()
        if not text:
            return
        items = self.config.global_checklist
        items.append(text)
        self.config.global_checklist = items
        self.global_input.clear()
        self._refresh_global_list()

    def _edit_global_item(self) -> None:
        row = self.global_list.currentRow()
        items = self.config.global_checklist
        if row < 0 or row >= len(items):
            return
        new_text, ok = QInputDialog.getText(
            self,
            self.translator.t("edit_item_title"),
            self.translator.t("edit_item_label"),
            text=items[row],
        )
        if ok and new_text.strip():
            items[row] = new_text.strip()
            self.config.global_checklist = items
            self._refresh_global_list()
            self.global_list.setCurrentRow(row)

    def _remove_global_item(self) -> None:
        selected = self.global_list.currentRow()
        if selected < 0:
            return
        items = self.config.global_checklist
        items.pop(selected)
        self.config.global_checklist = items
        self._refresh_global_list()

    def _on_lang_changed(self) -> None:
        lang = self.combo_lang.currentData()
        if lang:
            self.language_changed.emit(lang)

    def _on_theme_changed(self) -> None:
        theme = self.combo_theme.currentData()
        if theme:
            self.theme_changed.emit(theme)

    def _on_startup_toggled(self, checked: bool) -> None:
        self.startup_changed.emit(checked)

    def _sync_active_hours_inputs(self) -> None:
        enabled = self.cb_active_hours.isChecked()
        self.time_start.setEnabled(enabled)
        self.time_end.setEnabled(enabled)

    def _on_active_hours_changed(self) -> None:
        self._sync_active_hours_inputs()
        self.config.active_hours = {
            "enabled": self.cb_active_hours.isChecked(),
            "start": self.time_start.time().toString("HH:mm"),
            "end": self.time_end.time().toString("HH:mm"),
        }

    def force_quit(self) -> None:
        self._force_quit = True
        self.close()

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._force_quit:
            event.accept()
            return
        event.ignore()
        self.hide()
        self.minimized_to_tray.emit()
