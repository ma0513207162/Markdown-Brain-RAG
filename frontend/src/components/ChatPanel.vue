<script setup lang="ts">
import { ref, watch, nextTick } from "vue";
import { useChatStore, type Source } from "../stores/chat";
import VueMarkdown from "vue-markdown-render";

/** markdown-it 选项 */
const mdOptions = {
  html: false,
  linkify: true,
  typographer: true,
  breaks: true,
};

const store = useChatStore();
const input = ref("");
const messagesContainer = ref<HTMLElement | null>(null);

// ── 自动滚动到底部 ──
watch(
  () => store.scrollTrigger,
  () => {
    nextTick(() => {
      if (messagesContainer.value) {
        messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
      }
    });
  },
);

// ── Enter 发送, Shift+Enter 换行 ──
function onKeydown(e: KeyboardEvent) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    send();
  }
}

function send() {
  const text = input.value.trim();
  if (!text || store.isStreaming) return;
  input.value = "";
  store.sendMessageStream(text);
}

function sourceLabel(s: Source): string {
  return s.title || s.source.replace(/\.md$/, "");
}
</script>

<template>
  <!-- 外层容器: w-full 撑满父级, h-full 占满高度 -->
  <div class="flex flex-col w-full h-full bg-white/70 backdrop-blur-sm shadow-sm overflow-hidden">
    <!-- 头部 -->
    <div class="flex items-center justify-between px-5 md:px-8 py-3 border-b border-brandAccent/10">
      <div class="flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-brandAccent"></span>
        <span class="text-sm font-medium text-brandGray-500">AI 对话</span>
      </div>
      <div class="flex items-center gap-3">
        <span v-if="store.isStreaming" class="text-xs text-brandGray-400 animate-pulse">思考中…</span>
        <button
          v-if="store.messages.length > 0"
          @click="store.clearMessages()"
          class="text-xs text-brandGray-400 hover:text-red-400 transition-colors px-2 py-1 rounded-md hover:bg-brandBg"
        >
          清空对话
        </button>
      </div>
    </div>

    <!-- 消息列表 — 内层 max-w-4xl mx-auto 控制阅读宽度 -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto scroll-smooth"
    >
      <div class="max-w-4xl mx-auto px-5 md:px-8 py-4 space-y-5">
        <!-- 空状态 -->
        <div
          v-if="store.messages.length === 0"
          class="flex flex-col items-center justify-center h-full min-h-[300px] text-center text-brandGray-300 select-none"
        >
          <div class="text-5xl mb-4">🧠</div>
          <p class="text-sm font-medium text-brandGray-400">Markdown Brain RAG</p>
          <p class="text-xs text-brandGray-300 mt-1">在下方输入问题，AI 将基于你的本地笔记回答</p>
        </div>

        <!-- 消息气泡 -->
        <div
          v-for="(msg, i) in store.messages"
          :key="i"
          class="flex"
          :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
        >
          <div class="max-w-[78%] space-y-1.5">
            <!-- 气泡主体 -->
            <div
              :class="{
                'bg-brandGray-700 text-white rounded-2xl rounded-br-md': msg.role === 'user',
                'bg-white text-brandGray-700 rounded-2xl rounded-bl-md border border-brandAccent/10': msg.role === 'assistant',
                'bg-red-50 text-red-700 border border-red-200 rounded-2xl': msg.role === 'error',
              }"
              class="px-4 py-3 text-sm leading-relaxed break-words"
            >
              <!-- 用户 & 错误消息: 纯文本 -->
              <template v-if="msg.role !== 'assistant'">
                <div class="whitespace-pre-wrap">{{ msg.content }}</div>
              </template>
              <!-- AI 消息: Markdown 渲染 -->
              <template v-else>
                <div class="markdown-body">
                  <VueMarkdown :source="msg.content" :options="mdOptions" />
                </div>
                <!-- 流式闪烁光标 -->
                <span
                  v-if="store.isStreaming && i === store.messages.length - 1"
                  class="inline-block w-[2px] h-[1em] bg-brandAccent ml-0.5 animate-pulse align-middle"
                ></span>
              </template>
            </div>

            <!-- 引用来源 (仅 AI 消息) -->
            <div
              v-if="msg.role === 'assistant' && msg.sources && msg.sources.length > 0"
              class="flex flex-wrap gap-1.5 px-1"
            >
              <div
                v-for="(src, j) in msg.sources"
                :key="j"
                :title="src.content"
                class="group relative inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-brandAccent/8 border border-brandAccent/15 text-xs text-brandAccent cursor-help transition-colors hover:bg-brandAccent/15"
              >
                <svg class="w-3 h-3 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <span>{{ sourceLabel(src) }}</span>
                <span class="text-[10px] text-brandAccent/60">({{ (src.score * 100).toFixed(0) }}%)</span>
                <div
                  class="absolute bottom-full left-0 mb-1.5 hidden group-hover:block w-64 bg-brandGray-700 text-white text-xs rounded-lg p-2 shadow-lg z-10 whitespace-normal leading-relaxed"
                >
                  {{ src.content.slice(0, 200) }}…
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区 — 同样 max-w-4xl mx-auto -->
    <div class="border-t border-brandAccent/10 bg-white/50">
      <div class="max-w-4xl mx-auto px-5 md:px-8 py-3">
        <div class="flex items-end gap-2 bg-brandBg rounded-xl px-4 py-2 border border-brandAccent/15 focus-within:border-brandAccent focus-within:bg-white transition-all">
          <textarea
            v-model="input"
            rows="1"
            placeholder="输入问题，基于笔记回答..."
            class="flex-1 bg-transparent text-sm text-brandGray-700 placeholder-brandGray-400 resize-none outline-none leading-relaxed py-1 max-h-32"
            @keydown="onKeydown"
            :disabled="store.isStreaming"
          ></textarea>
          <button
            @click="send"
            :disabled="store.isStreaming || !input.trim()"
            class="shrink-0 w-8 h-8 flex items-center justify-center rounded-lg bg-brandGray-700 text-white hover:bg-brandGray-800 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 19V5m0 0l-7 7m7-7l7 7" />
            </svg>
          </button>
        </div>
        <p class="text-[10px] text-brandGray-300 mt-1.5 text-center">
          Enter 发送 · Shift+Enter 换行
        </p>
      </div>
    </div>
  </div>
