"""
Markdown-Brain-RAG — FastAPI 服务入口

启动方式:
    uvicorn backend.main:app --reload          # 本地开发
    python run.py                               # 跨平台一键启动
    docker compose up -d                        # 容器化部署
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.api.settings import router as settings_router
from backend.app.api.sessions import router as sessions_router
from backend.app.db.database import init_db, get_setting

# 确保日志能输出到终端 (uvicorn 环境)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
    force=True,
)
logger = logging.getLogger("backend.main")


# ── 启动 / 关闭生命周期 ──

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动时的初始化检查"""
    from backend.config import settings
    from pathlib import Path

    # ── 1. 初始化 SQLite ──
    init_db()
    logger.info(f"🗄️  SQLite 已就绪: data/app.db")

    # ── 2. 从 DB 加载全部运行时配置 (优先于 .env) ──
    # Embedding 使用本地 sentence-transformers，不需要 API Key
    _db_overrides = {
        "DEEPSEEK_API_KEY": str,
        "DEEPSEEK_BASE_URL": str,
        "CHAT_MODEL": str,
        "CHUNK_SIZE": int,
        "CHUNK_OVERLAP": int,
        "TOP_K": int,
        "SCORE_THRESHOLD": float,
        "TEMPERATURE": float,
        "MAX_TOKENS": int,
        "TOP_P": float,
        "MAX_HISTORY": int,
        "SYSTEM_PROMPT": str,
    }
    for key, cast in _db_overrides.items():
        val = get_setting(key)
        if val is not None:
            try:
                setattr(settings, key, cast(val))
            except (ValueError, TypeError):
                logger.warning(f"设置 {key} 的值 '{val}' 无法转换为 {cast.__name__}，跳过")
            else:
                logger.info(f"⚙️  {key} 已从 DB 加载")

    # ── 3. 启动检查: Chat API Key ──
    # 注: 索引和搜索使用本地 sentence-transformers 模型，无需 API Key
    if not settings.DEEPSEEK_API_KEY:
        logger.warning("=" * 60)
        logger.warning("  ⚠️  DEEPSEEK_API_KEY 未配置!")
        logger.warning("  请在 .env 文件或前端设置页中填入你的 DeepSeek API Key")
        logger.warning("=" * 60)
        logger.warning("  服务已启动, 以下功能正常使用:")
        logger.warning("    ✅ 全量索引  (POST /api/index/refresh)  — 本地模型")
        logger.warning("    ✅ 语义搜索  (GET  /api/search)          — 本地模型")
        logger.warning("    ❌ RAG 对话  (POST /api/chat/stream)     — 需 API Key")
        logger.warning("=" * 60)
    elif settings.DEEPSEEK_API_KEY == "sk-your-deepseek-api-key-here":
        logger.warning("=" * 60)
        logger.warning("  ⚠️  DEEPSEEK_API_KEY 为默认占位符!")
        logger.warning(f"  当前值: {settings.DEEPSEEK_API_KEY}")
        logger.warning("  请替换为真实的 API Key")
        logger.warning("=" * 60)
    else:
        key_masked = settings.DEEPSEEK_API_KEY[:8] + "****"
        logger.info(f"✅ DeepSeek API Key 已配置: {key_masked}")
        logger.info(f"   Base URL: {settings.DEEPSEEK_BASE_URL}")
        logger.info(f"   Chat Model: {settings.CHAT_MODEL}")
        logger.info(f"   Embedding: 本地 sentence-transformers (BAAI/bge-small-zh-v1.5)")

    # ── 4. ChromaDB + Markdown 目录检查 ──
    chroma_dir = Path(settings.CHROMA_PERSIST_DIR)
    md_dir = Path(settings.MARKDOWN_DIR)
    chroma_dir.mkdir(parents=True, exist_ok=True)
    md_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"📁 ChromaDB 持久化: {chroma_dir}")
    logger.info(f"📁 Markdown 目录:   {md_dir}")

    yield
    logger.info("服务关闭")


# ── FastAPI 应用 ──

app = FastAPI(
    title="Markdown-Brain-RAG",
    description="基于 DeepSeek + ChromaDB 的本地第二大脑 API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS 中间件 ──
# 允许本地开发 (5173) 和 Docker (80) 前端跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:80",
        "http://127.0.0.1:80",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 路由 ──
app.include_router(router, prefix="/api")
app.include_router(settings_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")


# ── 健康检查 ──

@app.get("/health")
async def health():
    return {"status": "ok"}


# ── 直接运行时的入口 ──

if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
    )
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
