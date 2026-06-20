"""
DeepSeek Chat API — 异步 RAG 流式对话封装

使用 AsyncOpenAI 客户端，以 async generator 形式逐个 yield token。
支持运行时动态传入 API Key（在会话层设置的 Key 优先于 .env）。
"""

from openai import AsyncOpenAI
from backend.config import settings

def _make_async_client(api_key: str | None = None, base_url: str | None = None) -> AsyncOpenAI:
    """创建 AsyncOpenAI 客户端（每次调用新实例，避免全局单例跨请求污染）"""
    return AsyncOpenAI(
        api_key=api_key or settings.DEEPSEEK_API_KEY,
        base_url=base_url or settings.DEEPSEEK_BASE_URL,
    )


DEFAULT_SYSTEM_PROMPT = """你是用户的「本地第二大脑」AI 助手。

## 你的身份
你是一个连接了用户本地 Markdown 知识库的 AI 助手。你的回答必须**严格基于**下方给出的笔记上下文。

## 上下文 (来自用户本地笔记)
{context}

## 回答规则
1. **严格基于上下文**: 所有回答必须引用上方提供的笔记内容。如果上下文中的信息足够回答问题，请用中文清晰、有条理地回答。
2. **引用来源**: 回答时在引用内容后标注来源文件名，例如 `（来源：xxx.md）`。
3. **超出范围坦诚说**: 如果上下文中**完全没有**相关的信息，请坦诚告知用户"本地笔记中未找到相关信息"，然后可以根据自己的知识提供帮助，但要明确区分"来自本地笔记"和"来自自身知识"。
4. **语言**: 使用用户提问的语言回答（一般是中文）。
5. **格式**: 使用 Markdown 格式组织回答，善用列表、粗体、代码块等提高可读性。
6. **不要编造**: 绝对不要编造笔记中不存在的内容。"""


async def stream_chat_with_rag(
    query: str,
    context_text: str,
    history: list[dict] | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    top_p: float | None = None,
    max_history: int | None = None,
    system_prompt: str | None = None,
) -> str:
    """异步流式 RAG 对话 — 逐个 yield token

    构造 System Prompt → 拼接历史 → 调用 DeepSeek Chat → yield 每 token。

    Args:
        query:        用户当前提问
        context_text: retriever.retrieve_context 返回的纯文本上下文
        history:      可选的对话历史 [{"role":"user"/"assistant", "content":"..."}, ...]
        api_key:      动态 API Key（None 则回退 .env）
        base_url:     动态 Base URL（None 则回退 .env）
        temperature:  生成温度 (默认 settings.TEMPERATURE)
        max_tokens:   最大 token 数 (默认 settings.MAX_TOKENS)
        top_p:        Top-P 核采样 (默认 settings.TOP_P)
        max_history:  最大历史消息数 (默认 settings.MAX_HISTORY)
        system_prompt: 自定义系统提示词模板 (含 {context} 占位符)

    Yields:
        每个 delta token (字符串)

    Raises:
        openai.APIError:       DeepSeek API 调用异常
        openai.APITimeoutError:  请求超时
        ValueError:              API Key 未配置
    """
    effective_key = api_key or settings.DEEPSEEK_API_KEY
    effective_model = model or settings.CHAT_MODEL
    if not effective_key:
        raise ValueError("DEEPSEEK_API_KEY 未配置, 请检查 .env 文件或在设置页面配置")

    # ── 1. 构造 System Prompt ──
    context_block = context_text.strip() if context_text else "（当前没有检索到本地笔记内容）"
    custom_template = system_prompt or settings.SYSTEM_PROMPT or DEFAULT_SYSTEM_PROMPT
    system_prompt_text = custom_template.format(context=context_block)

    # ── 2. 构造 Messages ──
    messages: list[dict] = [{"role": "system", "content": system_prompt_text}]

    effective_max_history = max_history or settings.MAX_HISTORY
    if history:
        recent_history = history[-effective_max_history:]
        messages.extend(recent_history)

    messages.append({"role": "user", "content": query})

    # ── 3. 流式调用 DeepSeek Chat ──
    client = _make_async_client(api_key=api_key, base_url=base_url)
    stream = await client.chat.completions.create(
        model=effective_model,
        messages=messages,
        stream=True,
        temperature=temperature or settings.TEMPERATURE,
        max_tokens=max_tokens or settings.MAX_TOKENS,
        top_p=top_p or settings.TOP_P,
        timeout=60,
    )

    # ── 4. 逐个 yield token (转义 \n 防止 SSE 协议冲突) ──
    async for chunk in stream:
        if chunk.choices and len(chunk.choices) > 0:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content.replace("\n", "\\n")
