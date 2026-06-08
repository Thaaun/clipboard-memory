"""记忆板 — 历史粘贴板软件入口"""
import os
import sys

_src_dir = os.path.dirname(os.path.abspath(__file__))
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from storage import Storage
from clipboard_monitor import ClipboardMonitor
from tray_manager import TrayManager
from ui.main_window import MainWindow


class App:
    """应用主控制器"""

    SETTINGS_KEY_DAYS = "retention_days"
    DEFAULT_DAYS = 3
    CLEANUP_INTERVAL_MS = 60 * 60 * 1000

    def __init__(self):
        self._storage = Storage()
        self._running = True

        # 启动时清理
        days = self._get_retention_days()
        self._storage.cleanup_expired(days)
        self._storage.cleanup_excess()

        # 剪贴板监听（先创建，传入主窗口用于暂停机制）
        self._monitor = ClipboardMonitor(self._storage)

        # 主窗口（传入monitor用于点击复制时暂停监听）
        self._main_window = MainWindow(self._storage, monitor=self._monitor)
        self._main_window.setWindowIcon(self._load_icon())

        # 系统托盘
        self._tray = TrayManager(
            toggle_callback=self._main_window.toggle_visible,
            settings_callback=self._show_settings_from_tray,
            quit_callback=self._quit,
        )

        # 启动监听
        self._monitor.item_added.connect(self._on_item_added)
        self._monitor.start()

        # 定时清理
        self._cleanup_timer = QTimer()
        self._cleanup_timer.timeout.connect(self._periodic_cleanup)
        self._cleanup_timer.start(self.CLEANUP_INTERVAL_MS)

    def _on_item_added(self, item_id: int):
        if item_id > 0 and self._main_window.isVisible():
            self._main_window.refresh()

    def _show_settings_from_tray(self):
        self._main_window.show_and_refresh()
        self._main_window._on_settings()

    def _quit(self):
        self._running = False
        self._monitor.stop()
        self._cleanup_timer.stop()
        QApplication.quit()

    def _periodic_cleanup(self):
        days = self._get_retention_days()
        self._storage.cleanup_expired(days)
        self._storage.cleanup_excess()

    def _get_retention_days(self) -> int:
        import json
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        config_path = os.path.join(appdata, "记忆板", "settings.json")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f).get(self.SETTINGS_KEY_DAYS, self.DEFAULT_DAYS)
        except Exception:
            return self.DEFAULT_DAYS

    @staticmethod
    def _load_icon():
        from utils.paths import get_icon_path
        path = get_icon_path()
        return QIcon(path) if path else QIcon()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("记忆板")
    app.setApplicationDisplayName("记忆板")
    app.setOrganizationName("ClipMemo")

    from utils.paths import get_qss_path
    qss_path = get_qss_path()
    if os.path.exists(qss_path):
        with open(qss_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

    clipboard_app = App()

    # 开机自启时带 --hidden 参数则隐藏，否则直接显示窗口
    if "--hidden" not in sys.argv:
        clipboard_app._main_window.show_and_refresh()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
