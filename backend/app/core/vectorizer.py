"""
向量化模块 — 调用 DeepSeek Embedding API 将文本转为向量

与 OpenAI 客户端完全兼容, 仅替换 base_url 与 model 名称即可。
支持运行时动态传入 API Key。
"""

import time
from openai import OpenAI
from backend.config import settings


def _make_client(api_key: str | None = None, base_url: str | None = None) -> OpenAI:
    """创建 OpenAI 客户端（每次调用新实例，避免全局单例跨请求污染）"""
    return OpenAI(
        api_key=api_key or settings.DEEPSEEK_API_KEY,
        base_url=base_url or settings.DEEPSEEK_BASE_URL,
    )


def embed_text(
    text: str,
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
) -> list[float]:
    """将单段文本向量化

    Args:
        text:  输入文本 (建议不超过 8192 tokens)
        model: Embedding 模型名
        api_key:  动态 API Key
        base_url: 动态 Base URL

    Returns:
        浮点数向量

    Raises:
        openai.APIError:      API 调用失败
        openai.RateLimitError:  触发限频 (调用方应捕获并重试)
    """
    client = _make_client(api_key=api_key, base_url=base_url)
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
    api_key: str | None = None,
    base_url: str | None = None,
) -> list[list[float]]:
    """批量向量化 (自动分批 + 小间隔防限频)

    DeepSeek Embedding 支持单次请求传入多个 input,
    但为了稳定性, 内部按 batch_size 切分, 每批之间 sleep_sec 秒。

    Args:
        texts:     文本列表
        model:     Embedding 模型名
        batch_size:  每批最大条数 (DeepSeek 建议 ≤ 20)
        sleep_sec:   批间间隔 (秒)
        api_key:    动态 API Key
        base_url:   动态 Base URL

    Returns:
        与 texts 等长的向量列表 ``[[v1,...], [v2,...], ...]``
    """
    client = _make_client(api_key=api_key, base_url=base_url)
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
