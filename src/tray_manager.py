"""系统托盘管理器"""
from PySide6.QtCore import QObject
from PySide6.QtGui import QIcon, QAction
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication


class TrayManager(QObject):
    """系统托盘管理：图标、右键菜单"""

    def __init__(self, toggle_callback, settings_callback, quit_callback, parent=None):
        super().__init__(parent)
        self._toggle_main = toggle_callback
        self._show_settings = settings_callback
        self._quit = quit_callback

        # 托盘图标
        self._tray = QSystemTrayIcon()
        self._tray.setIcon(self._load_icon())
        self._tray.setToolTip("记忆板 - 历史粘贴板")

        # 右键菜单
        menu = QMenu()
        show_action = QAction("📋 显示/隐藏主窗口", menu)
        show_action.triggered.connect(self._on_toggle)
        menu.addAction(show_action)

        menu.addSeparator()

        settings_action = QAction("⚙ 设置", menu)
        settings_action.triggered.connect(self._on_settings)
        menu.addAction(settings_action)

        menu.addSeparator()

        quit_action = QAction("❌ 退出", menu)
        quit_action.triggered.connect(self._on_quit)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)

        # 左键点击 = 显示/隐藏
        self._tray.activated.connect(self._on_activated)

        self._tray.show()

    # ---- 信号处理 ----

    def _on_activated(self, reason):
        """托盘图标点击"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            # 左键单击 = 切换显示/隐藏
            self._toggle_main()

    def _on_toggle(self):
        self._toggle_main()

    def _on_settings(self):
        self._show_settings()

    def _on_quit(self):
        self._quit()

    # ---- 辅助 ----

    @staticmethod
    def _load_icon() -> QIcon:
        """加载图标"""
        from utils.paths import get_icon_path
        path = get_icon_path()
        if path:
            return QIcon(path)
        # 回退：使用系统默认图标
        return QApplication.style().standardIcon(
            QApplication.style().StandardPixmap.SP_FileDialogListView
        )

    def show_toast(self, title: str, message: str):
        """显示气泡通知"""
        if self._tray.supportsMessages():
            self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 2000)
