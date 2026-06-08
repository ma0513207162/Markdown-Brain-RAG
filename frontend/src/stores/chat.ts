import { defineStore } from "pinia";
import { ref, computed, nextTick } from "vue";
import { chatStreamFetch } from "../api";
import {
  fetchSessions as apiFetchSessions,
  fetchSession as apiFetchSession,
  createSession as apiCreateSession,
  updateSession as apiUpdateSession,
  deleteSessionApi,
  togglePinSessionApi,
  type Message as ApiMessage,
  type Session as ApiSession,
  type SessionMeta,
} from "../api";

// ════════════════════════════════════════════════════
//  类型定义 (前端使用 camelCase)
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
  createdAt: string;   // 前端 camelCase
  updatedAt: string;
  pinned: boolean;
}

// ════════════════════════════════════════════════════
//  Helper: API snake_case ↔ 前端 camelCase
// ════════════════════════════════════════════════════

function apiToSession(api: ApiSession): ChatSession {
  return {
    id: api.id,
    title: api.title,
    messages: api.messages as Message[],
    createdAt: api.created_at,
    updatedAt: api.updated_at,
    pinned: api.pinned,
  };
}

function metaToSessionMeta(meta: SessionMeta): ChatSession {
  return {
    id: meta.id,
    title: meta.title,
    messages: [],
    createdAt: meta.created_at,
    updatedAt: meta.updated_at,
    pinned: meta.pinned,
  };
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
      // 解码后端转义的换行符
      msg.content += payload.replace(/\\n/g, "\n");
      break;
  }
}

// ════════════════════════════════════════════════════
//  Store
// ════════════════════════════════════════════════════

