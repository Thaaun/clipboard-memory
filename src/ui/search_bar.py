"""搜索栏 + 分类标签"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLineEdit, QPushButton, QButtonGroup,
)


class SearchBar(QWidget):
    """顶部搜索栏 + 分类标签"""

    search_changed = Signal(str)
    filter_changed = Signal(str)  # 'all' | 'text' | 'image' | 'favorites'
    settings_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SearchBar")
        self.setFixedHeight(96)
        self._setup_ui()

    def _setup_ui(self):
        from PySide6.QtWidgets import QVBoxLayout
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 4)
        root.setSpacing(6)

        # 第一行：搜索 + 设置 + 置顶按钮
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setObjectName("SearchInput")
        self._search_input.setPlaceholderText("🔍 搜索历史记录...")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self.search_changed.emit)

        self._settings_btn = QPushButton("⚙")
        self._settings_btn.setObjectName("SettingsBtn")
        self._settings_btn.setFixedSize(34, 34)
        self._settings_btn.setToolTip("设置")
        self._settings_btn.clicked.connect(self.settings_clicked.emit)

        row1.addWidget(self._search_input, 1)
        row1.addWidget(self._settings_btn)

        # 第二行：分类标签
        row2 = QHBoxLayout()
        row2.setSpacing(6)

        self._btn_group = QButtonGroup(self)
        labels = [("全部", "all"), ("文字", "text"), ("图片", "image"), ("收藏", "favorites")]
        for text, key in labels:
            btn = QPushButton(text)
            btn.setObjectName("TabBtn")
            btn.setCheckable(True)
            btn.setFixedHeight(28)
            btn.clicked.connect(lambda checked, k=key: self.filter_changed.emit(k))
            self._btn_group.addButton(btn)
            row2.addWidget(btn)
            if key == "all":
                btn.setChecked(True)
                self._tab_buttons = {key: btn}

        # 占位让标签靠左
        row2.addStretch()

        root.addLayout(row1)
        root.addLayout(row2)

    def set_active_tab(self, filter_type: str):
        """高亮指定标签"""
        for btn in self._btn_group.buttons():
            btn.setChecked(False)
        # 找到对应按钮
        for btn in self._btn_group.buttons():
            if btn.text() in ("全部", "文字", "图片", "收藏"):
                mapping = {"全部": "all", "文字": "text", "图片": "image", "收藏": "favorites"}
                if mapping.get(btn.text()) == filter_type:
                    btn.setChecked(True)

    def clear(self):
        self._search_input.clear()
