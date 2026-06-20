import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 60_000,
});

// ── 类型定义 ──

export interface NoteInfo {
  path: string;
  title: string;
  size_bytes: number;
  last_modified: string;
  indexed: boolean;
}

export interface NoteContent {
  path: string;
  title: string;
  content: string;
  size_bytes: number;
  last_modified: string;
}

/** 笔记详情 (含 frontmatter、标签、统计) */
export interface NoteDetail {
  path: string;
  title: string;
  content: string;
  size_bytes: number;
  last_modified: string;
  indexed: boolean;
  frontmatter: Record<string, unknown>;
  tags: string[];
  char_count: number;
  line_count: number;
  chunk_count: number;
}

/** 笔记库统计 */
export interface NotesStats {
  total_count: number;
  total_size_bytes: number;
  indexed_count: number;
  unindexed_count: number;
  total_chunks: number;
  tags_cloud: { tag: string; count: number }[];
}

/** 批量操作响应 */
export interface BatchResponse {
  status: string;
  total: number;
  success: number;
  failed: number;
  details: { path: string; status: string; message: string }[];
}

export interface IndexResponse {
  status: string;
  count: number;
  files_count: number;
  message: string;
}

export interface UploadResponse {
  status: string;
  note: NoteInfo;
  message: string;
}

/** 获取笔记列表 (后端返回扁平数组, 支持按 query 过滤文件名/标题) */
export async function fetchNotes(query?: string): Promise<NoteInfo[]> {
  const params: Record<string, string> = {};
  if (query) params.query = query;
  const { data } = await api.get<NoteInfo[]>("/notes", { params });
  return data;
}

/** 触发全量重索引 */
export async function triggerIndex(): Promise<IndexResponse> {
  const { data } = await api.post<IndexResponse>("/index/refresh");
  return data;
}

/** 上传 Markdown 文件 */
export async function uploadNote(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post<UploadResponse>("/notes/upload", form);
  return data;
}

/** 获取指定笔记的 Markdown 内容 */
export async function fetchNoteContent(path: string): Promise<NoteContent> {
  const { data } = await api.get<NoteContent>(`/notes/${path}`);
  return data;
}

/** 删除指定笔记 */
export async function deleteNote(path: string): Promise<{ status: string; message: string }> {
  const { data } = await api.delete(`/notes/${path}`);
  return data;
}

/** 对指定笔记进行增量索引 */
export async function indexNote(path: string): Promise<IndexResponse> {
  const { data } = await api.post<IndexResponse>(`/notes/${encodeURIComponent(path)}/index`);
  return data;
}

/** RAG 流式对话 — 使用 fetch POST + ReadableStream (在 store 中使用) */
export async function chatStreamFetch(
  query: string,
  history: { role: "user" | "assistant"; content: string }[],
): Promise<Response> {
  return fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, history }),
  });
}

// ═══════════════════════════════════════════════════════════
//  设置管理 — 扩展字段
// ═══════════════════════════════════════════════════════════

export interface AppSettings {
  [key: string]: string;
}

/** 设置项默认值 (用于表单初始化) */
export const SETTINGS_DEFAULTS: Record<string, string> = {
  DEEPSEEK_API_KEY: "",
  DEEPSEEK_BASE_URL: "https://api.deepseek.com",
  CHAT_MODEL: "deepseek-chat",
  CHUNK_SIZE: "500",
  CHUNK_OVERLAP: "50",
  TOP_K: "5",
  SCORE_THRESHOLD: "0.0",
  TEMPERATURE: "0.7",
  MAX_TOKENS: "4096",
  TOP_P: "1.0",
  MAX_HISTORY: "20",
  SYSTEM_PROMPT: "",
};

/** 获取所有设置 (API Key 自动脱敏) */
export async function fetchSettings(): Promise<AppSettings> {
  const { data } = await api.get<AppSettings>("/settings");
  return data;
}

/** 批量保存设置 */
export async function saveSettings(payload: AppSettings): Promise<{ status: string; updated_count: number }> {
  const { data } = await api.post("/settings", payload);
  return data;
}

/** 测试 API Key 连通性 */
export async function testApiKey(payload: {
  DEEPSEEK_API_KEY?: string;
  DEEPSEEK_BASE_URL?: string;
}): Promise<{ status: string; message: string }> {
  const { data } = await api.post("/settings/test", payload);
  return data;
}

// ═══════════════════════════════════════════════════════════
//  会话管理
// ═══════════════════════════════════════════════════════════

export interface SessionMeta {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  pinned: boolean;
}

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

export interface Session {
  id: string;
  title: string;
  messages: Message[];
  created_at: string;
  updated_at: string;
  pinned: boolean;
}

/** 获取所有会话列表 (不含 messages 正文) */
export async function fetchSessions(): Promise<SessionMeta[]> {
  const { data } = await api.get<SessionMeta[]>("/sessions");
  return data;
}

/** 创建新会话 */
export async function createSession(): Promise<Session> {
  const { data } = await api.post<Session>("/sessions");
  return data;
}

/** 获取单条会话 (含 messages) */
export async function fetchSession(id: string): Promise<Session> {
  const { data } = await api.get<Session>(`/sessions/${encodeURIComponent(id)}`);
  return data;
}

/** 更新会话 (messages / title) */
export async function updateSession(
  id: string,
  payload: { messages?: Message[]; title?: string },
): Promise<Session> {
  const { data } = await api.put<Session>(
    `/sessions/${encodeURIComponent(id)}`,
    payload,
  );
  return data;
}

/** 删除会话 */
export async function deleteSessionApi(id: string): Promise<{ status: string; message: string }> {
  const { data } = await api.delete(`/sessions/${encodeURIComponent(id)}`);
  return data;
}

/** 切换会话固定状态 */
export async function togglePinSessionApi(id: string): Promise<Session> {
  const { data } = await api.put<Session>(`/sessions/${encodeURIComponent(id)}/pin`);
  return data;
}

// ═══════════════════════════════════════════════════════════
//  笔记库管理 (批量操作)
// ═══════════════════════════════════════════════════════════

/** 获取笔记详情 (含 frontmatter 元数据、标签、统计) */
export async function fetchNoteDetail(path: string): Promise<NoteDetail> {
  const { data } = await api.get<NoteDetail>(`/notes/detail/${encodeURIComponent(path)}`);
  return data;
}

/** 批量索引笔记 */
export async function batchIndexNotes(paths: string[]): Promise<BatchResponse> {
  const { data } = await api.post<BatchResponse>("/notes/batch/index", { paths });
  return data;
}

/** 批量删除笔记 */
export async function batchDeleteNotes(paths: string[]): Promise<BatchResponse> {
  const { data } = await api.post<BatchResponse>("/notes/batch/delete", { paths });
  return data;
}

/** 获取笔记库统计 */
export async function fetchNotesStats(): Promise<NotesStats> {
  const { data } = await api.get<NotesStats>("/notes/stats");
  return data;
}

/** 批量导出笔记 (ZIP) */
export async function exportNotes(paths: string[]): Promise<Blob> {
  const { data } = await api.post("/notes/export", { paths }, { responseType: "blob" });
  return data;
}

export default api;
