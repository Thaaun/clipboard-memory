"""数据模型定义"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ClipboardItem:
    """剪贴板记录"""
    id: Optional[int] = None
    type: str = "text"
    content: Optional[str] = None
    image_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    created_at: Optional[str] = None
    pinned: int = 0
    favorite: int = 0
    source_app: Optional[str] = None

    def formatted_time(self) -> str:
        """返回人性化的时间描述"""
        if not self.created_at:
            return "未知"
        try:
            dt = datetime.strptime(self.created_at, "%Y-%m-%d %H:%M:%S")
            now = datetime.now()
            diff = now - dt
            if diff.days > 0:
                return f"{diff.days} 天前"
            hours = diff.seconds // 3600
            if hours > 0:
                return f"{hours} 小时前"
            minutes = diff.seconds // 60
            if minutes > 0:
                return f"{minutes} 分钟前"
            return "刚刚"
        except Exception:
            return self.created_at
