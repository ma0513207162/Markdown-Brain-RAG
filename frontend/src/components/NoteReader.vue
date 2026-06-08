<script setup lang="ts">
import { ref, watch, computed } from "vue";
import VueMarkdownRender from "vue-markdown-render";
import { fetchNoteContent, type NoteInfo, type NoteContent } from "../api";

const props = defineProps<{
  note: NoteInfo | null;
}>();

const emit = defineEmits<{
  close: [];
}>();

// ── 加载状态 ──
const loading = ref(false);
const content = ref<NoteContent | null>(null);

// ── 剥离 frontmatter 后的正文 ──
const bodyContent = computed(() => {
  const raw = content.value?.content ?? "";
  if (raw.startsWith("---")) {
    const end = raw.indexOf("---", 3);
    if (end !== -1) {
      return raw.slice(end + 3).trim();
    }
  }
  return raw;
});

// ── 切换笔记时自动加载 ──
watch(
  () => props.note,
  async (note) => {
    if (!note) {
      content.value = null;
      return;
    }
    loading.value = true;
    try {
      content.value = await fetchNoteContent(note.path);
    } catch {
      content.value = null;
    } finally {
      loading.value = false;
    }
  },
  { immediate: true },
);
</script>

<template>
  <div class="flex flex-col w-full h-full bg-white/70 backdrop-blur-sm overflow-hidden">
    <!-- ═══ 顶部栏 ═══ -->
    <div
      class="flex items-center justify-between px-5 md:px-8 py-3 border-b border-brandAccent/10 shrink-0"
    >
      <div class="flex items-center gap-3 min-w-0">
        <!-- 标题 -->
        <div class="min-w-0">
          <h2 class="text-sm font-semibold text-brandGray-700 truncate flex items-center gap-2">
            {{ content?.title || note?.title || "笔记预览" }}
            <span
              v-if="note?.indexed"
              class="inline-flex items-center gap-1 text-[10px] text-green-600 bg-green-50 border border-green-200 rounded-full px-2 py-0.5 font-normal shrink-0"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-green-400"></span>
              已索引
            </span>
            <span
              v-else
              class="inline-flex items-center gap-1 text-[10px] text-brandGray-400 bg-brandGray-50 border border-brandAccent/15 rounded-full px-2 py-0.5 font-normal shrink-0"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-brandGray-300"></span>
              待索引
            </span>
          </h2>
          <p v-if="content" class="text-[10px] text-brandGray-400 truncate">
            {{ content.path }}
            <span class="mx-1">·</span>
            {{ (content.size_bytes / 1024).toFixed(1) }} KB
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <span v-if="loading" class="text-xs text-brandGray-400 animate-pulse">加载中…</span>
        <button
          @click="emit('close')"
          class="text-xs text-brandGray-400 hover:text-brandGray-600 px-2.5 py-1 rounded-lg hover:bg-brandAccent/8 transition-all"
        >
          关闭
        </button>
      </div>
    </div>

    <!-- ═══ 加载骨架屏 ═══ -->
    <div
      v-if="loading"
      class="flex-1 overflow-y-auto px-6 md:px-10 py-6 space-y-4"
    >
      <div class="h-7 w-1/3 rounded-lg bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-full rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-5/6 rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-3/4 rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-full rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-2/3 rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-5/6 rounded bg-brandGray-100 animate-pulse"></div>
      <div class="h-4 w-4/5 rounded bg-brandGray-100 animate-pulse"></div>
    </div>

    <!-- ═══ 错误提示 ═══ -->
    <div
      v-else-if="!content"
      class="flex-1 flex items-center justify-center"
    >
      <div class="text-center">
        <svg class="w-10 h-10 mx-auto text-brandGray-300 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p class="text-sm text-brandGray-400">无法加载笔记内容</p>
      </div>
    </div>

    <!-- ═══ Markdown 渲染区 ═══ -->
    <div
      v-else
      class="flex-1 overflow-y-auto px-6 md:px-10 py-6 markdown-reader"
    >
      <VueMarkdownRender
        v-if="bodyContent"
        :source="bodyContent"
      />
      <div v-else class="text-center py-10 text-brandGray-400 text-sm italic">
        笔记内容为空
      </div>
    </div>
  </div>
