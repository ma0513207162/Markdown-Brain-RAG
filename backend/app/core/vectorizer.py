"""
向量化模块 — 使用 sentence-transformers 本地模型将文本转为向量

完全本地运行，不需要任何外部 API Key。
模型首次使用时自动下载（~80MB），之后缓存到本地。
"""

from sentence_transformers import SentenceTransformer

# ── 模型单例 (全局复用，避免每次调用重新加载) ──
_model: SentenceTransformer | None = None
_MODEL_NAME = "BAAI/bge-small-zh-v1.5"      # 384 维中文通用向量模型，适合文本相似度、搜索等任务


def _get_model() -> SentenceTransformer:
    """获取 SentenceTransformer 模型实例（单例，懒加载）"""
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def embed_text(text: str) -> list[float]:
    """将单段文本向量化

    Args:
        text: 输入文本

    Returns:
        384 维浮点数向量
    """
    model = _get_model()
    embedding = model.encode(text, show_progress_bar=False)
    return embedding.tolist()


def embed_batch(
    texts: list[str],
    batch_size: int = 32,
) -> list[list[float]]:
    """批量向量化

    sentence-transformers 内部自动使用 GPU（如果可用）或 CPU，
    batch_size 控制每次推理的并行条数。

    Args:
        texts:     文本列表
        batch_size: 每批处理条数

    Returns:
        与 texts 等长的向量列表，每条为 384 维浮点数列表
    """
    if not texts:
        return []

    model = _get_model()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,  # L2 归一化，余弦相似度等价于内积
    )
    return embeddings.tolist()
