"""
RAG 检索核心
- 接收查询字符串 → 向量化 → ChromaDB 相似度搜索 → 返回结构化结果 + 上下文文本
"""

from backend.config import settings
from backend.app.core.vectorizer import embed_batch
from backend.app.db import chroma_client


def retrieve_context(
    query: str,
    top_k: int = settings.TOP_K,
    score_threshold: float = settings.SCORE_THRESHOLD,
) -> tuple[list[dict], str]:
    """语义检索主函数

    使用本地 sentence-transformers 模型进行向量化，无需 API Key。

    流程:
      1. embed_batch([query]) → 查询向量
      2. chroma_client.search(向量) → Top-K 原始结果
      3. 解析 ChromaDB 返回格式, 组装结构化列表 + 纯文本上下文

    Args:
        query:           用户的自然语言查询
        top_k:           返回的 top-K 结果数
        score_threshold: 相似度阈值, 低于此值的结果将被过滤 (0.0 ~ 1.0)

    Returns:
        (results, context_text)
        - results:      list[dict], 每项含 content / score / source / title / tags / chunk_index
        - context_text: str, 格式化的纯文本, 可直接拼入 LLM prompt

    Raises:
        ValueError:          查询字符串为空
        Exception:           ChromaDB 查询异常 (调用方统一处理)
    """
    if not query.strip():
        raise ValueError("查询字符串不能为空")

    # ── 1. 向量化 (本地模型，无需 API Key) ──
    query_embedding = embed_batch([query])[0]

    # ── 2. ChromaDB 检索 ──
    raw = chroma_client.search(
        query_embedding=query_embedding,
        top_k=top_k,
    )

    # ── 3. 解析结果 ──
    # ChromaDB query() 返回嵌套格式:
    #   { ids: [["id1","id2"...]],
    #     distances: [[0.1, 0.2...]],
    #     metadatas: [[{...}, {...}]],
    #     documents: [["text1", "text2"]] }
    results: list[dict] = []
    context_parts: list[str] = []

    ids_list = raw.get("ids", [[]])[0]
    distances_list = raw.get("distances", [[]])[0]
    metadatas_list = raw.get("metadatas", [[]])[0]
    documents_list = raw.get("documents", [[]])[0]

    # ChromaDB 的 distance 是余弦距离 (0~2), 分数越高越相似
    # 转换为相似度分数: score = 1 - distance/2, 范围 [0, 1]
    for idx, doc_id in enumerate(ids_list):
        distance = distances_list[idx] if idx < len(distances_list) else 0.0
        score = 1.0 - distance / 2.0

        # ── 相似度阈值过滤 ──
        if score_threshold > 0 and score < score_threshold:
            continue

        meta = metadatas_list[idx] if idx < len(metadatas_list) else {}
        doc_text = documents_list[idx] if idx < len(documents_list) else ""

        result_item = {
            "content": doc_text,
            "score": round(score, 4),
            "source": meta.get("source", ""),
            "title": meta.get("title", ""),
            "tags": meta.get("tags", ""),
            "chunk_index": meta.get("chunk_index", 0),
        }
        results.append(result_item)

        # 拼接纯文本上下文 (供 LLM prompt 使用)
        context_parts.append(
            f"---\n"
            f"Source: {meta.get('source', 'unknown')}\n"
            f"Title: {meta.get('title', '')}\n"
            f"Tags: {meta.get('tags', '')}\n"
            f"Content:\n{doc_text}\n"
        )

    context_text = "\n".join(context_parts)
    return results, context_text


# ── 向后兼容别名 ──

def retrieve(query: str, top_k: int = settings.TOP_K) -> list[dict]:
    """仅返回结构化结果列表 (兼容旧调用方)"""
    results, _ = retrieve_context(query, top_k)
    return results


def build_context(results: list[dict]) -> str:
    """将结构化结果列表拼接为纯文本上下文 (兼容旧调用方)

    Args:
        results: retrieve_context 返回的 results 列表

    Returns:
        格式化的上下文文本
    """
    parts = []
    for item in results:
        parts.append(
            f"---\n"
            f"Source: {item.get('source', 'unknown')}\n"
            f"Title: {item.get('title', '')}\n"
            f"Content:\n{item.get('content', '')}\n"
        )
    return "\n".join(parts)
