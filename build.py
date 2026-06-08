"""PyInstaller 打包脚本"""
import os
import sys
import PyInstaller.__main__

# 项目根目录
root = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(root, "src")
assets = os.path.join(root, "assets")

# 图标路径
icon_path = os.path.join(assets, "icon.ico")

args = [
    os.path.join(src, "main.py"),
    "--name=记忆板",
    f"--icon={icon_path}",
    "--onefile",            # 单文件 exe
    "--windowed",           # 不显示控制台窗口
    "--noconfirm",
    "--clean",
    f"--paths={src}",        # 告诉 PyInstaller 在 src 目录搜索模块
    "--add-data", f"{assets}{os.pathsep}assets",
    "--add-data", f"{os.path.join(src, 'ui', 'styles.qss')}{os.pathsep}ui",
    "--hidden-import", "PySide6.QtCore",
    "--hidden-import", "PySide6.QtGui",
    "--hidden-import", "PySide6.QtWidgets",
    "--hidden-import", "PySide6.QtNetwork",
    "--hidden-import", "winreg",
    "--hidden-import", "ctypes",
    "--collect-submodules", "PySide6.QtCore",
    "--collect-submodules", "PySide6.QtGui",
    "--collect-submodules", "PySide6.QtWidgets",
    "--collect-submodules", "PySide6.QtNetwork",
    # 排除不需要的大型模块以减小体积
    "--exclude-module", "PySide6.QtQml",
    "--exclude-module", "PySide6.QtQuick",
    "--exclude-module", "PySide6.QtOpenGL",
    "--exclude-module", "PySide6.QtSvg",
    "--exclude-module", "PySide6.QtWebEngine",
    "--exclude-module", "PySide6.QtWebChannel",
    "--exclude-module", "PySide6.QtWebSockets",
    "--exclude-module", "PySide6.QtBluetooth",
    "--exclude-module", "PySide6.QtNfc",
    "--exclude-module", "PySide6.QtSensors",
    "--exclude-module", "PySide6.QtSerialPort",
    "--exclude-module", "PySide6.QtSql",
    "--exclude-module", "PySide6.QtTest",
    "--exclude-module", "PySide6.QtXml",
    "--exclude-module", "PySide6.QtPrintSupport",
    "--exclude-module", "PySide6.QtHelp",
    "--exclude-module", "PySide6.QtLocation",
    "--exclude-module", "PySide6.QtPositioning",
    "--exclude-module", "PySide6.QtRemoteObjects",
    "--exclude-module", "PySide6.QtScxml",
    "--exclude-module", "PySide6.QtTextToSpeech",
    "--exclude-module", "PySide6.Qt3DCore",
    "--exclude-module", "PySide6.Qt3DInput",
    "--exclude-module", "PySide6.Qt3DRender",
    "--exclude-module", "PySide6.QtDataVisualization",
    "--exclude-module", "PySide6.QtCharts",
]

PyInstaller.__main__.run(args)
