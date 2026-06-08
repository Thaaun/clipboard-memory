"""SQLite 数据存储层"""
import os
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Optional

from models import ClipboardItem


class Storage:
    """剪贴板数据存储管理"""

    MAX_ITEMS = 416

    def __init__(self):
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        self._data_dir = os.path.join(appdata, "记忆板")
        self._images_dir = os.path.join(self._data_dir, "images")
        os.makedirs(self._images_dir, exist_ok=True)

        self._db_path = os.path.join(self._data_dir, "clipboard.db")
        self._lock = threading.Lock()
        self._init_db()
        self._migrate_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        with self._lock:
            conn = self._get_conn()
            conn.execute("""
                CREATE TABLE IF NOT EXISTS clipboard_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL CHECK(type IN ('text', 'image')),
                    content TEXT,
                    image_path TEXT,
                    thumbnail_path TEXT,
                    created_at TEXT DEFAULT (datetime('now', 'localtime')),
                    pinned INTEGER DEFAULT 0,
                    source_app TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON clipboard_items(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pinned ON clipboard_items(pinned)")
            conn.commit()
            conn.close()

    def _migrate_db(self):
        """数据库迁移：兼容旧版本"""
        with self._lock:
            conn = self._get_conn()
            cols = [r[1] for r in conn.execute("PRAGMA table_info(clipboard_items)").fetchall()]
            if "favorite" not in cols:
                conn.execute("ALTER TABLE clipboard_items ADD COLUMN favorite INTEGER DEFAULT 0")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_favorite ON clipboard_items(favorite)")
            conn.commit()
            conn.close()

    # ---- 增删改查 ----

    def add_item(self, item_type: str, content: Optional[str] = None,
                 image_path: Optional[str] = None,
                 thumbnail_path: Optional[str] = None,
                 source_app: Optional[str] = None) -> int:
        with self._lock:
            conn = self._get_conn()
            cursor = conn.execute(
                """INSERT INTO clipboard_items
                   (type, content, image_path, thumbnail_path, source_app)
                   VALUES (?, ?, ?, ?, ?)""",
                (item_type, content, image_path, thumbnail_path, source_app)
            )
            item_id = cursor.lastrowid
            conn.commit()

            # 去重：与最新一条比较
            row = conn.execute(
                "SELECT id, content FROM clipboard_items WHERE id < ? ORDER BY id DESC LIMIT 1",
                (item_id,)
            ).fetchone()
            conn.close()

            if row and item_type == "text" and row["content"] == content:
                self.delete_item(item_id)
                return -1
            return item_id

    def get_items(self, search_query: str = "", filter_type: str = "all",
                  limit: int = 50, offset: int = 0) -> list[ClipboardItem]:
        """查询记录列表
        filter_type: 'all' | 'text' | 'image' | 'favorites'
        """
        with self._lock:
            conn = self._get_conn()
            wheres = []
            params = []

            if filter_type == "favorites":
                wheres.append("favorite = 1")
            elif filter_type == "text":
                wheres.append("type = 'text'")
            elif filter_type == "image":
                wheres.append("type = 'image'")

            if search_query:
                wheres.append("(type = 'text' AND content LIKE ?)")
                params.append(f"%{search_query}%")

            where_clause = " WHERE " + " AND ".join(wheres) if wheres else ""
            params.extend([limit, offset])

            sql = f"""SELECT * FROM clipboard_items{where_clause}
                       ORDER BY pinned DESC, favorite DESC, created_at DESC
                       LIMIT ? OFFSET ?"""
            rows = conn.execute(sql, params).fetchall()
            conn.close()
            return [self._row_to_item(r) for r in rows]

    def get_item_by_id(self, item_id: int) -> Optional[ClipboardItem]:
        with self._lock:
            conn = self._get_conn()
            row = conn.execute("SELECT * FROM clipboard_items WHERE id = ?", (item_id,)).fetchone()
            conn.close()
            return self._row_to_item(row) if row else None

    def toggle_pin(self, item_id: int) -> int:
        with self._lock:
            conn = self._get_conn()
            row = conn.execute("SELECT pinned FROM clipboard_items WHERE id = ?", (item_id,)).fetchone()
            if not row:
                conn.close(); return 0
            new_state = 0 if row["pinned"] else 1
            conn.execute("UPDATE clipboard_items SET pinned = ? WHERE id = ?", (new_state, item_id))
            conn.commit(); conn.close()
            return new_state

    def toggle_favorite(self, item_id: int) -> int:
        with self._lock:
            conn = self._get_conn()
            row = conn.execute("SELECT favorite FROM clipboard_items WHERE id = ?", (item_id,)).fetchone()
            if not row:
                conn.close(); return 0
            new_state = 0 if row["favorite"] else 1
            conn.execute("UPDATE clipboard_items SET favorite = ? WHERE id = ?", (new_state, item_id))
            conn.commit(); conn.close()
            return new_state

    def delete_item(self, item_id: int):
        with self._lock:
            conn = self._get_conn()
            row = conn.execute(
                "SELECT image_path, thumbnail_path FROM clipboard_items WHERE id = ?", (item_id,)
            ).fetchone()
            if row:
                for path in (row["image_path"], row["thumbnail_path"]):
                    if path and os.path.exists(path):
                        try: os.remove(path)
                        except OSError: pass
                conn.execute("DELETE FROM clipboard_items WHERE id = ?", (item_id,))
                conn.commit()
            conn.close()

    def get_stats(self, filter_type: str = "all") -> dict:
        with self._lock:
            conn = self._get_conn()
            if filter_type == "favorites":
                total = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_items WHERE favorite=1").fetchone()["cnt"]
            elif filter_type == "text":
                total = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_items WHERE type='text'").fetchone()["cnt"]
            elif filter_type == "image":
                total = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_items WHERE type='image'").fetchone()["cnt"]
            else:
                total = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_items").fetchone()["cnt"]
            conn.close()
            return {"total": total}

    # ---- 清理策略 ----

    def cleanup_expired(self, days: int):
        """清理超过指定天数的非置顶、非收藏记录"""
        with self._lock:
            cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            conn = self._get_conn()
            rows = conn.execute(
                """SELECT image_path, thumbnail_path FROM clipboard_items
                   WHERE pinned = 0 AND favorite = 0 AND created_at < ?""",
                (cutoff,)
            ).fetchall()
            for row in rows:
                for path in (row["image_path"], row["thumbnail_path"]):
                    if path and os.path.exists(path):
                        try: os.remove(path)
                        except OSError: pass
            conn.execute(
                """DELETE FROM clipboard_items
                   WHERE pinned = 0 AND favorite = 0 AND created_at < ?""",
                (cutoff,)
            )
            conn.commit(); conn.close()

    def cleanup_excess(self, max_count: int = MAX_ITEMS):
        """超出上限时删除最旧的非置顶、非收藏记录"""
        with self._lock:
            conn = self._get_conn()
            total = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_items").fetchone()["cnt"]
            if total <= max_count:
                conn.close(); return
            excess = total - max_count
            rows = conn.execute(
                """SELECT id, image_path, thumbnail_path FROM clipboard_items
                   WHERE pinned = 0 AND favorite = 0
                   ORDER BY created_at ASC LIMIT ?""",
                (excess,)
            ).fetchall()
            for row in rows:
                for path in (row["image_path"], row["thumbnail_path"]):
                    if path and os.path.exists(path):
                        try: os.remove(path)
                        except OSError: pass
                conn.execute("DELETE FROM clipboard_items WHERE id = ?", (row["id"],))
            conn.commit(); conn.close()

    def get_images_dir(self) -> str:
        return self._images_dir

    def _row_to_item(self, row) -> ClipboardItem:
        return ClipboardItem(
            id=row["id"], type=row["type"],
            content=row["content"], image_path=row["image_path"],
            thumbnail_path=row["thumbnail_path"], created_at=row["created_at"],
            pinned=row["pinned"],
            favorite=row["favorite"] if "favorite" in row.keys() else 0,
            source_app=row["source_app"],
        )
