"""剪贴板监听模块 — 定时轮询检测变化"""
import hashlib
import traceback
import uuid
from datetime import datetime

from PySide6.QtCore import QTimer, QObject, Signal
from PySide6.QtWidgets import QApplication

from storage import Storage
from utils.image_handler import save_clipboard_image, hash_qimage


class ClipboardMonitor(QObject):
    """剪贴板监听器，每500ms检查一次"""

    item_added = Signal(int)

    def __init__(self, storage: Storage, parent=None):
        super().__init__(parent)
        self._storage = storage
        self._last_text_hash = ""
        self._last_image_hash = ""
        self._paused = False
        self._timer = None

    def start(self):
        if self._timer is not None:
            return
        # 初始化基准哈希（延迟执行，确保 QApplication 完全就绪）
        QTimer.singleShot(800, self._init_hashes)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_clipboard)
        self._timer.start(500)

    def stop(self):
        if self._timer:
            self._timer.stop()
            self._timer = None

    def _init_hashes(self):
        """初始化时获取当前剪贴板基准"""
        try:
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            if text:
                self._last_text_hash = self._hash_text(text)
        except Exception:
            pass

    def pause(self, ms: int = 600):
        """暂停监听指定毫秒（防止自身写入剪贴板触发重复记录）"""
        self._paused = True
        QTimer.singleShot(ms, self._resume)

    def _resume(self):
        self._paused = False
        try:
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            if text:
                self._last_text_hash = self._hash_text(text)
            else:
                self._last_text_hash = ""
            self._last_image_hash = ""
        except Exception:
            pass

    def _check_clipboard(self):
        if self._paused:
            return
        try:
            clipboard = QApplication.clipboard()

            # 先检查图片
            image = clipboard.image()
            if image is not None and not image.isNull():
                img_hash = self._hash_image(image)
                if img_hash and img_hash != self._last_image_hash:
                    self._last_image_hash = img_hash
                    self._save_image(image)
                    return

            # 再检查文字
            text = clipboard.text()
            if text and text.strip():
                text_hash = self._hash_text(text)
                if text_hash != self._last_text_hash:
                    self._last_text_hash = text_hash
                    self._save_text(text.strip())
        except RuntimeError:
            # Qt 对象已被销毁等运行时错误，忽略
            pass
        except Exception:
            # 打印错误便于调试
            traceback.print_exc()

    def _save_text(self, text: str):
        try:
            source = self._get_active_window_title()
            item_id = self._storage.add_item(
                item_type="text", content=text, source_app=source
            )
            if item_id > 0:
                self._storage.cleanup_excess()
            self.item_added.emit(item_id)
        except Exception:
            traceback.print_exc()

    def _save_image(self, image):
        try:
            source = self._get_active_window_title()
            images_dir = self._storage.get_images_dir()
            filename = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
            image_path = save_clipboard_image(image, images_dir, filename)
            if image_path:
                # 缩略图路径修正：thumb 文件名与原图不同
                thumb_path = image_path.replace(".png", "_thumb.png")
                item_id = self._storage.add_item(
                    item_type="image", image_path=image_path,
                    thumbnail_path=thumb_path, source_app=source
                )
                if item_id > 0:
                    self._storage.cleanup_excess()
                self.item_added.emit(item_id)
        except Exception:
            traceback.print_exc()

    @staticmethod
    def _hash_text(text: str) -> str:
        return hashlib.md5(text.encode("utf-8", errors="replace")).hexdigest()

    @staticmethod
    def _hash_image(image) -> str:
        return hash_qimage(image)

    @staticmethod
    def _get_active_window_title() -> str:
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                return buffer.value[:30]
        except Exception:
            pass
        return ""
