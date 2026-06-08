"""
Pydantic 请求 / 响应模型

所有 API 接口的输入输出格式在此统一定义,
确保前后端、路由、检索模块之间的数据结构一致。
"""

from pydantic import BaseModel, Field


# ── 检索结果 ──

class ChunkResult(BaseModel):
    """单条检索结果片段 (供前端渲染引用来源)"""
    content: str = Field(..., description="匹配到的文本片段")
    score: float = Field(..., description="余弦相似度分数, 越大越相关")
    source: str = Field(..., description="来源文件路径 (相对路径)")
    title: str = Field(default="", description="笔记标题 (来自 frontmatter)")
    tags: str = Field(default="", description="标签 (逗号分隔)")
    chunk_index: int = Field(default=0, description="该片段在原文中的分块序号")


# ── 笔记列表 ──

class NoteInfo(BaseModel):
    """笔记元信息"""
    path: str = Field(..., description="相对路径")
    title: str = Field(default="", description="笔记标题")
    size_bytes: int = Field(0, description="文件大小 (字节)")
    last_modified: str = Field("", description="最后修改时间 (ISO-8601)")
    indexed: bool = Field(False, description="是否已被向量化存入 ChromaDB")


# ── 索引接口 ──

class IndexResponse(BaseModel):
    """POST /api/index/refresh 的响应"""
    status: str = Field(..., description="ok / error")
    count: int = Field(0, description="成功写入的文档 (chunk) 数")
    files_count: int = Field(0, description="扫描到的 Markdown 文件数")
    message: str = Field("", description="详细信息, 失败时包含错误原因")


# ── 搜索接口 ──

class SearchRequest(BaseModel):
    """GET /api/search 的查询参数 (也可作为 POST body)"""
    q: str = Field(..., min_length=1, description="搜索关键词, 匹配文件名或标题")
    top_k: int = Field(default=20, ge=1, le=100, description="返回 Top-K 条结果")


class SearchResponse(BaseModel):
    """GET /api/search 的响应"""
    query: str = Field(..., description="原始查询")
    results: list[ChunkResult] = Field(default_factory=list, description="按文件名匹配的笔记列表")
    total: int = Field(0, description="本次返回的结果数量")


# ── 对话接口 (RAG 流式) ──

class ChatStreamRequest(BaseModel):
    """POST /api/chat/stream 的请求体"""
    query: str = Field(..., min_length=1, description="用户当前提问")
    history: list[dict] | None = Field(
        default=None,
        description="对话历史, 每项格式: {role: 'user'|'assistant', content: '...'}",
    )


class ChatStreamResponse(BaseModel):
    """POST /api/chat/stream 的最终响应元数据 (非流式部分)

    注意: 实际回答内容通过 SSE 流式传输, 此模型仅用于描述响应结构。
    """
    sources: list[ChunkResult] = Field(default_factory=list, description="本次引用的笔记上下文来源")


# ── 笔记内容 ──

class NoteContentResponse(BaseModel):
    """单篇笔记的完整内容"""
    path: str = Field(..., description="相对路径")
    title: str = Field(default="", description="笔记标题")
    content: str = Field(..., description="笔记全文 Markdown 原始内容")
    size_bytes: int = Field(0, description="文件大小")
    last_modified: str = Field("", description="最后修改时间")


# ── 上传笔记 ──

class UploadResponse(BaseModel):
    """POST /notes/upload 的响应"""
    status: str = Field("ok", description="状态")
    note: NoteInfo = Field(..., description="上传后的笔记信息")
    message: str = Field("上传成功", description="详细信息")


# ── 通用 ──

class ErrorResponse(BaseModel):
    """统一错误响应"""
    detail: str = Field(..., description="错误描述")
