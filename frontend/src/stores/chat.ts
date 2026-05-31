import { defineStore } from "pinia";
import { ref, computed, watch, nextTick } from "vue";
import { chatStreamFetch } from "../api";

// ════════════════════════════════════════════════════
//  类型定义
// ════════════════════════════════════════════════════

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

interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  createdAt: string;
}

// ════════════════════════════════════════════════════
//  LocalStorage 持久化
// ════════════════════════════════════════════════════

const STORAGE_KEY = "mbrain_sessions";
const ACTIVE_KEY = "mbrain_active_session";

function loadSessions(): Record<string, ChatSession> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function saveSessions(sessions: Record<string, ChatSession>) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  } catch {
    // storage full — 静默忽略
  }
}

function loadActiveId(): string | null {
  return localStorage.getItem(ACTIVE_KEY);
}

function saveActiveId(id: string) {
  localStorage.setItem(ACTIVE_KEY, id);
}

let _idCounter = Date.now();
function generateId(): string {
  return `session_${++_idCounter}`;
}

function extractTitle(messages: Message[]): string {
  const first = messages.find((m) => m.role === "user");
  if (!first) return "新对话";
  const raw = first.content.slice(0, 30);
  return raw.length < first.content.length ? raw + "…" : raw;
}

// ════════════════════════════════════════════════════
//  SSE 事件处理
// ════════════════════════════════════════════════════

function handleSSEEvent(eventType: string, payload: string, msg: Message) {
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
        // 忽略
      }
      break;
    }
    default:
      msg.content += payload;
      break;
  }
}

// ════════════════════════════════════════════════════
//  Store
// ════════════════════════════════════════════════════

export const useChatStore = defineStore("chat", () => {
  // ── 多会话状态 ──
  const sessions = ref<Record<string, ChatSession>>(loadSessions());
  const currentSessionId = ref<string | null>(loadActiveId());

  // ── 当前会话的消息（快捷引用） ──
  const messages = computed<Message[]>({
    get() {
      const sid = currentSessionId.value;
      return sid && sessions.value[sid] ? sessions.value[sid].messages : [];
    },
    set(val: Message[]) {
      const sid = currentSessionId.value;
      if (sid && sessions.value[sid]) {
        sessions.value[sid].messages = val;
      }
    },
  });

  // ── 会话列表（按创建时间倒序） ──
  const sessionList = computed(() =>
    Object.values(sessions.value).sort(
      (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
    ),
  );

  const isStreaming = ref(false);
  const scrollTrigger = ref(0);

  // ── 观察变化并持久化 ──
  watch(sessions, (val) => saveSessions(val), { deep: true });
  watch(currentSessionId, (id) => {
    if (id) saveActiveId(id);
  });

  // ── 如果没有会话，自动创建一个 ──
  function _ensureSession() {
    if (!currentSessionId.value || !sessions.value[currentSessionId.value]) {
      createNewSession();
    }
  }

  /** 创建新会话并切换到它 */
  function createNewSession() {
    const id = generateId();
    const session: ChatSession = {
      id,
      title: "新对话",
      messages: [],
      createdAt: new Date().toISOString(),
    };
    sessions.value[id] = session;
    currentSessionId.value = id;
    scrollTrigger.value++;
  }

  /** 切换到指定会话 */
  function switchSession(id: string) {
    if (sessions.value[id] && id !== currentSessionId.value) {
      currentSessionId.value = id;
      scrollTrigger.value++;
    }
  }

  /** 删除指定会话 */
  function deleteSession(id: string) {
    const { [id]: _, ...rest } = sessions.value;
    sessions.value = rest;
    if (currentSessionId.value === id) {
      // 切到最近的一个，或创建新的
      const keys = Object.keys(rest);
      if (keys.length > 0) {
        currentSessionId.value = keys[0];
      } else {
        createNewSession();
      }
    }
    scrollTrigger.value++;
  }

  /** 清空当前对话 */
  function clearMessages() {
    const sid = currentSessionId.value;
    if (sid && sessions.value[sid]) {
      sessions.value[sid].messages = [];
    }
    scrollTrigger.value++;
  }

  /**
   * 流式发送消息 — 自动关联当前会话
   */
  async function sendMessageStream(query: string) {
    if (!query.trim() || isStreaming.value) return;

    _ensureSession();
    const sid = currentSessionId.value!;
    const session = sessions.value[sid];

    // ── 追加用户消息 ──
    session.messages.push({ role: "user", content: query });

    // 自动生成标题（第一条用户消息）
    if (session.title === "新对话") {
      session.title = extractTitle(session.messages);
    }

    isStreaming.value = true;
    nextTick(() => scrollTrigger.value++);

    // ── 助理占位 ──
    const assistantMsg: Message = {
      role: "assistant",
      content: "",
      sources: [],
    };
    session.messages.push(assistantMsg);

    // ── 构建历史（不含 error，不含当前占位） ──
    const history: HistoryMessage[] = session.messages
      .slice(0, -1)
      .filter((m): m is HistoryMessage => m.role !== "error")
      .map((m) => ({ role: m.role as "user" | "assistant", content: m.content }));

    try {
      const response = await chatStreamFetch(query, history);

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        assistantMsg.role = "error";
        assistantMsg.content = body.detail ?? `请求失败 (${response.status})`;
        isStreaming.value = false;
        nextTick(() => scrollTrigger.value++);
        return;
      }

      const reader = response.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let currentEvent = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n");
        buffer = parts.pop() ?? "";

        for (const line of parts) {
          const trimmed = line.trim();
          if (trimmed.startsWith("event: ")) {
            currentEvent = trimmed.slice(7);
          } else if (trimmed.startsWith("data: ")) {
            handleSSEEvent(currentEvent, trimmed.slice(6), assistantMsg);
            currentEvent = "";
          }
        }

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
    // 状态
    sessions,
    currentSessionId,
    messages,
    sessionList,
    isStreaming,
    scrollTrigger,
    // 方法
    createNewSession,
    switchSession,
    deleteSession,
    clearMessages,
    sendMessageStream,
  };
});
