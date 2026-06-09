"""
设置管理 API — settings CRUD + 连接测试
"""

import logging
from fastapi import APIRouter, HTTPException

from backend.app.db.database import (
    get_all_settings,
    set_settings_batch,
)
from backend.config import settings as app_settings

logger = logging.getLogger(__name__)
router = APIRouter()


def _sync_runtime_settings(payload: dict[str, str]):
    """将新保存的设置同步到运行时配置 (立即生效)"""
    key_map = {
        "DEEPSEEK_API_KEY": "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL": "DEEPSEEK_BASE_URL",
        "CHAT_MODEL": "CHAT_MODEL",
    }
    for payload_key, attr_name in key_map.items():
        if payload_key in payload:
            setattr(app_settings, attr_name, payload[payload_key])

    # 数值型字段
    numeric_fields = {
        "CHUNK_SIZE": int,
        "CHUNK_OVERLAP": int,
        "TOP_K": int,
        "SCORE_THRESHOLD": float,
        "TEMPERATURE": float,
        "MAX_TOKENS": int,
        "TOP_P": float,
        "MAX_HISTORY": int,
    }
    for key, cast_type in numeric_fields.items():
        if key in payload:
            try:
                setattr(app_settings, key, cast_type(payload[key]))
            except (ValueError, TypeError):
                pass

    # 字符串字段
    if "SYSTEM_PROMPT" in payload:
        app_settings.SYSTEM_PROMPT = payload["SYSTEM_PROMPT"]


def _mask_api_key(key: str) -> str:
    """将 API Key 脱敏: sk-62a49...8f5f"""
    if len(key) <= 8:
        return "***********************"
    prefix = key[:8]
    suffix = key[-4:]
    return f"{prefix}***********************{suffix}"


# ═══════════════════════════════════════════════════════════
#  GET /settings — 获取全部设置 (API Key 脱敏)
# ═══════════════════════════════════════════════════════════

@router.get("/settings")
async def list_settings():
    """返回所有设置项, API Key 自动脱敏"""
    all_settings = get_all_settings()
    result = {}

    for key, value in all_settings.items():
        if "api_key" in key.lower() or "apikey" in key.lower():
            result[key] = _mask_api_key(value) if value else ""
        else:
            result[key] = value

    # 补充配置文件中存在但 DB 中未设置的默认值（仅当 DB 无值时）
    env_defaults = {
        "DEEPSEEK_API_KEY": app_settings.DEEPSEEK_API_KEY,
        "DEEPSEEK_BASE_URL": app_settings.DEEPSEEK_BASE_URL,
        "CHAT_MODEL": app_settings.CHAT_MODEL,
        "CHUNK_SIZE": str(app_settings.CHUNK_SIZE),
        "CHUNK_OVERLAP": str(app_settings.CHUNK_OVERLAP),
        "TOP_K": str(app_settings.TOP_K),
        "SCORE_THRESHOLD": str(app_settings.SCORE_THRESHOLD),
        "TEMPERATURE": str(app_settings.TEMPERATURE),
        "MAX_TOKENS": str(app_settings.MAX_TOKENS),
        "TOP_P": str(app_settings.TOP_P),
        "MAX_HISTORY": str(app_settings.MAX_HISTORY),
        "SYSTEM_PROMPT": app_settings.SYSTEM_PROMPT,
    }
    for k, v in env_defaults.items():
        if k not in result:
            if "api_key" in k.lower():
                result[k] = _mask_api_key(v) if v else ""
            else:
                result[k] = v

    return result


# ═══════════════════════════════════════════════════════════
#  POST /settings — 批量保存设置
# ═══════════════════════════════════════════════════════════

@router.post("/settings")
async def save_settings(payload: dict[str, str]):
    """批量保存设置

    请求体: {"DEEPSEEK_API_KEY": "sk-xxx", "CHAT_MODEL": "deepseek-chat", ...}
    返回: {"status": "ok", "updated_count": N}
    """
    if not payload:
        raise HTTPException(status_code=400, detail="请求体不能为空")

    set_settings_batch(payload)

    # ── 更新运行时配置 (立即生效, 无需重启) ──
    _sync_runtime_settings(payload)

    saved_count = len(payload)
    logger.info(f"设置已保存: {saved_count} 项")
    return {
        "status": "ok",
        "updated_count": saved_count,
    }


# ═══════════════════════════════════════════════════════════
#  POST /settings/test — 测试 API Key 连通性
# ═══════════════════════════════════════════════════════════

@router.post("/settings/test")
async def test_api_key(payload: dict[str, str]):
    """用给定的 API Key / Base URL 测试连通性

    请求体: {"DEEPSEEK_API_KEY": "sk-xxx", "DEEPSEEK_BASE_URL": "https://api.deepseek.com"}
    返回: {"status": "ok" / "error", "message": "..."}
    """
    api_key = payload.get("DEEPSEEK_API_KEY") or app_settings.DEEPSEEK_API_KEY
    base_url = payload.get("DEEPSEEK_BASE_URL") or app_settings.DEEPSEEK_BASE_URL

    if not api_key:
        return {"status": "error", "message": "API Key 不能为空"}

    # 调 DeepSeek 模型列表 API 验证
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url=base_url)
        # 轻量调用: 列表模型 (不消耗 token)
        models = client.models.list()
        model_names = [m.id for m in models]

        return {
            "status": "ok",
            "message": f"✅ 连接成功！可用模型: {', '.join(model_names[:5])}…",
        }
    except Exception as e:
        error_msg = str(e)
        logger.warning(f"API Key 测试失败: {error_msg}")
        return {"status": "error", "message": f"❌ 连接失败: {error_msg}"}
