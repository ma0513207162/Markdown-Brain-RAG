"""
Markdown-Brain-RAG — 全局配置
优先级: 环境变量 > .env 文件 > 下方默认值
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录 (backend/ 的父级)
ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")


class Settings:
    # ── DeepSeek ──
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv(
        "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
    )
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "deepseek-embedding")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "deepseek-chat")

    # ── ChromaDB ──
    CHROMA_PERSIST_DIR: str = str(
        ROOT_DIR / "data" / "chroma_db"
    )
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "markdown_notes")

    # ── 文件扫描 ──
    MARKDOWN_DIR: str = str(ROOT_DIR / "data" / "markdown")
    SUPPORTED_EXTENSIONS: tuple = (".md", ".mdx")
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))

    # ── 检索 ──
    TOP_K: int = int(os.getenv("TOP_K", "5"))


settings = Settings()
