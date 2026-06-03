"""
SQLite 持久化层 — 统一管理设置 + 会话

数据库位置: data/app.db (与 data/chroma_db/ 平级)

表结构:
    settings — 键值对配置 (API Key, 模型名, ...)
    sessions — 多轮对话历史 (JSON messages)

不引入新依赖 — 使用 Python 标准库 sqlite3
"""

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from backend.config import ROOT_DIR

# ── 路径 ──
DB_DIR = ROOT_DIR / "data"
DB_PATH = DB_DIR / "app.db"

# ── 线程本地连接 (每个线程独立 connection) ──
_local = threading.local()


def _get_connection() -> sqlite3.Connection:
    """获取当前线程的 SQLite 连接 (自动创建)"""
    if not hasattr(_local, "conn") or _local.conn is None:
        DB_DIR.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")   # 写性能 + 读不阻塞写
        conn.execute("PRAGMA foreign_keys=ON")
        _local.conn = conn
    return _local.conn


# ═══════════════════════════════════════════════════════════
#  初始化
# ═══════════════════════════════════════════════════════════

def init_db():
    """建表 (幂等)"""
    conn = _get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id         TEXT PRIMARY KEY,
            title      TEXT NOT NULL DEFAULT '新对话',
            messages   TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_sessions_updated
            ON sessions(updated_at DESC);
    """)
    conn.commit()


# ═══════════════════════════════════════════════════════════
#  Settings CRUD
# ═══════════════════════════════════════════════════════════

def get_setting(key: str) -> Optional[str]:
    """读取单条配置"""
    conn = _get_connection()
    row = conn.execute(
        "SELECT value FROM settings WHERE key = ?", (key,)
    ).fetchone()
    return row["value"] if row else None


def get_all_settings() -> dict[str, str]:
    """读取全部配置"""
    conn = _get_connection()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


def set_setting(key: str, value: str):
    """写入单条配置 (INSERT OR REPLACE)"""
    conn = _get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, value),
    )
    conn.commit()


def set_settings_batch(items: dict[str, str]):
    """批量写入配置"""
    conn = _get_connection()
    conn.executemany(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        list(items.items()),
    )
    conn.commit()


def delete_setting(key: str):
    """删除单条配置"""
    conn = _get_connection()
    conn.execute("DELETE FROM settings WHERE key = ?", (key,))
    conn.commit()


# ═══════════════════════════════════════════════════════════
#  Sessions CRUD
# ═══════════════════════════════════════════════════════════

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_session(session_id: str, title: str = "新对话") -> dict:
    """创建新会话"""
    now = _now_iso()
    conn = _get_connection()
    conn.execute(
        """INSERT INTO sessions (id, title, messages, created_at, updated_at)
           VALUES (?, ?, '[]', ?, ?)""",
        (session_id, title, now, now),
    )
    conn.commit()
    return {
        "id": session_id,
        "title": title,
        "messages": [],
        "created_at": now,
        "updated_at": now,
    }


def list_sessions() -> list[dict]:
    """获取会话列表 (不含 messages 内容, 仅元信息)"""
    conn = _get_connection()
    rows = conn.execute(
        "SELECT id, title, created_at, updated_at FROM sessions ORDER BY updated_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def get_session(session_id: str) -> Optional[dict]:
    """获取单条会话 (含 messages)"""
    conn = _get_connection()
    row = conn.execute(
        "SELECT * FROM sessions WHERE id = ?", (session_id,)
    ).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["messages"] = json.loads(result["messages"])
    return result


def update_session(
    session_id: str,
    messages: list[dict],
    title: Optional[str] = None,
) -> dict:
    """更新会话 (消息 + 可选标题)"""
    now = _now_iso()
    conn = _get_connection()
    messages_json = json.dumps(messages, ensure_ascii=False)

    if title is not None:
        conn.execute(
            """UPDATE sessions SET messages = ?, title = ?, updated_at = ?
               WHERE id = ?""",
            (messages_json, title, now, session_id),
        )
    else:
        conn.execute(
            "UPDATE sessions SET messages = ?, updated_at = ? WHERE id = ?",
            (messages_json, now, session_id),
        )
    conn.commit()
    return {
        "id": session_id,
        "title": title or "",
        "messages": messages,
        "updated_at": now,
    }


def delete_session(session_id: str) -> bool:
    """删除会话, 返回是否存在"""
    conn = _get_connection()
    cur = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    return cur.rowcount > 0


def count_sessions() -> int:
    """会话总数"""
    conn = _get_connection()
    row = conn.execute("SELECT COUNT(*) AS cnt FROM sessions").fetchone()
    return row["cnt"]