</template>

<style>
/* ── 对话消息 Markdown 渲染样式 ── */
.markdown-body {
  font-size: 14px;
  line-height: 1.65;
  color: #374151;
}
.markdown-body > :first-child {
  margin-top: 0;
}
.markdown-body > :last-child {
  margin-bottom: 0;
}
.markdown-body p {
  margin: 0.4em 0;
}
.markdown-body p:first-child {
  margin-top: 0;
}
.markdown-body p:last-child {
  margin-bottom: 0;
}

/* 标题 — 对话中缩小 */
.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4,
.markdown-body h5,
.markdown-body h6 {
  font-weight: 600;
  margin: 0.7em 0 0.3em;
  color: #111827;
}
.markdown-body h1 { font-size: 1.25em; }
.markdown-body h2 { font-size: 1.15em; }
.markdown-body h3 { font-size: 1.08em; }

/* 列表 */
.markdown-body ul,
.markdown-body ol {
  margin: 0.4em 0;
  padding-left: 1.5em;
}
.markdown-body li {
  margin: 0.15em 0;
}
.markdown-body li > ul,
.markdown-body li > ol {
  margin: 0.05em 0;
}

/* 代码 */
.markdown-body code {
  font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace;
  font-size: 0.86em;
  background: #f3f4f6;
  padding: 0.15em 0.4em;
  border-radius: 4px;
  color: #e11d48;
}
.markdown-body pre {
  background: #1f2937;
  color: #f3f4f6;
  padding: 0.8em 1em;
  border-radius: 8px;
  overflow-x: auto;
  margin: 0.6em 0;
  font-size: 0.86em;
  line-height: 1.5;
}
.markdown-body pre code {
  background: none;
  color: inherit;
  padding: 0;
  font-size: inherit;
  border-radius: 0;
}

/* 引用 */
.markdown-body blockquote {
  margin: 0.4em 0;
  padding: 0.3em 0.8em;
  border-left: 3px solid #99afb5;
  background: #f9fafb;
  border-radius: 0 6px 6px 0;
  color: #6b7280;
}
.markdown-body blockquote p {
  margin: 0.2em 0;
}

/* 链接 */
.markdown-body a {
  color: #2563eb;
  text-decoration: none;
  border-bottom: 1px solid transparent;
  transition: border-color 0.15s;
}
.markdown-body a:hover {
  border-bottom-color: #2563eb;
}

/* 粗体/斜体 */
.markdown-body strong {
  font-weight: 600;
  color: #111827;
}

/* 表格 */
.markdown-body table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.6em 0;
  font-size: 0.9em;
}
.markdown-body th,
.markdown-body td {
  border: 1px solid #d1d5db;
  padding: 0.35em 0.6em;
  text-align: left;
}
.markdown-body th {
  background: #f3f4f6;
  font-weight: 600;
}
.markdown-body tr:nth-child(even) {
  background: #f9fafb;
}

/* 分割线 */
.markdown-body hr {
  border: none;
  border-top: 1px solid #e5e7eb;
  margin: 0.8em 0;
}
</style>
