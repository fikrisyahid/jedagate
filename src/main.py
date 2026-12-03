from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QDialog

from config import ConfigManager, get_default_checklist
from i18n import Translator
from monitor import ProcessMonitor
from startup import set_run_on_startup
from theme import apply_theme
from ui.checklist_dialog import ChecklistDialog
from ui.language_dialog import LanguageDialog
from ui.main_window import MainWindow
from ui.tray import TrayManager, create_app_icon

INSTANCE_KEY = "JedaGateSingleInstanceServer"


def _notify_existing_instance() -> bool:
    socket = QLocalSocket()
    socket.connectToServer(INSTANCE_KEY)
    if socket.waitForConnected(200):
        socket.write(b"SHOW")
        socket.flush()
        socket.waitForBytesWritten(200)
        socket.disconnectFromServer()
        return True
    return False


def main() -> int:
    # Ensure src/ is on sys.path when launched directly
    src_dir = str(Path(__file__).resolve().parent)
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    if _notify_existing_instance():
        return 0

    server = QLocalServer()
    QLocalServer.removeServer(INSTANCE_KEY)
    server.listen(INSTANCE_KEY)

    config = ConfigManager()
    apply_theme(app, config.theme)

    translator = Translator(config.language or "id")
    icon = create_app_icon()
    app.setWindowIcon(icon)

    # First-run language prompt
    if config.language is None:
        lang_dialog = LanguageDialog(translator)
        if lang_dialog.exec() == QDialog.DialogCode.Accepted:
            selected_lang = lang_dialog.selected_language
        else:
            selected_lang = "id"
        config.language = selected_lang
        if not config.global_checklist:
            config.global_checklist = get_default_checklist(selected_lang)
        translator.set_language(selected_lang)

    # Sync startup registry with saved config
    set_run_on_startup(config.run_on_startup)

    window = MainWindow(config, translator)
    tray = TrayManager(translator, icon)
    monitor = ProcessMonitor(config)

    active_dialogs: set[str] = set()

    def show_window() -> None:
        window.showNormal()
        window.activateWindow()
        window.raise_()

    def on_new_connection() -> None:
        conn = server.nextPendingConnection()
        if conn:
            show_window()
            conn.close()
            conn.deleteLater()

    server.newConnection.connect(on_new_connection)

    def on_theme_changed(theme_value: str) -> None:
        config.theme = theme_value
        apply_theme(app, theme_value)

    def on_language_changed(lang_value: str) -> None:
        config.language = lang_value
        translator.set_language(lang_value)
        window.retranslate()
        tray.retranslate()

    def on_startup_changed(enabled: bool) -> None:
        config.run_on_startup = enabled
        set_run_on_startup(enabled)

    def on_toggle_pause() -> None:
        if monitor.is_paused:
            monitor.resume()
            tray.set_paused(False)
        else:
            monitor.pause()
            tray.set_paused(True)

    def on_minimized_to_tray() -> None:
        tray.showMessage(
            translator.t("tray_minimized_title"),
            translator.t("tray_minimized_msg"),
            icon,
            2500,
        )

    def on_intercepted(
        app_entry: dict,
        exe_path: str,
        cmdline: list[str],
        cwd: str,
    ) -> None:
        app_name = app_entry.get("name", Path(exe_path).name)
        key = app_name.lower()
        if key in active_dialogs:
            return
        active_dialogs.add(key)
        try:
            items = config.get_checklist_for_app(app_entry)
            dialog = ChecklistDialog(app_name, items, translator)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                monitor.relaunch(exe_path, cmdline, cwd)
        finally:
            active_dialogs.discard(key)

    def on_quit() -> None:
        monitor.stop()
        tray.hide()
        window.force_quit()
        app.quit()

    window.theme_changed.connect(on_theme_changed)
    window.language_changed.connect(on_language_changed)
    window.startup_changed.connect(on_startup_changed)
    window.minimized_to_tray.connect(on_minimized_to_tray)

    tray.open_requested.connect(show_window)
    tray.toggle_pause_requested.connect(on_toggle_pause)
    tray.quit_requested.connect(on_quit)

    monitor.intercepted.connect(on_intercepted)

    tray.show()
    monitor.start()

    if "--minimized" not in sys.argv:
        window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
