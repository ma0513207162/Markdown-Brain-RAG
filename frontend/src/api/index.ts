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
}

export interface NoteContent {
  path: string;
  title: string;
  content: string;
  size_bytes: number;
  last_modified: string;
}

export interface ChunkResult {
  content: string;
  score: number;
  source: string;
  title: string;
  tags: string;
  chunk_index: number;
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

/** 获取笔记列表 (后端返回扁平数组) */
export async function fetchNotes(): Promise<NoteInfo[]> {
  const { data } = await api.get<NoteInfo[]>("/notes");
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

/** 语义搜索 */
export async function searchNotes(query: string, topK = 5): Promise<ChunkResult[]> {
  const { data } = await api.get("/search", {
    params: { q: query, top_k: topK },
  });
  return data.results ?? [];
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

export default api;
