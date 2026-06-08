"""卡片组件 — 单条剪贴板记录（玻璃拟物风格）"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QFont, QColor
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QWidget, QSizePolicy, QGraphicsDropShadowEffect,
)

from models import ClipboardItem
from utils.image_handler import load_pixmap_safe

TEXT_PREVIEW_LENGTH = 80


class CardWidget(QFrame):
    """剪贴板记录卡片"""

    clicked = Signal(int)
    pin_toggled = Signal(int)
    favorite_toggled = Signal(int)
    delete_clicked = Signal(int)

    def __init__(self, item: ClipboardItem, parent=None):
        super().__init__(parent)
        self._item = item
        self._setup_ui()
        self._apply_data()

    def _setup_ui(self):
        self.setObjectName("ClipCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # 3D 阴影效果
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(12)
        shadow.setXOffset(0)
        shadow.setYOffset(2)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(shadow)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(10, 8, 6, 8)
        outer.setSpacing(8)

        # --- 缩略图（图片类型） ---
        self._thumb_label = QLabel()
        self._thumb_label.setFixedSize(56, 42)
        self._thumb_label.setObjectName("ThumbLabel")
        self._thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._thumb_label.hide()

        # --- 内容区 ---
        mid = QVBoxLayout()
        mid.setSpacing(3)

        self._content_label = QLabel()
        self._content_label.setObjectName("ContentLabel")
        self._content_label.setWordWrap(True)
        self._content_label.setMaximumHeight(36)
        self._content_label.setTextFormat(Qt.TextFormat.PlainText)

        self._meta_label = QLabel()
        self._meta_label.setObjectName("MetaLabel")

        mid.addWidget(self._content_label)
        mid.addWidget(self._meta_label)

        # --- 右侧按钮 ---
        right = QVBoxLayout()
        right.setSpacing(1)
        right.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._fav_btn = self._make_icon_btn("☆", "FavBtn", "收藏")
        self._fav_btn.clicked.connect(self._on_fav)

        self._pin_btn = self._make_icon_btn("📍", "PinBtn", "置顶")
        self._pin_btn.clicked.connect(self._on_pin)

        self._delete_btn = self._make_icon_btn("✕", "DeleteBtn", "删除")
        self._delete_btn.clicked.connect(self._on_delete)

        right.addWidget(self._fav_btn)
        right.addWidget(self._pin_btn)
        right.addWidget(self._delete_btn)

        # --- 组装 ---
        outer.addWidget(self._thumb_label)
        outer.addLayout(mid, 1)
        outer.addLayout(right, 0)

        self.mousePressEvent = self._on_click

    def _make_icon_btn(self, text, obj_name, tooltip):
        btn = QPushButton(text)
        btn.setObjectName(obj_name)
        btn.setFixedSize(22, 22)
        btn.setToolTip(tooltip)
        return btn

    def _apply_data(self):
        item = self._item

        # 内容预览
        if item.type == "text":
            text = item.content or ""
            if len(text) > TEXT_PREVIEW_LENGTH:
                text = text[:TEXT_PREVIEW_LENGTH] + "..."
            text = text.replace("\n", " ").replace("\r", " ")
            self._content_label.setText(text)
            self._thumb_label.hide()
        else:
            self._content_label.setText("[图片]")
            thumb_path = item.thumbnail_path or item.image_path
            pixmap = load_pixmap_safe(thumb_path)
            if pixmap:
                scaled = pixmap.scaled(56, 42, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                       Qt.TransformationMode.SmoothTransformation)
                self._thumb_label.setPixmap(scaled)
            else:
                self._thumb_label.setText("🖼")
            self._thumb_label.show()

        # 时间 + 来源
        time_str = item.formatted_time()
        meta_parts = [time_str]
        if item.source_app:
            meta_parts.append(f"来自 {item.source_app}")
        self._meta_label.setText(" · ".join(meta_parts))

        # 按钮状态
        if item.favorite:
            self._fav_btn.setText("★")
            self._fav_btn.setProperty("active", True)
        else:
            self._fav_btn.setText("☆")
            self._fav_btn.setProperty("active", False)

        if item.pinned:
            self._pin_btn.setText("📌")
            self._pin_btn.setProperty("active", True)
        else:
            self._pin_btn.setText("📍")
            self._pin_btn.setProperty("active", False)

        # 刷新样式
        for btn in (self._fav_btn, self._pin_btn):
            btn.style().polish(btn)

        self.setProperty("pinned", item.pinned)
        self.setProperty("favorite", item.favorite)
        self.style().polish(self)

    # ---- 事件 ----

    def _on_click(self, event):
        self.clicked.emit(self._item.id)

    def _on_fav(self):
        self.favorite_toggled.emit(self._item.id)

    def _on_pin(self):
        self.pin_toggled.emit(self._item.id)

    def _on_delete(self):
        self.delete_clicked.emit(self._item.id)

    def update_item(self, item: ClipboardItem):
        self._item = item
        self._apply_data()

    def item_id(self) -> int:
        return self._item.id
