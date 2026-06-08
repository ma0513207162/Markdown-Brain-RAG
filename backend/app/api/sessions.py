"""
会话管理 API — sessions CRUD

统一通过后端 SQLite 持久化，替代前端 localStorage。
"""

import logging
from fastapi import APIRouter, HTTPException

from backend.app.db.database import (
    create_session as db_create_session,
    list_sessions as db_list_sessions,
    get_session as db_get_session,
    update_session as db_update_session,
    delete_session as db_delete_session,
    toggle_pin_session as db_toggle_pin_session,
)

logger = logging.getLogger(__name__)
router = APIRouter()

_id_counter: int = 0


def _generate_id() -> str:
    """生成形如 session_1712345678901_0 的唯一 ID"""
    global _id_counter
    import time
    _id_counter += 1
    ts = int(time.time() * 1000)
    return f"session_{ts}_{_id_counter}"


# ═══════════════════════════════════════════════════════════
#  GET /sessions — 会话列表
# ═══════════════════════════════════════════════════════════

@router.get("/sessions")
async def list_sessions():
    """获取所有会话元信息（不含 messages 正文），按 updated_at 倒序"""
    sessions = db_list_sessions()
    return sessions


# ═══════════════════════════════════════════════════════════
#  POST /sessions — 创建新会话
# ═══════════════════════════════════════════════════════════

@router.post("/sessions")
async def create_session():
    """创建一个新会话, 返回会话对象"""
    session_id = _generate_id()
    session = db_create_session(session_id)
    logger.info(f"新会话已创建: {session_id}")
    return session


# ═══════════════════════════════════════════════════════════
#  GET /sessions/{session_id} — 获取单条会话 (含 messages)
# ═══════════════════════════════════════════════════════════

@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取指定会话的完整数据 (含 messages)"""
    session = db_get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"会话 '{session_id}' 不存在")
    return session


# ═══════════════════════════════════════════════════════════
#  PUT /sessions/{session_id} — 更新会话 (消息/标题)
# ═══════════════════════════════════════════════════════════

@router.put("/sessions/{session_id}")
async def update_session(session_id: str, payload: dict):
    """更新会话

    请求体 (所有字段可选):
        messages: list[{"role":"user"/"assistant"/"error", "content":"...", "sources":[...]}]
        title:    str (自动截取第一条用户消息作标题)

    返回: 更新后的会话对象
    """
    messages = payload.get("messages")
    title = payload.get("title")

    if messages is None and title is None:
        raise HTTPException(
            status_code=400,
            detail="至少需提供 messages 或 title 之一",
        )

    session = db_get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"会话 '{session_id}' 不存在")

    updated = db_update_session(
        session_id=session_id,
        messages=messages if messages is not None else session["messages"],
        title=title if title is not None else session["title"],
    )
    return updated


# ═══════════════════════════════════════════════════════════
#  PUT /sessions/{session_id}/pin — 切换固定状态
# ═══════════════════════════════════════════════════════════

@router.put("/sessions/{session_id}/pin")
async def toggle_pin_session(session_id: str):
    """切换会话的固定/取消固定状态"""
    session = db_toggle_pin_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"会话 '{session_id}' 不存在")
    logger.info(f"会话固定状态已切换: {session_id}, pinned={session['pinned']}")
    return session


# ═══════════════════════════════════════════════════════════
#  DELETE /sessions/{session_id} — 删除会话
# ═══════════════════════════════════════════════════════════

@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除指定会话"""
    deleted = db_delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"会话 '{session_id}' 不存在")
    logger.info(f"会话已删除: {session_id}")
    return {"status": "ok", "message": "会话已删除"}
