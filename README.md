# 🧊 记忆板 - Windows 历史粘贴板

一个简洁优雅的 Windows 剪贴板历史管理工具，自动记录文字和图片，支持搜索、收藏、置顶。

## ✨ 功能

- 🔄 **自动记录** — 后台监听剪贴板，文字和图片自动保存
- 🏷 **分类浏览** — 全部 / 文字 / 图片 / 收藏 四个标签
- ⭐ **收藏保护** — 收藏内容不会被自动清理
- 📌 **置顶 + 窗口置顶** — 重要内容钉在顶部，窗口可悬浮
- 🔍 **实时搜索** — 输入关键词即时过滤
- 🕐 **自动清理** — 1/3/5 天过期清理，416 条上限
- 🎨 **玻璃拟物 UI** — 半透明材质、深蓝渐变、3D 阴影
- 🖼 **图片缩略图** — 复制截图/图片直接显示预览

## 🚀 使用

1. 双击 `dist/记忆板.exe` 启动
2. 右下角托盘出现图标，左键点击打开窗口
3. 正常复制文字或图片，自动记录
4. 点击卡片重新粘贴，☆ 收藏，📌 置顶

## 🛠 技术栈

- Python 3.12 + PySide6 (Qt)
- SQLite 本地存储
- PyInstaller 打包为单文件 exe

## 📁 项目结构

```
├── src/
│   ├── main.py                 # 入口
│   ├── storage.py              # SQLite 数据层
│   ├── clipboard_monitor.py    # 剪贴板监听
│   ├── tray_manager.py         # 系统托盘
│   ├── models.py               # 数据模型
│   ├── ui/
│   │   ├── main_window.py      # 主窗口
│   │   ├── card_widget.py      # 卡片组件
│   │   ├── search_bar.py       # 搜索栏 + 标签
│   │   ├── settings_dialog.py  # 设置对话框
│   │   └── styles.qss          # 玻璃拟物样式
│   └── utils/
│       ├── image_handler.py    # 图片处理
│       ├── auto_start.py       # 开机自启
│       └── paths.py            # 资源路径
├── assets/                     # 图标
├── requirements.txt
├── build.py                    # 打包脚本
└── 启动记忆板.bat              # 启动脚本
```

## 🔧 开发

```bash
pip install -r requirements.txt
python -m src.main
```

## 📦 打包

```bash
python build.py
# 输出: dist/记忆板.exe (~47MB)
```

---

Made with ❤️ for Windows users.
