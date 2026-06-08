"""图片处理工具 — 缩略图生成与保存"""
import os

from PySide6.QtCore import Qt, QSize, QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage, QPixmap

THUMBNAIL_SIZE = QSize(120, 80)


def save_clipboard_image(qimage: QImage, directory: str, filename: str) -> str | None:
    """
    保存剪贴板图片到指定目录。
    自动转换为 ARGB32 格式以确保兼容性。
    返回原图路径，失败返回None。
    """
    try:
        os.makedirs(directory, exist_ok=True)

        # 转换为兼容格式（剪贴板图片格式可能不标准）
        if qimage.format() != QImage.Format.Format_ARGB32:
            qimage = qimage.convertToFormat(QImage.Format.Format_ARGB32)

        # 保存原图
        image_path = os.path.join(directory, f"{filename}.png")
        if not qimage.save(image_path, "PNG"):
            raise IOError("Failed to save PNG")

        # 生成缩略图
        thumbnail = generate_thumbnail(qimage)
        thumb_path = os.path.join(directory, f"{filename}_thumb.png")
        thumbnail.save(thumb_path, "PNG")

        return image_path
    except Exception as e:
        print(f"[记忆板] 图片保存失败: {e}")
        return None


def generate_thumbnail(qimage: QImage, size: QSize = THUMBNAIL_SIZE) -> QImage:
    """
    生成缩略图：缩放并居中裁剪（cover模式）
    """
    # 确保格式兼容
    if qimage.format() != QImage.Format.Format_ARGB32:
        qimage = qimage.convertToFormat(QImage.Format.Format_ARGB32)

    pixmap = QPixmap.fromImage(qimage)
    scaled = pixmap.scaled(
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - size.width()) // 2)
    y = max(0, (scaled.height() - size.height()) // 2)
    cropped = scaled.copy(x, y, size.width(), size.height())
    return cropped.toImage()


def hash_qimage(qimage: QImage) -> str:
    """对 QImage 内容做哈希（通过PNG字节流）"""
    import hashlib
    try:
        if qimage.format() != QImage.Format.Format_ARGB32:
            qimage = qimage.convertToFormat(QImage.Format.Format_ARGB32)
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        qimage.save(buf, "PNG")
        buf.close()
        return hashlib.md5(ba.data()).hexdigest()
    except Exception:
        return ""


def load_pixmap_safe(path: str, size: QSize = None) -> QPixmap | None:
    """安全加载图片为 QPixmap"""
    if not path or not os.path.exists(path):
        return None
    try:
        pixmap = QPixmap(path)
        if pixmap.isNull():
            return None
        if size:
            pixmap = pixmap.scaled(
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        return pixmap
    except Exception:
        return None
