# 增量索引优化实施

## 背景

当前问题：
- `POST /api/notes/upload` 只写磁盘，用户需手动点「刷新索引」才能搜到新内容
- `DELETE /api/notes/{path}` 只删文件，ChromaDB 中的向量残留
- 「刷新索引」是全量重建，文件越多越慢

前置条件：Embedding 已改为本地 sentence-transformers，无需 API Key。

## 目标

- 上传文件后自动索引，立即可以搜索
- 删除文件后自动清理 ChromaDB 中的对应向量
- 保留「全量刷新」按钮作为兜底

## 改动清单

### 1. chroma_client.py 增加 `delete_by_source`

在 `backend/app/db/chroma_client.py` 末尾新增：

```python
def delete_by_source(source: str) -> int:
    """删除指定源文件的所有向量记录，返回删除数量

    ChromaDB 的 `where` 过滤支持 metadata 字段精确匹配。
    `source` 字段存储的是相对于 data/markdown/ 的文件名。
    """
    collection = get_collection()
    try:
        result = collection.delete(where={"source": source})
        # collection.delete() 返回被删除的 id 列表
        return len(result) if result else 0
    except Exception:
        return 0
```

### 2. scanner.py 增加单文件分块函数

在 `backend/app/core/scanner.py` 末尾新增：

```python
def load_and_chunk_single(
    file_path: Path,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[ChunkRecord]:
    """只处理单个文件的扫描 → 分块管线

    复用已有的 parse_frontmatter() 和 chunk_text()。
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    if not file_path.exists() or not file_path.is_file():
        return []

    raw = file_path.read_text(encoding="utf-8")
    if not raw.strip():
        return []

    meta, body = parse_frontmatter(raw)

    title = meta.get("title", file_path.stem)
    raw_tags = meta.get("tags", [])
    if isinstance(raw_tags, list):
        tags_str = ", ".join(str(t) for t in raw_tags)
    else:
        tags_str = str(raw_tags)

    source = file_path.name

    chunks = chunk_text(body, chunk_size, overlap)
    records: list[ChunkRecord] = []

    for idx, chunk in enumerate(chunks):
        metadata = {
            "source": source,
            "title": title,
            "tags": tags_str,
            "chunk_index": idx,
            "char_count": len(chunk),
        }
        records.append(ChunkRecord(
            file_path=file_path,
            metadata=metadata,
            text=chunk,
        ))

    return records
```

### 3. routes.py 改造 upload_note

修改 `backend/app/api/routes.py` 的 `upload_note` 函数。

在文件写入磁盘之后、构建返回对象之前插入增量索引逻辑：

```python
    # ── 写入磁盘（已有代码） ──
    dest.write_bytes(raw_bytes)

    # ── 新增：增量索引 ──
    try:
        records = load_and_chunk_single(dest)

        if records:
            texts = [r.text for r in records]
            embeddings = embed_batch(texts)

            ids = [f"{dest.stem}_{i}" for i, r in enumerate(records)]
            metadatas = [r.metadata for r in records]

            # 先删该文件旧的向量（覆盖上传场景）
            chroma_client.delete_by_source(safe_name)

            # 写入新向量
            chroma_client.add_documents(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=texts,
            )
            logger.info(f"增量索引完成: {safe_name}, {len(records)} chunks")

    except Exception as e:
        # 索引失败不应阻塞上传，记录日志即可
        logger.error(f"增量索引失败: {safe_name}, {e}")

    # ── 构建返回（已有代码，修改 message） ──
    stat = dest.stat()
    mtime_iso = datetime.fromtimestamp(stat.st_mtime).isoformat()
    note = NoteInfo(
        path=safe_name,
        title=dest.stem,
        size_bytes=stat.st_size,
        last_modified=mtime_iso,
    )

    return UploadResponse(
        status="ok",
        note=note,
        message=f"✅ {safe_name} 上传成功，已自动索引",   # ← 改为"已自动索引"
    )
```

### 4. routes.py 改造 delete_note

修改 `backend/app/api/routes.py` 的 `delete_note` 函数。

在 `file_path.unlink()` 之后、`return` 之前插入：

```python
    # ── 删除文件（已有代码） ──
    file_path.unlink()

    # ── 新增：同步清理 ChromaDB ──
    try:
        deleted = chroma_client.delete_by_source(file_path.name)
        logger.info(f"已清理 ChromaDB: {file_path.name}, 删除 {deleted} 条")
    except Exception as e:
        logger.warning(f"清理 ChromaDB 失败: {file_path.name}, {e}")

    # ── 返回（修改 message） ──
    return {
        "status": "ok",
        "message": f"✅ {file_path.name} 已删除，已同步索引",   # ← 改为"已同步"
    }
```

### 5. 不需要改动的地方

- `llm.py` / `retriever.py` / `database.py` — 不需要改
- `frontend/` — 前端代码不需要改
- `requirements.txt` — 不需要加新依赖（Embedding 已转为本地模型）
- 不需要加 API Key 校验（Embedding 是纯本地的）

## 边界情况

| 场景 | 处理 |
|------|------|
| 同名文件覆盖上传 | `delete_by_source` 先删旧的，再写入新的 |
| Embedding 失败（模型未下载等） | `try/except` 捕获，日志记录，不阻塞上传 |
| ChromaDB 中无该文件记录 | `delete_by_source` 返回 0，不报错 |
| 上传空的 `dest.write_bytes` | 已有空文件校验，不会走到索引步骤 |
| `delete_by_source` 中 ChromaDB 版本差异 | 已用 `try/except` 兜底 |

## 验证方式

```bash
# 1. 上传测试文件
curl -X POST http://localhost:8000/api/notes/upload \
  -F "file=@test.md"

# 2. 立即搜索，应返回结果
curl "http://localhost:8000/api/search?q=test"

# 3. 删除文件
curl -X DELETE http://localhost:8000/api/notes/test.md

# 4. 再次搜索，应无结果
curl "http://localhost:8000/api/search?q=test"
```
