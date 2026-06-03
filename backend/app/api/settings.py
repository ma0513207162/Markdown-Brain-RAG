"""
设置管理 API — settings CRUD + 连接测试
"""

import logging
from fastapi import APIRouter, HTTPException

from backend.app.db.database import (
    get_all_settings,
    get_setting,
    set_settings_batch,
)
from backend.config import settings as app_settings
from backend.app.db.database import get_setting

logger = logging.getLogger(__name__)
router = APIRouter()


def _sync_runtime_settings(payload: dict[str, str]):
    """将新保存的设置同步到运行时配置 (立即生效)"""
    key_map = {
        "DEEPSEEK_API_KEY": "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL": "DEEPSEEK_BASE_URL",
        "CHAT_MODEL": "CHAT_MODEL",
        "EMBEDDING_MODEL": "EMBEDDING_MODEL",
    }
    for payload_key, attr_name in key_map.items():
        if payload_key in payload:
            setattr(app_settings, attr_name, payload[payload_key])


def _mask_api_key(key: str) -> str:
    """将 API Key 脱敏: sk-xxxxxxxxxxxxf3a → sk-****f3a"""
    if len(key) <= 8:
        return "****"
    return key[:3] + "****" + key[-3:]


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

    # 补充默认值 (数据库中没有但配置文件中有)
    defaults = {
        "DEEPSEEK_API_KEY": app_settings.DEEPSEEK_API_KEY,
        "DEEPSEEK_BASE_URL": app_settings.DEEPSEEK_BASE_URL,
        "CHAT_MODEL": app_settings.CHAT_MODEL,
        "EMBEDDING_MODEL": app_settings.EMBEDDING_MODEL,
        "CHUNK_SIZE": str(app_settings.CHUNK_SIZE),
        "CHUNK_OVERLAP": str(app_settings.CHUNK_OVERLAP),
        "TOP_K": str(app_settings.TOP_K),
    }
    for k, v in defaults.items():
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

    # 简单校验: 如果传了 API Key, 检查格式
    api_key = payload.get("DEEPSEEK_API_KEY")
    if api_key is not None and api_key.strip() == "":
        raise HTTPException(status_code=400, detail="API Key 不能为空字符串")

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
