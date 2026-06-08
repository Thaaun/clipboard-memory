"""资源路径工具 — 兼容开发模式和 PyInstaller 打包模式"""
import os
import sys


def _get_src_dir() -> str:
    """获取源码目录"""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        # paths.py 在 src/utils/ 下，向上两级到 src/
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_project_dir() -> str:
    """获取项目根目录"""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        # paths.py 在 src/utils/ 下，向上三级到项目根
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def get_asset_path(filename: str) -> str:
    """获取资源文件完整路径（如图标）"""
    return os.path.join(_get_project_dir(), "assets", filename)


def get_icon_path() -> str:
    """获取应用图标路径"""
    png = get_asset_path("icon.png")
    ico = get_asset_path("icon.ico")
    if os.path.exists(ico):
        return ico
    if os.path.exists(png):
        return png
    return ""


def get_qss_path() -> str:
    """获取样式表路径"""
    return os.path.join(_get_src_dir(), "ui", "styles.qss")
