<script setup lang="ts">
import { ref, watch, nextTick } from "vue";
import { useChatStore, type Source } from "../stores/chat";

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

// ── 引用来源组件 ──
function sourceLabel(s: Source): string {
  return s.title || s.source.replace(/\.md$/, "");
}
</script>

<template>
  <div class="flex flex-col h-full bg-white border border-gray-200/80 rounded-2xl shadow-sm overflow-hidden">
    <!-- 头部 -->
    <div class="flex items-center justify-between px-5 py-3 border-b border-gray-100">
      <div class="flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
        <span class="text-sm font-medium text-gray-600">AI 对话</span>
      </div>
      <div class="flex items-center gap-2">
        <span v-if="store.isStreaming" class="text-xs text-gray-400 animate-pulse">思考中…</span>
        <button
          v-if="store.messages.length > 0"
          @click="store.clearMessages()"
          class="text-xs text-gray-400 hover:text-red-400 transition-colors px-2 py-1 rounded-md hover:bg-gray-50"
        >
          清空对话
        </button>
      </div>
    </div>

    <!-- 消息列表 -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto px-5 py-4 space-y-5 scroll-smooth"
    >
      <!-- 空状态 -->
      <div
        v-if="store.messages.length === 0"
        class="flex flex-col items-center justify-center h-full text-center text-gray-300 select-none"
      >
        <div class="text-5xl mb-4">🧠</div>
        <p class="text-sm font-medium text-gray-400">Markdown Brain RAG</p>
        <p class="text-xs text-gray-300 mt-1">在下方输入问题，AI 将基于你的本地笔记回答</p>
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
              'bg-gray-900 text-white rounded-2xl rounded-br-md': msg.role === 'user',
              'bg-gray-100 text-gray-800 rounded-2xl rounded-bl-md': msg.role === 'assistant',
              'bg-red-50 text-red-700 border border-red-200 rounded-2xl': msg.role === 'error',
            }"
            class="px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap break-words"
          >
            {{ msg.content }}
            <!-- 流式闪烁光标 -->
            <span
              v-if="store.isStreaming && i === store.messages.length - 1 && msg.role === 'assistant'"
              class="inline-block w-[2px] h-[1em] bg-gray-500 ml-0.5 animate-pulse align-middle"
            ></span>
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
              class="group relative inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-indigo-50 border border-indigo-100 text-xs text-indigo-600 cursor-help transition-colors hover:bg-indigo-100"
            >
              <!-- 来源文件图标 -->
              <svg class="w-3 h-3 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <span>{{ sourceLabel(src) }}</span>
              <span class="text-[10px] text-indigo-400/70">({{ (src.score * 100).toFixed(0) }}%)</span>
              <!-- Tooltip 预览 -->
              <div
                class="absolute bottom-full left-0 mb-1.5 hidden group-hover:block w-64 bg-gray-900 text-white text-xs rounded-lg p-2 shadow-lg z-10 whitespace-normal leading-relaxed"
              >
                {{ src.content.slice(0, 200) }}…
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区 -->
    <div class="border-t border-gray-100 px-4 py-3 bg-white">
      <div class="flex items-end gap-2 bg-gray-50 rounded-xl px-4 py-2 border border-gray-200/60 focus-within:border-gray-300 focus-within:bg-white transition-all">
        <textarea
          v-model="input"
          rows="1"
          placeholder="输入问题，基于笔记回答..."
          class="flex-1 bg-transparent text-sm text-gray-700 placeholder-gray-400 resize-none outline-none leading-relaxed py-1 max-h-32"
          @keydown="onKeydown"
          :disabled="store.isStreaming"
        ></textarea>
        <button
          @click="send"
          :disabled="store.isStreaming || !input.trim()"
          class="shrink-0 w-8 h-8 flex items-center justify-center rounded-lg bg-gray-900 text-white hover:bg-gray-800 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M12 19V5m0 0l-7 7m7-7l7 7" />
          </svg>
        </button>
      </div>
      <p class="text-[10px] text-gray-300 mt-1.5 text-center">
        Enter 发送 · Shift+Enter 换行
      </p>
    </div>
  </div>
</template>
