"""
API 路由定义 — 串联 scanner → vectorizer → chroma_client 完整管线
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from backend.config import settings
from backend.app.api.schemas import (
    NoteInfo,
    NoteDetail,
    NoteContentResponse,
    UploadResponse,
    ChunkResult,
    IndexResponse,
    SearchResponse,
    ErrorResponse,
    ChatStreamRequest,
    BatchIndexRequest,
    BatchIndexResponse,
    BatchDeleteRequest,
    BatchDeleteResponse,
    NotesStats,
    ExportRequest,
)
from backend.app.core.scanner import scan_markdown_files, load_and_chunk, load_and_chunk_single
from backend.app.core.vectorizer import embed_batch
from backend.app.core.retriever import retrieve_context
from backend.app.core.llm import stream_chat_with_rag
from backend.app.db import chroma_client
from backend.app.db.database import get_setting

logger = logging.getLogger(__name__)
router = APIRouter()


# ── 辅助: 从 SQLite 读取 Key 覆盖运行时配置 ──

def _reload_api_key_from_db():
    """从 settings 表读取 API Key 并覆盖运行时配置

    用户通过前端设置页更新 Key 后立即生效，无需重启服务。
    """
    db_key = get_setting("DEEPSEEK_API_KEY")
    if db_key:
        settings.DEEPSEEK_API_KEY = db_key
        logger.info("🔑 DEEPSEEK_API_KEY 已从 DB 加载 (覆盖 .env)")

    db_url = get_setting("DEEPSEEK_BASE_URL")
    if db_url:
        settings.DEEPSEEK_BASE_URL = db_url

    db_chat_model = get_setting("CHAT_MODEL")
    if db_chat_model:
        settings.CHAT_MODEL = db_chat_model


def _get_chunk_settings_from_db() -> dict:
    """从 DB settings 表读取检索与 LLM 参数, 回退到 config.py 默认值"""
    return {
        "chunk_size": int(get_setting("CHUNK_SIZE") or settings.CHUNK_SIZE),
        "chunk_overlap": int(get_setting("CHUNK_OVERLAP") or settings.CHUNK_OVERLAP),
        "top_k": int(get_setting("TOP_K") or settings.TOP_K),
        "score_threshold": float(get_setting("SCORE_THRESHOLD") or settings.SCORE_THRESHOLD),
        "temperature": float(get_setting("TEMPERATURE") or settings.TEMPERATURE),
        "max_tokens": int(get_setting("MAX_TOKENS") or settings.MAX_TOKENS),
        "top_p": float(get_setting("TOP_P") or settings.TOP_P),
        "max_history": int(get_setting("MAX_HISTORY") or settings.MAX_HISTORY),
        "system_prompt": get_setting("SYSTEM_PROMPT") or settings.SYSTEM_PROMPT,
        "chat_model": get_setting("CHAT_MODEL") or settings.CHAT_MODEL,
        "deepseek_api_key": get_setting("DEEPSEEK_API_KEY") or settings.DEEPSEEK_API_KEY,
        "deepseek_base_url": get_setting("DEEPSEEK_BASE_URL") or settings.DEEPSEEK_BASE_URL,
    }


# ============================================================
#  GET /notes — 笔记列表
# ============================================================

@router.get("/notes", response_model=list[NoteInfo])
async def list_notes(
    query: str | None = Query(default=None, description="按文件名或标题模糊搜索"),
):
    """获取 data/markdown/ 下的所有 .md 文件信息

    支持可选的 query 参数, 按文件名 (含 stem) 或 frontmatter title 模糊过滤。
    同时标注每篇笔记是否已被向量化存储。

    返回:
        笔记元信息列表, 每个元素含 path / title / size_bytes / last_modified / indexed
    """
    files = scan_markdown_files(settings.MARKDOWN_DIR)

    # ── 获取已索引的 source 集合 ──
    indexed_sources = chroma_client.get_indexed_sources()

    notes: list[NoteInfo] = []

    for fp in files:
        title = fp.stem
        # 尝试从 frontmatter 读取标题 (简单读取文件头几行)
        try:
            raw = fp.read_text(encoding="utf-8", errors="replace")
            if raw.startswith("---"):
                end = raw.find("---", 3)
                if end != -1:
                    for line in raw[3:end].strip().splitlines():
                        if line.lower().startswith("title:"):
                            title = line.split(":", 1)[1].strip().strip('"').strip("'")
                            break
        except Exception:
            pass

        # ── 按 query 过滤 ──
        if query:
            q = query.lower()
            stem = fp.stem.lower()
            if q not in stem and q not in title.lower():
                continue

        # ── 判断是否已索引 ──
        source_name = fp.name  # chroma 中 source 存的是文件名
        is_indexed = source_name in indexed_sources

        stat = fp.stat()
        mtime_iso = datetime.fromtimestamp(stat.st_mtime).isoformat()
        notes.append(NoteInfo(
            path=str(fp.relative_to(Path(settings.MARKDOWN_DIR))),
            title=title,
            size_bytes=stat.st_size,
            last_modified=mtime_iso,
            indexed=is_indexed,
        ))

    return notes


# ============================================================
#  POST /notes/upload — 上传 Markdown 文件
# ============================================================

@router.post(
    "/notes/upload",
    response_model=UploadResponse,
    responses={400: {"model": ErrorResponse}},
)
async def upload_note(file: UploadFile = File(...)):
    """上传 Markdown 文件到 data/markdown/

    文件类型校验: 仅接受 .md / .mdx 扩展名
    同名文件会被覆盖 (同步触发重新索引前保留旧版本)
    """
    import hashlib

    # ── 文件类型校验 ──
    if file.filename is None:
        raise HTTPException(status_code=400, detail="文件名缺失")

    ext = Path(file.filename).suffix.lower()
    if ext not in settings.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型 '{ext}', 仅支持: {', '.join(settings.SUPPORTED_EXTENSIONS)}",
        )

    # ── 读取内容 ──
    raw_bytes = await file.read()

    # ── 空文件检查 ──
    if not raw_bytes or len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="文件内容为空")

    # ── 写入磁盘 ──
    # 清理文件名中的路径穿越
    safe_name = Path(file.filename).name  # 去掉 path 部分, 只保留文件名
    dest = Path(settings.MARKDOWN_DIR) / safe_name

    try:
        dest.write_bytes(raw_bytes)
        logger.info(f"笔记上传成功: {dest}")
    except Exception as e:
        logger.error(f"写入文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"文件写入失败: {str(e)}")

    # ── 新增：增量索引 ──
    try:
        db_settings = _get_chunk_settings_from_db()
        records = load_and_chunk_single(
            dest,
            chunk_size=db_settings["chunk_size"],
            overlap=db_settings["chunk_overlap"],
        )           # 分块
        if records:
            texts = [r.text for r in records]
            embeddings = embed_batch(texts)             # 向量化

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

    # ── 构建返回信息 ──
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
        message=f"✅ {safe_name} 上传成功，已自动索引",
    )


# ============================================================
#  GET /notes/stats — 笔记统计 (必须在 /notes/{path} 之前)
# ============================================================

@router.get("/notes/stats", response_model=NotesStats)
async def get_notes_stats():
    """获取笔记库统计信息: 总数、总大小、已索引/未索引数、标签云"""
    files = scan_markdown_files(settings.MARKDOWN_DIR)
    indexed_sources = chroma_client.get_indexed_sources()

    total_count = len(files)
    total_size = 0
    indexed_count = 0
    unindexed_count = 0
    tag_counter: dict[str, int] = {}

    for fp in files:
        try:
            stat = fp.stat()
            total_size += stat.st_size
        except Exception:
            pass

        is_idx = fp.name in indexed_sources
        if is_idx:
            indexed_count += 1
        else:
            unindexed_count += 1

        # 提取 tags
        try:
            raw = fp.read_text(encoding="utf-8", errors="replace")
            if raw.startswith("---"):
                end = raw.find("---", 3)
                if end != -1:
                    import yaml
                    meta = yaml.safe_load(raw[3:end]) or {}
                    if isinstance(meta, dict):
                        raw_tags = meta.get("tags", [])
                        if isinstance(raw_tags, list):
                            for t in raw_tags:
                                t = str(t).strip()
                                if t:
                                    tag_counter[t] = tag_counter.get(t, 0) + 1
                        elif raw_tags:
                            tag_counter[str(raw_tags).strip()] = tag_counter.get(str(raw_tags).strip(), 0) + 1
        except Exception:
            pass

    tags_cloud = sorted(
        [{"tag": k, "count": v} for k, v in tag_counter.items()],
        key=lambda x: -x["count"],
    )

    total_chunks = chroma_client.count_documents() if indexed_count > 0 else 0

    return NotesStats(
        total_count=total_count,
        total_size_bytes=total_size,
        indexed_count=indexed_count,
        unindexed_count=unindexed_count,
        total_chunks=total_chunks,
        tags_cloud=tags_cloud,
    )


# ============================================================
#  GET /notes/detail/{path} — 单篇笔记详情 (含 frontmatter)
# ============================================================

@router.get(
    "/notes/detail/{path:path}",
    response_model=NoteDetail,
    responses={404: {"model": ErrorResponse}},
)
async def get_note_detail(path: str):
    """获取单篇笔记的完整详情，含 frontmatter 元数据、标签、正文统计"""
    if ".." in path.split("/") or path.startswith("/"):
        raise HTTPException(status_code=400, detail="非法的路径")

    file_path = Path(settings.MARKDOWN_DIR) / path
    if not file_path.exists():
        for ext in settings.SUPPORTED_EXTENSIONS:
            candidate = file_path.with_suffix(ext)
            if candidate.exists():
                file_path = candidate
                break
        else:
            raise HTTPException(status_code=404, detail=f"笔记 '{path}' 未找到")

    if not file_path.is_file():
        raise HTTPException(status_code=400, detail="路径不是文件")

    try:
        raw = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取文件失败: {str(e)}")

    # ── 解析 frontmatter ──
    frontmatter_dict = {}
    body = raw
    title = file_path.stem
    tags: list[str] = []

    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end != -1:
            import yaml
            try:
                frontmatter_dict = yaml.safe_load(raw[3:end]) or {}
                if not isinstance(frontmatter_dict, dict):
                    frontmatter_dict = {}
            except Exception:
                frontmatter_dict = {}
            body = raw[end + 3:].strip()
            title = frontmatter_dict.get("title", file_path.stem)
            raw_tags = frontmatter_dict.get("tags", [])
            if isinstance(raw_tags, list):
                tags = [str(t) for t in raw_tags]
            elif raw_tags:
                tags = [str(raw_tags)]

    # ── 判断是否已索引 ──
    indexed_sources = chroma_client.get_indexed_sources()
    is_indexed = file_path.name in indexed_sources

    # ── 获取该笔记的 chunk 数量 ──
    chunk_count = 0
    if is_indexed:
        try:
            matched = chroma_client.get_collection().get(
                where={"source": file_path.name},
                include=["metadatas"],
            )
            chunk_count = len(matched.get("ids", []))
        except Exception:
            pass

    stat = file_path.stat()
    mtime_iso = datetime.fromtimestamp(stat.st_mtime).isoformat()

    return NoteDetail(
        path=str(file_path.relative_to(Path(settings.MARKDOWN_DIR))),
        title=title,
        content=body,
        size_bytes=stat.st_size,
        last_modified=mtime_iso,
        indexed=is_indexed,
        frontmatter=frontmatter_dict,
        tags=tags,
        char_count=len(body),
        line_count=len(body.splitlines()),
        chunk_count=chunk_count,
    )


# ============================================================
#  POST /notes/batch/index — 批量索引
# ============================================================

@router.post(
    "/notes/batch/index",
    response_model=BatchIndexResponse,
)
async def batch_index_notes(request: BatchIndexRequest):
    """批量索引指定笔记"""
    details: list[dict] = []
    success = 0
    failed = 0

    for path in request.paths:
        try:
            file_path = Path(settings.MARKDOWN_DIR) / path
            if not file_path.exists():
                for ext in settings.SUPPORTED_EXTENSIONS:
                    candidate = file_path.with_suffix(ext)
                    if candidate.exists():
                        file_path = candidate
                        break
                else:
                    details.append({"path": path, "status": "error", "message": "文件未找到"})
                    failed += 1
                    continue

            source_name = file_path.name
            db_settings = _get_chunk_settings_from_db()
            records = load_and_chunk_single(
                file_path,
                chunk_size=db_settings["chunk_size"],
                overlap=db_settings["chunk_overlap"],
            )

            if not records:
                details.append({"path": path, "status": "skipped", "message": "内容为空"})
                success += 1
                continue

            texts = [r.text for r in records]
            embeddings = embed_batch(texts)

            ids = [f"{file_path.stem}_{i}" for i, r in enumerate(records)]
            metadatas = [r.metadata for r in records]

            chroma_client.delete_by_source(source_name)
            chroma_client.add_documents(
                ids=ids, embeddings=embeddings, metadatas=metadatas, documents=texts,
            )
            details.append({"path": path, "status": "ok", "message": f"成功索引 {len(records)} 个片段"})
            success += 1
            logger.info(f"批量索引完成: {source_name}, {len(records)} chunks")

        except Exception as e:
            details.append({"path": path, "status": "error", "message": str(e)})
            failed += 1
            logger.error(f"批量索引失败: {path}, {e}")

    return BatchIndexResponse(
        status="ok",
        total=len(request.paths),
        success=success,
        failed=failed,
        details=details,
    )


# ============================================================
#  POST /notes/batch/delete — 批量删除
# ============================================================

@router.post(
    "/notes/batch/delete",
    response_model=BatchDeleteResponse,
)
async def batch_delete_notes(request: BatchDeleteRequest):
    """批量删除指定笔记 (文件 + 向量)"""
    details: list[dict] = []
    success = 0
    failed = 0

    for path in request.paths:
        try:
            file_path = Path(settings.MARKDOWN_DIR) / path
            if not file_path.exists():
                for ext in settings.SUPPORTED_EXTENSIONS:
                    candidate = file_path.with_suffix(ext)
                    if candidate.exists():
                        file_path = candidate
                        break
                else:
                    details.append({"path": path, "status": "error", "message": "文件未找到"})
                    failed += 1
                    continue

            source_name = file_path.name

            try:
                chroma_client.delete_by_source(source_name)
            except Exception as e:
                logger.warning(f"清理 ChromaDB 失败: {source_name}, {e}")

            file_path.unlink()
            details.append({"path": path, "status": "ok", "message": "已删除"})
            success += 1
            logger.info(f"批量删除完成: {source_name}")

        except Exception as e:
            details.append({"path": path, "status": "error", "message": str(e)})
            failed += 1
            logger.error(f"批量删除失败: {path}, {e}")

    return BatchDeleteResponse(
        status="ok",
        total=len(request.paths),
        success=success,
        failed=failed,
        details=details,
    )


# ============================================================
#  POST /notes/export — 批量导出笔记 (ZIP)
# ============================================================

@router.post("/notes/export")
async def export_notes(request: ExportRequest):
    """将选中的笔记打包为 ZIP 文件下载"""
    import io
    import zipfile

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in request.paths:
            file_path = Path(settings.MARKDOWN_DIR) / path
            if not file_path.exists():
                for ext in settings.SUPPORTED_EXTENSIONS:
                    candidate = file_path.with_suffix(ext)
                    if candidate.exists():
                        file_path = candidate
                        break
                else:
                    continue
            try:
                data = file_path.read_bytes()
                zf.writestr(file_path.name, data)
            except Exception as e:
                logger.warning(f"导出失败: {path}, {e}")

    zip_buffer.seek(0)
    return StreamingResponse(
        iter([zip_buffer.getvalue()]),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=notes-export-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"},
    )


# ============================================================
#  GET /notes/{path} — 获取单篇笔记的 Markdown 内容
# ============================================================

@router.get(
    "/notes/{path:path}",
    response_model=NoteContentResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_note_content(path: str):
    """获取指定笔记的原始 Markdown 内容

    路径参数为相对于 data/markdown/ 的路径 (含子目录),
    安全校验: 拒绝包含 '..' 的路径穿越
    """
    # ── 路径穿越防护 ──
    if ".." in path.split("/") or path.startswith("/"):
        raise HTTPException(status_code=400, detail="非法的路径")

    # ── 查找文件 ──
    file_path = Path(settings.MARKDOWN_DIR) / path

    # 支持不带扩展名时自动补全 (前端可能只传了文件名)
    if not file_path.exists():
        for ext in settings.SUPPORTED_EXTENSIONS:
            candidate = file_path.with_suffix(ext)
            if candidate.exists():
                file_path = candidate
                break
        else:
            raise HTTPException(status_code=404, detail=f"笔记 '{path}' 未找到")

    if not file_path.is_file():
        raise HTTPException(status_code=400, detail="路径不是文件")

    # ── 读取内容 ──
    try:
        raw = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        logger.error(f"读取文件失败: {file_path}, {e}")
        raise HTTPException(status_code=500, detail=f"读取文件失败: {str(e)}")

    # ── 提取标题 (同 list_notes 逻辑) ──
    title = file_path.stem
    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end != -1:
            for line in raw[3:end].strip().splitlines():
                if line.lower().startswith("title:"):
                    title = line.split(":", 1)[1].strip().strip('"').strip("'")
                    break

    stat = file_path.stat()
    mtime_iso = datetime.fromtimestamp(stat.st_mtime).isoformat()

    return NoteContentResponse(
        path=str(file_path.relative_to(Path(settings.MARKDOWN_DIR))),
        title=title,
        content=raw,
        size_bytes=stat.st_size,
        last_modified=mtime_iso,
    )


# ============================================================
#  DELETE /notes/{path} — 删除指定笔记
# ============================================================

@router.delete(
    "/notes/{path:path}",
    responses={
        200: {"description": "删除成功"},
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def delete_note(path: str):
    """删除指定笔记文件

    路径参数为相对于 data/markdown/ 的路径。
    安全校验: 拒绝包含 '..' 的路径穿越。
    """
    # ── 路径穿越防护 ──
    if ".." in path.split("/") or path.startswith("/"):
        raise HTTPException(status_code=400, detail="非法的路径")

    # ── 查找文件 ──
    file_path = Path(settings.MARKDOWN_DIR) / path

    if not file_path.exists():
        # 支持不带扩展名时自动补全
        for ext in settings.SUPPORTED_EXTENSIONS:
            candidate = file_path.with_suffix(ext)
            if candidate.exists():
                file_path = candidate
                break
        else:
            raise HTTPException(status_code=404, detail=f"笔记 '{path}' 未找到")

    if not file_path.is_file():
        raise HTTPException(status_code=400, detail="路径不是文件")

    # ── 删除文件 ──
    try:
        file_path.unlink()
        logger.info(f"笔记已删除: {file_path}")
    except Exception as e:
        logger.error(f"删除文件失败: {file_path}, {e}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

    # ── 新增：同步清理 ChromaDB ──
    try:
        deleted = chroma_client.delete_by_source(file_path.name)
        logger.info(f"已清理 ChromaDB: {file_path.name}, 删除 {deleted} 条")
    except Exception as e:
        logger.warning(f"清理 ChromaDB 失败: {file_path.name}, {e}")

    # ── 返回 ──
    return {
        "status": "ok",
        "message": f"✅ {file_path.name} 已删除，已同步索引",
    }


# ============================================================
#  POST /notes/{path}/index — 单篇笔记增量索引
# ============================================================

@router.post(
    "/notes/{path:path}/index",
    response_model=IndexResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def index_single_note(path: str):
    """对指定笔记进行增量索引（向量化并写入 ChromaDB）

    路径参数为相对于 data/markdown/ 的路径。
    安全校验: 拒绝包含 '..' 的路径穿越。
    """
    # ── 路径穿越防护 ──
    if ".." in path.split("/") or path.startswith("/"):
        raise HTTPException(status_code=400, detail="非法的路径")

    # ── 查找文件 ──
    file_path = Path(settings.MARKDOWN_DIR) / path

    if not file_path.exists():
        for ext in settings.SUPPORTED_EXTENSIONS:
            candidate = file_path.with_suffix(ext)
            if candidate.exists():
                file_path = candidate
                break
        else:
            raise HTTPException(status_code=404, detail=f"笔记 '{path}' 未找到")

    if not file_path.is_file():
        raise HTTPException(status_code=400, detail="路径不是文件")

    source_name = file_path.name

    # ── 分块 ──
    try:
        db_settings = _get_chunk_settings_from_db()
        records = load_and_chunk_single(
            file_path,
            chunk_size=db_settings["chunk_size"],
            overlap=db_settings["chunk_overlap"],
        )
    except Exception as e:
        logger.error(f"分块失败: {file_path}, {e}")
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")

    if not records:
        return IndexResponse(
            status="ok",
            count=0,
            files_count=0,
            message=f"'{source_name}' 内容为空，未生成任何分块",
        )

    # ── 向量化 ──
    texts = [r.text for r in records]
    try:
        embeddings = embed_batch(texts)
    except Exception as e:
        logger.error(f"向量化失败: {file_path}, {e}")
        raise HTTPException(status_code=500, detail=f"向量化失败: {str(e)}")

    # ── 写入 ChromaDB（先删旧数据） ──
    ids = [f"{file_path.stem}_{i}" for i, r in enumerate(records)]
    metadatas = [r.metadata for r in records]

    try:
        chroma_client.delete_by_source(source_name)
        chroma_client.add_documents(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=texts,
        )
    except Exception as e:
        logger.error(f"写入 ChromaDB 失败: {file_path}, {e}")
        raise HTTPException(status_code=500, detail=f"写入 ChromaDB 失败: {str(e)}")

    logger.info(f"单篇索引完成: {source_name}, {len(records)} chunks")

    return IndexResponse(
        status="ok",
        count=len(records),
        files_count=1,
        message=f"✅ '{source_name}' 索引成功，共 {len(records)} 个文本片段",
    )


# ============================================================
#  POST /index/refresh — 一键全量重索引
# ============================================================

@router.post(
    "/index/refresh",
    response_model=IndexResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def refresh_index():
    """全量重新索引管线

    使用本地 sentence-transformers 模型进行向量化，无需 API Key。

    流程:
      1. 清空 ChromaDB Collection
      2. 扫描 data/markdown/ 下所有 .md / .mdx 文件
      3. 解析 frontmatter, 按 token 分块
      4. 本地模型批量向量化
      5. 写入 ChromaDB 持久化存储

    返回:
        { status, count, files_count, message }
    """
    # ── Step 1: 清空旧数据 ──
    try:
        chroma_client.reset_collection()
        logger.info("已清空旧 Collection")
    except Exception as e:
        logger.warning(f"重置 Collection 时异常 (可能是首次运行): {e}")
        # 忽略首次运行时 Collection 不存在的错误

    # ── Step 2: 扫描 + 分块 ──
    try:
        db_settings = _get_chunk_settings_from_db()
        records = load_and_chunk(
            md_dir=settings.MARKDOWN_DIR,
            chunk_size=db_settings["chunk_size"],
            overlap=db_settings["chunk_overlap"],
        )
    except Exception as e:
        logger.error(f"扫描文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"扫描文件失败: {str(e)}")

    if not records:
        return IndexResponse(
            status="ok",
            count=0,
            files_count=0,
            message="data/markdown/ 目录为空或没有 .md 文件",
        )

    # 统计源文件数
    source_files = set(r.file_path for r in records)
    files_count = len(source_files)
    logger.info(f"扫描到 {files_count} 个文件, 共 {len(records)} 个 chunk")

    # ── Step 3: 批量向量化 ──
    texts = [r.text for r in records]
    try:
        embeddings = embed_batch(texts)
    except Exception as e:
        logger.error(f"向量化过程异常: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"向量化失败: {str(e)}",
        )

    # ── Step 4: 写入 ChromaDB ──
    ids = [f"{Path(r.file_path).stem}_{i}" for i, r in enumerate(records)]
    metadatas = [r.metadata for r in records]
    documents = texts

    try:
        chroma_client.add_documents(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents,
        )
    except Exception as e:
        logger.error(f"写入 ChromaDB 失败: {e}")
        raise HTTPException(status_code=500, detail=f"写入 ChromaDB 失败: {str(e)}")

    total = chroma_client.count_documents()
    logger.info(f"索引完成: {files_count} 个文件, {len(records)} 个 chunk 入库, 库中共 {total} 条")

    return IndexResponse(
        status="ok",
        count=len(records),
        files_count=files_count,
        message=f"成功索引 {files_count} 个文件, 共 {len(records)} 个文本片段",
    )


# ============================================================
#  GET /search — 语义搜索
# ============================================================

@router.get(
    "/search",
    response_model=SearchResponse,
    responses={400: {"model": ErrorResponse}, 502: {"model": ErrorResponse}},
)
async def search(
    q: str = Query(..., min_length=1, description="搜索关键词或问题"),
    top_k: int = Query(default=5, ge=1, le=50, description="返回结果数量"),
):
    """语义搜索 — 向量检索 + 返回结构化片段

    使用本地 sentence-transformers 模型进行向量化，无需 API Key。

    流程:
      1. 检查 ChromaDB 中是否有数据
      2. 调用 retriever.retrieve_context 进行语义检索
      3. 返回匹配到的 Top-K 文档片段 (含元数据)

    参数:
        q:      搜索关键词
        top_k:  返回结果数 (1-50)

    返回:
        { query, results: [{content, score, source, title, tags, chunk_index}], total }
    """
    # ── 检查是否有数据 ──
    try:
        doc_count = chroma_client.count_documents()
    except Exception:
        doc_count = 0

    if doc_count == 0:
        return SearchResponse(
            query=q,
            results=[],
            total=0,
        )

    # ── 语义检索 ──
    try:
        db_settings = _get_chunk_settings_from_db()
        results, _ = retrieve_context(query=q, top_k=top_k or db_settings["top_k"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"检索异常: {e}")
        raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")

    # ── 转为 Pydantic 模型 ──
    chunk_results = [
        ChunkResult(
            content=r["content"],
            score=r["score"],
            source=r["source"],
            title=r["title"],
            tags=r["tags"],
            chunk_index=r["chunk_index"],
        )
        for r in results
    ]

    return SearchResponse(query=q, results=chunk_results, total=len(chunk_results))


# ============================================================
#  POST /chat/stream — RAG 流式对话 (SSE)
# ============================================================
@router.post(
    "/chat/stream",
    responses={
        400: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def chat_stream(request: ChatStreamRequest):
    """RAG 流式问答 — SSE (Server-Sent Events)

    流程:
      1. 接收用户提问 + 可选历史
      2. retriever.retrieve_context() → 从本地笔记检索相关上下文
      3. llm.stream_chat_with_rag() → 异步流式调用 DeepSeek Chat
      4. StreamingResponse(text/event-stream) → 逐 token SSE 推送

    SSE 事件格式:
      event: metadata
      data: {"sources": [...]}

      data: <token_1>

      data: <token_2>

      ...

      data: [DONE]

    前端可用 EventSource 或 fetch + ReadableStream 消费。
    """
    # ── 1. 检索上下文 ──
    retrieval_error: str | None = None
    try:
        db_settings = _get_chunk_settings_from_db()
        results, context_text = retrieve_context(
            query=request.query,
            top_k=db_settings["top_k"],
            score_threshold=db_settings["score_threshold"],
        )
    except Exception as e:
        retrieval_error = f"笔记检索异常: {str(e)}"
        logger.error(retrieval_error)
        results, context_text = [], ""

    # ── 2. SSE 事件生成器 ──
    async def event_generator():
        # ── 如果有检索错误, 先 yield 错误事件 ──
        if retrieval_error:
            yield f"event: error\ndata: {json.dumps({'message': retrieval_error}, ensure_ascii=False)}\n\n"

        # ── 发送 sources 元数据事件 ──
        sources_data = [
            {
                "content": r["content"],
                "score": r["score"],
                "source": r["source"],
                "title": r["title"],
                "tags": r["tags"],
                "chunk_index": r["chunk_index"],
            }
            for r in results
        ]
        yield f"event: metadata\ndata: {json.dumps({'sources': sources_data}, ensure_ascii=False)}\n\n"

        # ── 流式生成 token ──
        try:
            async for token in stream_chat_with_rag(
                query=request.query,
                context_text=context_text,
                history=request.history,
                api_key=db_settings["deepseek_api_key"] or None,
                base_url=db_settings["deepseek_base_url"] or None,
                model=db_settings["chat_model"] or None,
                temperature=db_settings["temperature"],
                max_tokens=db_settings["max_tokens"],
                top_p=db_settings["top_p"],
                max_history=db_settings["max_history"],
                system_prompt=db_settings["system_prompt"] or None,
            ):
                yield f"data: {token}\n\n"

        except ValueError as e:
            # API Key 未配置等可预见的错误
            error_msg = str(e)
            logger.error(f"对话错误: {error_msg}")
            yield f"data: [ERROR] {error_msg}\n\n"

        except Exception as e:
            error_msg = f"对话异常: {str(e)}"
            logger.error(error_msg)
            yield f"data: [ERROR] {error_msg}\n\n"

        # ── 结束标志 ──
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
