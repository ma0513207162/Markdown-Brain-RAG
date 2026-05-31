/** 笔记元信息 */
export interface NoteMeta {
  path: string;
  title: string;
  size_bytes: number;
  last_modified: string;
}

/** 检索结果片段 */
export interface SearchResult {
  content: string;
  score: number;
  source: string;
}

/** 对话消息 */
export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}
