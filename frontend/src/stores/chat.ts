import { defineStore } from "pinia";
import { ref, nextTick } from "vue";
import { chatStreamFetch } from "../api";

// ── 类型定义 ──

export interface Source {
  content: string;
  score: number;
  source: string;
  title: string;
  tags: string;
  chunk_index: number;
}

export interface Message {
  role: "user" | "assistant" | "error";
  content: string;
  sources?: Source[];
}

/** 严格的历史消息类型 (不含 error) */
interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

// ── SSE 事件处理 (纯函数, 无 this 问题) ──

function handleSSEEvent(
  eventType: string,
  payload: string,
  msg: Message,
) {
  if (payload === "[DONE]") return;

  switch (eventType) {
    case "error": {
      try {
        const errData = JSON.parse(payload);
        msg.role = "error";
        msg.content = `⚠️ ${errData.message ?? "检索服务异常"}`;
      } catch {
        msg.role = "error";
        msg.content = `⚠️ ${payload}`;
      }
      break;
    }
    case "metadata": {
      try {
        const meta = JSON.parse(payload);
        msg.sources = meta.sources ?? [];
      } catch {
        // 解析失败则忽略
      }
      break;
    }
    default: {
      // 普通 token: 追加到内容
      msg.content += payload;
      break;
    }
  }
}

// ── Store ──

export const useChatStore = defineStore("chat", () => {
  const messages = ref<Message[]>([]);
  const isStreaming = ref(false);
  // 自动滚动触发器
  const scrollTrigger = ref(0);

  /** 清空对话 */
  function clearMessages() {
    messages.value = [];
    scrollTrigger.value++;
  }

  /**
   * 使用 fetch POST + ReadableStream 消费 SSE 流
   *
   * 后端 SSE 格式:
   *   event: error       data: {"message":"..."}
   *   event: metadata    data: {"sources":[...]}
   *   data: <token>
   *   data: [DONE]
   */
  async function sendMessageStream(query: string) {
    if (!query.trim() || isStreaming.value) return;

    // ── 1. 追加用户消息 ──
    messages.value.push({ role: "user", content: query });
    isStreaming.value = true;
    nextTick(() => scrollTrigger.value++);

    // ── 2. 创建占位助理消息 ──
    const assistantMsg: Message = {
      role: "assistant",
      content: "",
      sources: [],
    };
    messages.value.push(assistantMsg);

    // ── 3. 构建历史 (排除 error 消息和当前正在流的消息) ──
    const history: HistoryMessage[] = messages.value
      .slice(0, -1) // 去掉刚 push 的 assistantMsg
      .filter((m): m is HistoryMessage => m.role !== "error")
      .map((m) => ({ role: m.role as "user" | "assistant", content: m.content }));

    try {
      const response = await chatStreamFetch(query, history);

      if (!response.ok) {
        // HTTP 层错误
        const body = await response.json().catch(() => ({}));
        assistantMsg.role = "error";
        assistantMsg.content = body.detail ?? `请求失败 (${response.status})`;
        isStreaming.value = false;
        nextTick(() => scrollTrigger.value++);
        return;
      }

      // ── 4. 读流 ──
      const reader = response.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let currentEvent = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // SSE 协议: 行以 \n 分隔, 事件以 \n\n 分隔
        const parts = buffer.split("\n");
        // 最后一段可能是未完成行, 保留到下次
        buffer = parts.pop() ?? "";

        for (const line of parts) {
          const trimmed = line.trim();

          if (trimmed.startsWith("event: ")) {
            currentEvent = trimmed.slice(7);
          } else if (trimmed.startsWith("data: ")) {
            const payload = trimmed.slice(6);
            handleSSEEvent(currentEvent, payload, assistantMsg);
            currentEvent = "";
          }
        }

        // 定期触发滚动更新
        if (scrollTrigger.value % 10 === 0 || done) {
          nextTick(() => scrollTrigger.value++);
        }
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      assistantMsg.role = "error";
      assistantMsg.content = `网络异常: ${msg}`;
    } finally {
      isStreaming.value = false;
      nextTick(() => scrollTrigger.value++);
    }
  }

  return {
    messages,
    isStreaming,
    scrollTrigger,
    clearMessages,
    sendMessageStream,
  };
});
