"""
向量化模块 — 调用 DeepSeek Embedding API 将文本转为向量

与 OpenAI 客户端完全兼容, 仅替换 base_url 与 model 名称即可。
"""

import time
from openai import OpenAI
from backend.config import settings


# ── 模块级客户端 (复用连接池) ──
_client: OpenAI | None = None


def get_client() -> OpenAI:
    """获取 OpenAI 兼容客户端 (单例, 复用 HTTP 连接池)"""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
    return _client


def embed_text(text: str, model: str | None = None) -> list[float]:
    """将单段文本向量化

    Args:
        text:  输入文本 (建议不超过 8192 tokens)
        model: Embedding 模型名, 默认 settings.EMBEDDING_MODEL

    Returns:
        浮点数向量 (例如 1024/1536/2048 维, 取决于模型)

    Raises:
        openai.APIError:      API 调用失败
        openai.RateLimitError:  触发限频 (调用方应捕获并重试)
    """
    client = get_client()
    resp = client.embeddings.create(
        model=model or settings.EMBEDDING_MODEL,
        input=text,
    )
    return resp.data[0].embedding


def embed_batch(
    texts: list[str],
    model: str | None = None,
    batch_size: int = 20,
    sleep_sec: float = 0.05,
) -> list[list[float]]:
    """批量向量化 (自动分批 + 小间隔防限频)

    DeepSeek Embedding 支持单次请求传入多个 input,
    但为了稳定性, 内部按 batch_size 切分, 每批之间 sleep_sec 秒。

    Args:
        texts:     文本列表
        model:     Embedding 模型名
        batch_size:  每批最大条数 (DeepSeek 建议 ≤ 20)
        sleep_sec:   批间间隔 (秒)

    Returns:
        与 texts 等长的向量列表 ``[[v1,...], [v2,...], ...]``
    """
    client = get_client()
    model_name = model or settings.EMBEDDING_MODEL
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]

        resp = client.embeddings.create(
            model=model_name,
            input=batch,
        )

        # OpenAI 返回的 data 顺序与 input 顺序一致
        batch_embeddings = [item.embedding for item in resp.data]
        all_embeddings.extend(batch_embeddings)

        # 批间间隔 (防止密集调用触发 429)
        if i + batch_size < len(texts):
            time.sleep(sleep_sec)

    return all_embeddings
