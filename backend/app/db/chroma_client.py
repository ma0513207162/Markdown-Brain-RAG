"""
ChromaDB 客户端封装 — 持久化单例
- 数据存储在 data/chroma_db/
- 自动创建 / 获取 Collection
- 提供增删查统一接口
"""

import chromadb
from pathlib import Path
from backend.config import settings

# ── 模块级单例 (避免每次调用都重建连接) ──
_client: chromadb.ClientAPI | None = None
_collection = None


def get_client() -> chromadb.ClientAPI:
    """获取 ChromaDB 持久化客户端（单例）

    存储目录不存在时自动创建。
    """
    global _client
    if _client is None:
        persist_dir = Path(settings.CHROMA_PERSIST_DIR)
        persist_dir.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=chromadb.Settings(
                anonymized_telemetry=False,  # 关闭遥测
            ),
        )
    return _client


def get_collection():
    """获取或创建名为 markdown_notes 的 Collection

    使用 cosine 距离作为向量相似度度量。
    """
    global _collection
    if _collection is None:
        client = get_client()
        _collection = client.get_or_create_collection(
            name=settings.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def add_documents(
    ids: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict],
    documents: list[str],
) -> None:
    """批量写入向量 + 文档

    Args:
        ids:        唯一 ID 列表 (例如 "filename_0", "filename_1")
        embeddings: 与 ids 等长的向量列表
        metadatas:  元数据字典列表 (source, title, tags, chunk_index 等)
        documents:  原始文本列表 (与 embeddings 一一对应)
    """
    collection = get_collection()
    collection.add(
        ids=ids,
        embeddings=embeddings,
        metadatas=metadatas,
        documents=documents,
    )


def search(
    query_embedding: list[float],
    top_k: int = settings.TOP_K,
) -> dict:
    """向量相似度搜索

    Args:
        query_embedding: 查询文本的向量
        top_k:           返回 Top-K 结果

    Returns:
        ChromaDB 原始查询结果字典，包含:
        - ids:        list[list[str]]
        - distances:  list[list[float]]
        - metadatas:  list[list[dict]]
        - documents:  list[list[str]]
    """
    collection = get_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["metadatas", "documents", "distances"],
    )
    return results


def get_indexed_sources() -> set[str]:
    """获取所有已索引的 source 文件名集合

    通过 ChromaDB 的 `get` 方法获取所有 metadatas，
    从中提取 `source` 字段并去重。
    """
    collection = get_collection()
    try:
        all_data = collection.get(include=["metadatas"])
        metadatas = all_data.get("metadatas", [])
        if not metadatas:
            return set()
        return {m["source"] for m in metadatas if m and "source" in m}
    except Exception:
        return set()


def count_documents() -> int:
    """返回当前 Collection 中的文档总数"""
    collection = get_collection()
    return collection.count()


def delete_documents(ids: list[str]) -> None:
    """按 ID 删除文档"""
    collection = get_collection()
    collection.delete(ids=ids)


def reset_collection() -> None:
    """清空整个 Collection (重新索引前调用)"""
    global _collection
    client = get_client()
    client.delete_collection(settings.COLLECTION_NAME)
    _collection = None


def delete_by_source(source: str) -> int:
    """删除指定源文件的所有向量记录，返回删除数量

    ChromaDB 的 `where` 过滤支持 metadata 字段精确匹配。
    `source` 字段存储的是相对于 data/markdown/ 的文件名。
    """
    collection = get_collection()
    try:
        # 先查询匹配的数量（用于返回）
        matched = collection.get(where={"source": source}, include=["metadatas"])
        count = len(matched.get("ids", []))
        # 执行删除（ChromaDB 0.5.x delete() 返回 None）
        collection.delete(where={"source": source})
        return count
    except Exception:
        return 0