export const useChatStore = defineStore("chat", () => {
  // ── 多会话状态 (内存缓存, 后端 SQLite 是真实来源) ──
  const sessions = ref<Record<string, ChatSession>>({});
  const currentSessionId = ref<string | null>(null);
  const loaded = ref(false); // 是否已从后端加载

  // ── 当前会话的消息 ──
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

  // ── 会话列表 (固定的排前面, 再按 updatedAt 倒序) ──
  const sessionList = computed(() =>
    Object.values(sessions.value).sort((a, b) => {
      if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
      return new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime();
    }),
  );

  const isStreaming = ref(false);
  const scrollTrigger = ref(0);

  // ════════════════════════════════════════════════════
  //  初始化: 从后端加载所有会话
  // ════════════════════════════════════════════════════

  async function loadFromBackend() {
    try {
      const metas = await apiFetchSessions();
      const map: Record<string, ChatSession> = {};
      for (const m of metas) {
        const s = metaToSessionMeta(m);
        map[s.id] = s;
      }
      sessions.value = map;

      // 如果有会话, 自动切换到第一个并加载消息
      const ids = Object.keys(map);
      if (ids.length > 0) {
        currentSessionId.value = ids[0];
        await _loadSessionMessages(ids[0]);
      }
    } catch {
      // 后端不可用时, 本地会创建一个空会话
    }
    loaded.value = true;
  }

  async function _loadSessionMessages(sessionId: string) {
    try {
      const apiSession = await apiFetchSession(sessionId);
      if (sessions.value[sessionId]) {
        sessions.value[sessionId] = apiToSession(apiSession);
      }
    } catch {
      // 静默忽略
    }
  }

  // ── 如果没有会话, 自动创建一个 ──
  async function _ensureSession() {
    if (!currentSessionId.value || !sessions.value[currentSessionId.value]) {
      await createNewSession();
    }
  }

  // ════════════════════════════════════════════════════
  //  createNewSession
  // ════════════════════════════════════════════════════

  async function createNewSession() {
    try {
      const apiSession = await apiCreateSession();
      const session = apiToSession(apiSession);
      sessions.value[session.id] = session;
      currentSessionId.value = session.id;
      scrollTrigger.value++;
    } catch {
      // 后端不可用时创建本地兜底
      const id = `session_local_${Date.now()}`;
      sessions.value[id] = {
        id,
        title: "新对话",
        messages: [],
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        pinned: false,
      };
      currentSessionId.value = id;
      scrollTrigger.value++;
    }
  }

  // ════════════════════════════════════════════════════
  //  switchSession
  // ════════════════════════════════════════════════════

  async function switchSession(id: string) {
    if (!sessions.value[id] || id === currentSessionId.value) return;

    currentSessionId.value = id;
    scrollTrigger.value++;

    // 如果当前缓存的消息列表为空(仅元数据), 从后端加载
    if (sessions.value[id].messages.length === 0) {
      await _loadSessionMessages(id);
    }
  }

  // ════════════════════════════════════════════════════
  //  deleteSession
  // ════════════════════════════════════════════════════

  async function deleteSession(id: string) {
    try {
      await deleteSessionApi(id);
    } catch {
      // 后端删除失败也继续清理本地
    }

    const { [id]: _, ...rest } = sessions.value;
    sessions.value = rest;

    if (currentSessionId.value === id) {
      const keys = Object.keys(rest);
      if (keys.length > 0) {
        currentSessionId.value = keys[0];
        if (sessions.value[keys[0]]?.messages.length === 0) {
          await _loadSessionMessages(keys[0]);
        }
      } else {
        await createNewSession();
      }
    }
    scrollTrigger.value++;
  }

  // ════════════════════════════════════════════════════
  //  togglePin
  // ════════════════════════════════════════════════════

  async function togglePin(id: string) {
    const session = sessions.value[id];
    if (!session) return;

    // 乐观更新
    session.pinned = !session.pinned;
    sessions.value = { ...sessions.value };

    try {
      const updated = await togglePinSessionApi(id);
      // 用后端返回的实际状态同步
      if (sessions.value[id]) {
        sessions.value[id].pinned = updated.pinned;
        sessions.value = { ...sessions.value };
      }
    } catch {
      // 失败时回滚
      session.pinned = !session.pinned;
      sessions.value = { ...sessions.value };
    }
  }

  // ════════════════════════════════════════════════════
  //  持久化当前会话到后端
  // ════════════════════════════════════════════════════

  async function _persistCurrentSession() {
    const sid = currentSessionId.value;
    if (!sid || !sessions.value[sid]) return;

    const session = sessions.value[sid];
    try {
      await apiUpdateSession(sid, {
        messages: session.messages as ApiMessage[],
        title: session.title,
      });
    } catch {
      // 静默失败 — 下次会再同步
    }
  }

  // ════════════════════════════════════════════════════
  //  renameSession
  // ════════════════════════════════════════════════════

  async function renameSession(id: string, newTitle: string) {
    const session = sessions.value[id];
    if (!session) return;

    const oldTitle = session.title;
    session.title = newTitle;

    try {
      await apiUpdateSession(id, { title: newTitle });
    } catch {
      session.title = oldTitle;
      sessions.value = { ...sessions.value };
    }
  }

  // ════════════════════════════════════════════════════
  //  clearMessages
  // ════════════════════════════════════════════════════

  async function clearMessages() {
    const sid = currentSessionId.value;
    if (sid && sessions.value[sid]) {
      sessions.value[sid].messages = [];
      sessions.value[sid].title = "新对话";
      await _persistCurrentSession();
    }
    scrollTrigger.value++;
  }

  // ════════════════════════════════════════════════════
  //  sendMessageStream
  // ════════════════════════════════════════════════════

  async function sendMessageStream(query: string) {
    if (!query.trim() || isStreaming.value) return;

    await _ensureSession();
    const sid = currentSessionId.value!;
    const session = sessions.value[sid];

    // ── 追加用户消息 ──
    session.messages.push({ role: "user", content: query });

    // 自动生成标题
    if (session.title === "新对话") {
      session.title = extractTitle(session.messages);
    }

    // 用户消息后持久化一次 (保存标题)
    await _persistCurrentSession();

    isStreaming.value = true;
    nextTick(() => scrollTrigger.value++);

    // ── 助理占位 ──
    const assistantMsg: Message = {
      role: "assistant",
      content: "",
      sources: [],
    };
    session.messages.push(assistantMsg);

    // ── 构建历史 ──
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
          if (line.startsWith("event: ")) {
            currentEvent = line.slice(7).trim();
          } else if (line.startsWith("data: ")) {
            const payload = line.slice(6);
            handleSSEEvent(currentEvent, payload, assistantMsg);
            currentEvent = "";
          }
        }

        // 替换整个 sessions 引用 → 强制所有 computed 重新求值 → 触发 DOM 更新
        sessions.value = { ...sessions.value, [sid]: { ...sessions.value[sid]!, messages: [...session.messages] } };
        scrollTrigger.value++;
        await nextTick();
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      assistantMsg.role = "error";
      assistantMsg.content = `网络异常: ${msg}`;
    } finally {
      isStreaming.value = false;
      nextTick(() => scrollTrigger.value++);

      // ── 流式完成后持久化 ──
      await _persistCurrentSession();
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
    loaded,
    // 方法
    loadFromBackend,
    createNewSession,
    switchSession,
    deleteSession,
    togglePin,
    renameSession,
    clearMessages,
    sendMessageStream,
  };
});
