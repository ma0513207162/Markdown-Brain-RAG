"""
Markdown 文件扫描与解析
- 递归扫描 data/markdown/ 目录下的 .md / .mdx 文件
- 使用 python-frontmatter 解析 YAML frontmatter
- tiktoken 感知的文本分块 (重叠窗口)
"""

import frontmatter
import tiktoken
from pathlib import Path
from typing import NamedTuple

from backend.config import settings


# ── 公共数据结构 (对齐 vectorizer / chroma_client 的参数) ──

class ChunkRecord(NamedTuple):
    """一条分块记录 —— 三个文件之间的传递契约

    Attributes:
        file_path: 源文件绝对路径 (用于构建 source 元数据)
        metadata:  元数据字典 (title, tags, source, chunk_index, char_count)
        text:      分块后的文本内容
    """
    file_path: Path
    metadata: dict
    text: str


# ── 工具函数 ──

def _get_token_encoder():
    """获取 tiktoken 编码器 (cl100k_base = GPT-4 / DeepSeek 兼容)"""
    return tiktoken.get_encoding("cl100k_base")


def _is_hidden(path: Path) -> bool:
    """判断路径是否包含隐藏目录或文件"""
    return any(part.startswith(".") for part in path.parts)


# ── 公开 API ──

def scan_markdown_files(md_dir: str) -> list[Path]:
    """递归扫描目录下所有 .md / .mdx 文件, 排除隐藏路径

    Args:
        md_dir: 笔记根目录路径

    Returns:
        匹配文件的 Path 列表 (按文件名排序)
    """
    root = Path(md_dir)
    if not root.exists():
        root.mkdir(parents=True, exist_ok=True)
        return []

    files: list[Path] = []
    for ext in settings.SUPPORTED_EXTENSIONS:
        for p in root.rglob(f"*{ext}"):
            if not _is_hidden(p):
                files.append(p)

    files.sort(key=lambda p: str(p))
    return files


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """解析 YAML frontmatter, 返回 (meta_dict, body_text)

    使用 python-frontmatter 库:
    - 有 frontmatter → 解析出 meta, 剩余为 body
    - 无 frontmatter → meta 为空字典, body 为全文
    """
    try:
        post = frontmatter.loads(content)
        meta: dict = dict(post.metadata)            # 确保是普通 dict 而不是特殊类型
        body: str = post.content                # post.content 已经是 str 类型, 不需要再调用 str() 或 .strip()  
    except Exception:
        # 解析失败时, 全文当作 body
        meta, body = {}, content

    return meta, body


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """tiktoken 感知的文本分块 (重叠窗口)

    用 cl100k_base 编码器将文本转为 token 序列,
    按 chunk_size 切分, 相邻窗口保留 overlap 个 token 的重叠。

    Args:
        text:    原始文本 (可能很长)
        chunk_size:  每块的目标 token 数
        overlap:     相邻块之间的重叠 token 数

    Returns:
        分块文本列表

    Example:
        >>> chunk_text("A" * 2000, chunk_size=500, overlap=50)
        ["chunk_0...", "chunk_1...", ...]
    """
    if not text.strip():
        return []

    enc = _get_token_encoder()
    tokens = enc.encode(text)
    n = len(tokens)

    # 如果文本不足一块, 直接返回
    if n <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    step = chunk_size - overlap

    while start < n:
        end = min(start + chunk_size, n)
        chunk_tokens = tokens[start:end]
        chunks.append(enc.decode(chunk_tokens))
        start += step

    return chunks


def load_and_chunk(
    md_dir: str | None = None,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[ChunkRecord]:
    """全流程管线: 扫描 → 解析 frontmatter → 分块

    Args:
        md_dir:     笔记目录 (默认 settings.MARKDOWN_DIR)
        chunk_size: 目标 token 数 (默认 settings.CHUNK_SIZE)
        overlap:    重叠 token 数 (默认 settings.CHUNK_OVERLAP)

    Returns:
        ChunkRecord 列表, 每条包含:
        - file_path:  源文件 Path
        - metadata:   {title, tags, source, chunk_index, char_count}
        - text:       分块文本
    """
    md_dir = md_dir or settings.MARKDOWN_DIR
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    files = scan_markdown_files(md_dir)
    records: list[ChunkRecord] = []

    for file_path in files:
        # 读取文件
        raw = file_path.read_text(encoding="utf-8")

        # 解析 frontmatter
        meta, body = parse_frontmatter(raw)

        # 提取元数据 (设置合理的默认值)
        title = meta.get("title", file_path.stem)
        raw_tags = meta.get("tags", [])
        # ChromaDB metadata 中 tags 存为逗号分隔字符串
        if isinstance(raw_tags, list):
            tags_str = ", ".join(str(t) for t in raw_tags)
        else:
            tags_str = str(raw_tags)

        # 相对路径作为 source
        root = Path(md_dir)
        try:
            source = str(file_path.relative_to(root))
        except ValueError:
            source = file_path.name

        # 分块
        chunks = chunk_text(body, chunk_size, overlap)

        # 组装 ChunkRecord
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


def load_and_chunk_single(
    file_path: Path,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[ChunkRecord]:
    """只处理单个文件的扫描 → 分块管线

    复用已有的 parse_frontmatter() 和 chunk_text()。
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE          # 块的大小默认 500 token
    overlap = overlap or settings.CHUNK_OVERLAP             # overlap 默认 50 token

    if not file_path.exists() or not file_path.is_file():
        return []

    raw = file_path.read_text(encoding="utf-8")
    if not raw.strip():
        return []

    meta, body = parse_frontmatter(raw)         # 解析 frontmatter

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