</template>

<style>
/* ── Markdown 渲染样式 (全局 — scoped 会穿透不了 Teleport / vue-markdown-render) ── */
.markdown-reader {
  font-size: 15px;
  line-height: 1.75;
  color: #374151;
}
.markdown-reader > :first-child {
  margin-top: 0;
}

/* 标题 */
.markdown-reader h1 {
  font-size: 1.75em;
  font-weight: 700;
  margin: 1.2em 0 0.6em;
  padding-bottom: 0.3em;
  border-bottom: 1px solid #e5e7eb;
  color: #111827;
}
.markdown-reader h2 {
  font-size: 1.4em;
  font-weight: 700;
  margin: 1.1em 0 0.5em;
  padding-bottom: 0.2em;
  border-bottom: 1px solid #e5e7eb;
  color: #111827;
}
.markdown-reader h3 {
  font-size: 1.15em;
  font-weight: 600;
  margin: 0.9em 0 0.4em;
  color: #1f2937;
}
.markdown-reader h4,
.markdown-reader h5,
.markdown-reader h6 {
  font-weight: 600;
  margin: 0.7em 0 0.3em;
  color: #374151;
}

/* 段落 */
.markdown-reader p {
  margin: 0.6em 0;
}

/* 列表 */
.markdown-reader ul,
.markdown-reader ol {
  margin: 0.5em 0;
  padding-left: 1.8em;
}
.markdown-reader li {
  margin: 0.2em 0;
}
.markdown-reader li > ul,
.markdown-reader li > ol {
  margin: 0.1em 0;
}

/* 代码 */
.markdown-reader code {
  font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace;
  font-size: 0.88em;
  background: #f3f4f6;
  padding: 0.15em 0.4em;
  border-radius: 4px;
  color: #e11d48;
}
.markdown-reader pre {
  background: #1f2937;
  color: #f3f4f6;
  padding: 1em 1.2em;
  border-radius: 10px;
  overflow-x: auto;
  margin: 0.8em 0;
  font-size: 0.88em;
  line-height: 1.5;
}
.markdown-reader pre code {
  background: none;
  color: inherit;
  padding: 0;
  font-size: inherit;
  border-radius: 0;
}

/* 引用 */
.markdown-reader blockquote {
  margin: 0.6em 0;
  padding: 0.4em 1em;
  border-left: 3px solid #99afb5;
  background: #f9fafb;
  border-radius: 0 8px 8px 0;
  color: #6b7280;
}
.markdown-reader blockquote p {
  margin: 0.3em 0;
}

/* 链接 */
.markdown-reader a {
  color: #2563eb;
  text-decoration: none;
  border-bottom: 1px solid transparent;
  transition: border-color 0.15s;
}
.markdown-reader a:hover {
  border-bottom-color: #2563eb;
}

/* 表格 */
.markdown-reader table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.8em 0;
  font-size: 0.93em;
}
.markdown-reader th,
.markdown-reader td {
  border: 1px solid #d1d5db;
  padding: 0.45em 0.7em;
  text-align: left;
}
.markdown-reader th {
  background: #f3f4f6;
  font-weight: 600;
}
.markdown-reader tr:nth-child(even) {
  background: #f9fafb;
}

/* 分割线 */
.markdown-reader hr {
  border: none;
  border-top: 1px solid #e5e7eb;
  margin: 1.2em 0;
}

/* 图片 */
.markdown-reader img {
  max-width: 100%;
  border-radius: 8px;
  margin: 0.5em 0;
}

/* 任务列表 */
.markdown-reader input[type="checkbox"] {
  margin-right: 0.3em;
  accent-color: #2d3748;
}

/* ── 笔记内容区滚动条 ── */
.markdown-reader {
  scrollbar-gutter: stable;
}
.markdown-reader::-webkit-scrollbar {
  width: 5px;
}
.markdown-reader::-webkit-scrollbar-track {
  background: transparent;
}
.markdown-reader::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 999px;
}
.markdown-reader::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
