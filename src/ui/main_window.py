"""主窗口 — 玻璃拟物风格 + 分类标签 + 置顶窗口"""
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QClipboard, QImage, QMouseEvent
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel,
    QApplication, QMessageBox, QPushButton, QHBoxLayout,
)

from storage import Storage
from models import ClipboardItem
from ui.card_widget import CardWidget
from ui.search_bar import SearchBar

PAGE_SIZE = 50


class TopButton(QPushButton):
    """置顶窗口按钮（右下角悬浮）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopButton")
        self.setFixedSize(36, 36)
        self.setToolTip("窗口置顶")
        self._on_top = False
        self.setText("📌")
        self.clicked.connect(self._toggle)

    def _toggle(self):
        self._on_top = not self._on_top
        w = self.window()
        flags = w.windowFlags()
        if self._on_top:
            w.setWindowFlags(flags | Qt.WindowType.WindowStaysOnTopHint)
            self.setProperty("active", True)
            self.setToolTip("取消置顶")
        else:
            w.setWindowFlags(flags & ~Qt.WindowType.WindowStaysOnTopHint)
            self.setProperty("active", False)
            self.setToolTip("窗口置顶")
        self.style().polish(self)
        w.show()  # 需要重新show来应用窗口标志


class MainWindow(QWidget):
    """主窗口"""

    def __init__(self, storage: Storage, monitor=None, parent=None):
        super().__init__(parent)
        self._storage = storage
        self._monitor = monitor
        self._cards: dict[int, CardWidget] = {}
        self._current_offset = 0
        self._search_query = ""
        self._filter_type = "all"
        self._loading = False
        self._all_loaded = False

        self._setup_ui()
        self._load_items()

    def _setup_ui(self):
        self.setWindowTitle("记忆板")
        self.setMinimumSize(400, 520)
        self.resize(440, 620)
        self.setObjectName("MainWindow")
        # 玻璃效果：透明背景 + 无边框
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        # 主布局（带圆角容器）
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(0)

        # 内容容器（圆角白色半透明背景）
        self._container = QWidget()
        self._container.setObjectName("MainContainer")
        container_layout = QVBoxLayout(self._container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # 自定义标题栏
        self._title_bar = self._make_title_bar()
        container_layout.addWidget(self._title_bar)

        # 搜索栏
        self._search_bar = SearchBar()
        self._search_bar.search_changed.connect(self._on_search)
        self._search_bar.filter_changed.connect(self._on_filter)
        self._search_bar.settings_clicked.connect(self._on_settings)
        container_layout.addWidget(self._search_bar)

        # 滚动区域
        self._scroll_area = QScrollArea()
        self._scroll_area.setObjectName("CardScroll")
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.verticalScrollBar().valueChanged.connect(self._on_scroll)

        self._card_container = QWidget()
        self._card_container.setObjectName("CardContainer")
        self._card_layout = QVBoxLayout(self._card_container)
        self._card_layout.setContentsMargins(8, 6, 8, 6)
        self._card_layout.setSpacing(8)
        self._card_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._empty_label = QLabel("还没有复制记录\n试着复制一些文字或图片吧~")
        self._empty_label.setObjectName("EmptyLabel")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._card_layout.addWidget(self._empty_label)

        self._scroll_area.setWidget(self._card_container)
        container_layout.addWidget(self._scroll_area, 1)

        # 底部状态栏
        self._status_bar = QLabel()
        self._status_bar.setObjectName("StatusBar")
        self._status_bar.setFixedHeight(28)
        self._status_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(self._status_bar)

        root.addWidget(self._container)

        # 右下角置顶按钮
        self._top_btn = TopButton(self)
        self._top_btn.move(self.width() - 50, self.height() - 50)

    def _make_title_bar(self) -> QWidget:
        """自定义标题栏：玻璃拟物风，带拖拽"""
        bar = QWidget()
        bar.setObjectName("TitleBar")
        bar.setFixedHeight(36)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(8)

        # Logo / 标题
        title = QLabel("🧊 记忆板")
        title.setObjectName("TitleLabel")

        # 最小化按钮
        min_btn = QPushButton("─")
        min_btn.setObjectName("WinBtn")
        min_btn.setFixedSize(28, 28)
        min_btn.clicked.connect(self.showMinimized)

        # 关闭按钮
        close_btn = QPushButton("✕")
        close_btn.setObjectName("WinBtnClose")
        close_btn.setFixedSize(28, 28)
        close_btn.clicked.connect(self.hide)

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(min_btn)
        layout.addWidget(close_btn)

        # 拖拽移动
        bar.mousePressEvent = self._title_press
        bar.mouseMoveEvent = self._title_move
        self._drag_pos = None

        return bar

    def _title_press(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def _title_move(self, event: QMouseEvent):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    # ---- 数据加载 ----

    def _load_items(self, append: bool = False):
        if self._loading:
            return
        self._loading = True

        if not append:
            self._current_offset = 0
            self._all_loaded = False
            self._clear_cards()

        items = self._storage.get_items(
            search_query=self._search_query,
            filter_type=self._filter_type,
            limit=PAGE_SIZE,
            offset=self._current_offset,
        )

        if len(items) < PAGE_SIZE:
            self._all_loaded = True

        for item in items:
            self._add_card(item)

        self._current_offset += len(items)
        self._update_status()
        self._update_empty_state()
        self._loading = False

    def _add_card(self, item: ClipboardItem):
        card = CardWidget(item)
        card.clicked.connect(self._on_card_clicked)
        card.pin_toggled.connect(self._on_pin_toggled)
        card.favorite_toggled.connect(self._on_fav_toggled)
        card.delete_clicked.connect(self._on_delete_clicked)
        # 插入到空状态提示之前
        idx = self._card_layout.count() - 1 if self._card_layout.count() > 0 else 0
        self._card_layout.insertWidget(idx, card)
        self._cards[item.id] = card

    def _clear_cards(self):
        for card in list(self._cards.values()):
            self._card_layout.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._current_offset = 0
        self._all_loaded = False

    def _update_status(self):
        stats = self._storage.get_stats(self._filter_type)
        total = stats["total"]
        if self._all_loaded:
            self._status_bar.setText(f"共 {total} 条记录 · 已显示全部")
        else:
            shown = len(self._cards)
            self._status_bar.setText(f"共 {total} 条记录 · 已显示 {shown} 条 · 滚动加载更多")

    def _update_empty_state(self):
        self._empty_label.setVisible(len(self._cards) == 0)

    # ---- 事件 ----

    def _on_search(self, query: str):
        self._search_query = query
        self._load_items(append=False)

    def _on_filter(self, filter_type: str):
        self._filter_type = filter_type
        self._search_query = ""
        self._search_bar.clear()
        self._load_items(append=False)

    def _on_scroll(self, value):
        scrollbar = self._scroll_area.verticalScrollBar()
        if scrollbar.maximum() - value < 20 and not self._all_loaded:
            self._load_items(append=True)

    def _on_card_clicked(self, item_id: int):
        """点击卡片：重新复制到剪贴板（不产生新记录）"""
        item = self._storage.get_item_by_id(item_id)
        if not item:
            return
        # 暂停监听，防止自身写入被当作新记录
        if self._monitor:
            self._monitor.pause(600)

        clipboard = QApplication.clipboard()
        if item.type == "text":
            clipboard.setText(item.content or "")
        elif item.type == "image" and item.image_path:
            image = QImage(item.image_path)
            if not image.isNull():
                clipboard.setImage(image)

        card = self._cards.get(item_id)
        if card:
            self._flash_card(card)

    def _on_pin_toggled(self, item_id: int):
        self._storage.toggle_pin(item_id)
        self._load_items(append=False)

    def _on_fav_toggled(self, item_id: int):
        self._storage.toggle_favorite(item_id)
        updated = self._storage.get_item_by_id(item_id)
        if updated:
            card = self._cards.get(item_id)
            if card:
                card.update_item(updated)
        # 如果在收藏tab且取消收藏，刷新列表
        if self._filter_type == "favorites" and updated and not updated.favorite:
            self._load_items(append=False)

    def _on_delete_clicked(self, item_id: int):
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除这条记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._storage.delete_item(item_id)
            card = self._cards.pop(item_id, None)
            if card:
                self._card_layout.removeWidget(card)
                card.deleteLater()
            self._update_status()
            self._update_empty_state()

    def _on_settings(self):
        from ui.settings_dialog import SettingsDialog
        days = self._get_current_days()
        dlg = SettingsDialog(days, self)
        if dlg.exec() == SettingsDialog.DialogCode.Accepted:
            new_days = dlg.get_days()
            self._save_setting("retention_days", new_days)
            self._storage.cleanup_expired(new_days)
            self._load_items(append=False)

    # ---- 公开方法 ----

    def refresh(self):
        self._load_items(append=False)

    def show_and_refresh(self):
        self.refresh()
        self.show()
        self.raise_()
        self.activateWindow()

    def toggle_visible(self):
        if self.isVisible() and not self.isMinimized():
            self.hide()
        else:
            self.show_and_refresh()

    def closeEvent(self, event):
        self.hide()
        event.ignore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 保持置顶按钮在右下角
        self._top_btn.move(self.width() - 52, self.height() - 52)

    # ---- 辅助 ----

    def _flash_card(self, card: CardWidget):
        original = card.styleSheet()
        card.setStyleSheet(
            "#ClipCard { background-color: rgba(232, 245, 233, 0.95);"
            "border: 1px solid rgba(102, 187, 106, 0.6); border-radius: 12px; }"
        )
        QTimer.singleShot(300, lambda: card.setStyleSheet(original))

    def _get_current_days(self) -> int:
        import os, json
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        config_path = os.path.join(appdata, "记忆板", "settings.json")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f).get("retention_days", 3)
        except Exception:
            return 3

    def _save_setting(self, key: str, value):
        import os, json
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        config_dir = os.path.join(appdata, "记忆板")
        os.makedirs(config_dir, exist_ok=True)
        config_path = os.path.join(config_dir, "settings.json")
        try:
            data = {}
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            data[key] = value
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
