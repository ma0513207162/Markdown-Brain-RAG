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
    # ── 启动检查: DEEPSEEK_API_KEY ──
    from backend.config import settings

    if not settings.DEEPSEEK_API_KEY:
        logger.warning("=" * 60)
        logger.warning("  ⚠️  DEEPSEEK_API_KEY 未配置!")
        logger.warning("  请在 .env 文件中填入你的 DeepSeek API Key")
        logger.warning("  或设置环境变量 DEEPSEEK_API_KEY")
        logger.warning("=" * 60)
        logger.warning("  服务已启动, 但以下功能不可用:")
        logger.warning("    ❌ 全量索引  (POST /api/v1/index/refresh)")
        logger.warning("    ❌ 语义搜索  (GET  /api/v1/search)")
        logger.warning("    ❌ RAG 对话  (POST /api/v1/chat/stream)")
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
        logger.info(f"   Embedding Model: {settings.EMBEDDING_MODEL}")

    # ChromaDB 数据目录检查
    from pathlib import Path
    chroma_dir = Path(settings.CHROMA_PERSIST_DIR)
    md_dir = Path(settings.MARKDOWN_DIR)
    chroma_dir.mkdir(parents=True, exist_ok=True)
    md_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"📁 ChromaDB 持久化: {chroma_dir}")
    logger.info(f"📁 Markdown 目录:   {md_dir}")

    yield
    # 关闭时的清理逻辑 (如有需要)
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
app.include_router(router, prefix="/api/v1")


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
