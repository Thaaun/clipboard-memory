"""设置对话框"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QRadioButton, QPushButton, QCheckBox, QButtonGroup, QWidget,
)

from utils.auto_start import is_auto_start_enabled, enable_auto_start, disable_auto_start


class SettingsDialog(QDialog):
    """设置对话框：存储时长 + 开机自启"""

    def __init__(self, current_days: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setFixedSize(320, 260)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint
        )
        self.setObjectName("SettingsDialog")
        self._result_days = current_days
        self._setup_ui(current_days)

    def _setup_ui(self, current_days: int):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # 标题
        title = QLabel("设置")
        title.setObjectName("SettingsTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # 存储时长
        retention_label = QLabel("历史保留时长")
        retention_label.setObjectName("SettingsLabel")
        layout.addWidget(retention_label)

        self._day_group = QButtonGroup(self)
        radio_layout = QHBoxLayout()
        radio_layout.setSpacing(20)

        self._radio_1 = QRadioButton("1 天")
        self._radio_3 = QRadioButton("3 天")
        self._radio_5 = QRadioButton("5 天")

        for r in (self._radio_1, self._radio_3, self._radio_5):
            r.setObjectName("DayRadio")
            self._day_group.addButton(r)
            radio_layout.addWidget(r)

        # 设置当前值
        if current_days == 1:
            self._radio_1.setChecked(True)
        elif current_days == 5:
            self._radio_5.setChecked(True)
        else:
            self._radio_3.setChecked(True)

        layout.addLayout(radio_layout)

        # 开机自启
        self._auto_start_check = QCheckBox("开机自动启动")
        self._auto_start_check.setObjectName("AutoStartCheck")
        self._auto_start_check.setChecked(is_auto_start_enabled())
        layout.addWidget(self._auto_start_check)

        layout.addSpacing(8)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self._save_btn = QPushButton("保存")
        self._save_btn.setObjectName("SaveBtn")
        self._save_btn.setFixedHeight(36)
        self._save_btn.clicked.connect(self._on_save)

        self._cancel_btn = QPushButton("取消")
        self._cancel_btn.setObjectName("CancelBtn")
        self._cancel_btn.setFixedHeight(36)
        self._cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self._cancel_btn, 1)
        btn_layout.addWidget(self._save_btn, 1)

        layout.addLayout(btn_layout)

    def _on_save(self):
        """保存设置"""
        if self._radio_1.isChecked():
            self._result_days = 1
        elif self._radio_5.isChecked():
            self._result_days = 5
        else:
            self._result_days = 3

        # 处理自启动
        if self._auto_start_check.isChecked():
            enable_auto_start()
        else:
            disable_auto_start()

        self.accept()

    def get_days(self) -> int:
        return self._result_days
