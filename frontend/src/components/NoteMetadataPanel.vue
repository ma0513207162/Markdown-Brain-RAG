<script setup lang="ts">
import { ref, watch } from "vue";
import { fetchNoteDetail, indexNote, deleteNote, type NoteInfo, type NoteDetail } from "../api";
import VueMarkdownRender from "vue-markdown-render";

const props = defineProps<{
  note: NoteInfo | null;
}>();

const emit = defineEmits<{
  close: [];
  deleted: [path: string];
  indexed: [path: string];
}>();

const loading = ref(false);
const detail = ref<NoteDetail | null>(null);
const indexing = ref(false);
const deleting = ref(false);
const activeTab = ref<"metadata" | "preview">("metadata");

watch(
  () => props.note,
  async (note) => {
    if (!note) {
      detail.value = null;
      return;
    }
    loading.value = true;
    activeTab.value = "metadata";
    try {
      detail.value = await fetchNoteDetail(note.path);
    } catch {
      detail.value = null;
    } finally {
      loading.value = false;
    }
  },
  { immediate: true },
);

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso);
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  } catch {
    return "";
  }
}

async function handleIndex() {
  if (!props.note || indexing.value) return;
  indexing.value = true;
  try {
    await indexNote(props.note.path);
    emit("indexed", props.note.path);
  } finally {
    indexing.value = false;
  }
}

async function handleDelete() {
  if (!props.note || deleting.value) return;
  if (!confirm(`确定删除「${detail.value?.title || props.note.title || props.note.path}」？`)) return;
  deleting.value = true;
  try {
    await deleteNote(props.note.path);
    emit("deleted", props.note.path);
  } finally {
    deleting.value = false;
  }
}

function getFrontmatterEntries(): { key: string; value: string }[] {
  if (!detail.value?.frontmatter) return [];
  return Object.entries(detail.value.frontmatter)
    .filter(([k]) => k !== "title" && k !== "tags")
    .map(([key, value]) => ({
      key,
      value: typeof value === "object" ? JSON.stringify(value) : String(value),
    }));
}
</script>

<template>
  <!-- 侧边面板 -->
  <div
    class="w-96 shrink-0 border-l border-brandAccent/15 bg-white/90 backdrop-blur-sm
           flex flex-col overflow-hidden animate-fade-in"
  >
    <!-- 头部 -->
    <div
      class="flex items-center justify-between px-5 py-3.5 border-b border-brandAccent/10 shrink-0"
    >
      <div class="min-w-0 flex-1">
        <h3 class="text-sm font-semibold text-brandGray-700 truncate">
          {{ detail?.title || note?.title || "笔记详情" }}
        </h3>
        <p class="text-[11px] text-brandGray-400 truncate mt-0.5">
          {{ note?.path }}
        </p>
      </div>
      <button
        @click="emit('close')"
        class="ml-2 p-1.5 rounded-lg text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all shrink-0"
        title="关闭"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="flex-1 flex items-center justify-center">
      <div class="flex items-center gap-2 text-xs text-brandGray-400">
        <span class="w-4 h-4 rounded-full border-2 border-brandAccent/30 border-t-transparent animate-spin"></span>
        加载中…
      </div>
    </div>

    <!-- 内容区 -->
    <template v-else-if="detail">
      <!-- Tab 切换 -->
      <div class="flex border-b border-brandAccent/10 shrink-0">
        <button
          @click="activeTab = 'metadata'"
          class="flex-1 py-2.5 text-xs font-medium transition-all relative"
          :class="activeTab === 'metadata'
            ? 'text-brandAccent'
            : 'text-brandGray-400 hover:text-brandGray-600'"
        >
          元数据
          <div
            v-if="activeTab === 'metadata'"
            class="absolute bottom-0 left-1/4 right-1/4 h-0.5 bg-brandAccent rounded-full"
          ></div>
        </button>
        <button
          @click="activeTab = 'preview'"
          class="flex-1 py-2.5 text-xs font-medium transition-all relative"
          :class="activeTab === 'preview'
            ? 'text-brandAccent'
            : 'text-brandGray-400 hover:text-brandGray-600'"
        >
          内容预览
          <div
            v-if="activeTab === 'preview'"
            class="absolute bottom-0 left-1/4 right-1/4 h-0.5 bg-brandAccent rounded-full"
          ></div>
        </button>
      </div>

      <!-- ═══ 元数据 Tab ═══ -->
      <div v-if="activeTab === 'metadata'" class="flex-1 overflow-y-auto px-5 py-4 space-y-4">
        <!-- 基本信息 -->
        <section>
          <h4 class="text-[10px] font-semibold uppercase tracking-wider text-brandGray-400 mb-2.5">基本信息</h4>
          <div class="bg-brandGray-50 rounded-xl px-4 py-3 space-y-2.5 text-xs">
            <div class="flex items-center justify-between">
              <span class="text-brandGray-400">大小</span>
              <span class="text-brandGray-600 font-medium">{{ formatSize(detail.size_bytes) }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-brandGray-400">字符数</span>
              <span class="text-brandGray-600 font-medium">{{ detail.char_count.toLocaleString() }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-brandGray-400">行数</span>
              <span class="text-brandGray-600 font-medium">{{ detail.line_count.toLocaleString() }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-brandGray-400">修改时间</span>
              <span class="text-brandGray-600 font-medium">{{ formatTime(detail.last_modified) }}</span>
            </div>
          </div>
        </section>

        <!-- 索引状态 -->
        <section>
          <h4 class="text-[10px] font-semibold uppercase tracking-wider text-brandGray-400 mb-2.5">索引状态</h4>
          <div class="bg-brandGray-50 rounded-xl px-4 py-3 space-y-2.5 text-xs">
            <div class="flex items-center justify-between">
              <span class="text-brandGray-400">状态</span>
              <span
                class="inline-flex items-center gap-1.5 font-medium"
                :class="detail.indexed ? 'text-emerald-600' : 'text-brandGray-400'"
              >
                <span class="w-2 h-2 rounded-full" :class="detail.indexed ? 'bg-emerald-400' : 'bg-brandGray-300'"></span>
                {{ detail.indexed ? '已向量化' : '未索引' }}
              </span>
            </div>
            <div v-if="detail.indexed" class="flex items-center justify-between">
              <span class="text-brandGray-400">索引分块</span>
              <span class="text-brandGray-600 font-medium">{{ detail.chunk_count }} 个片段</span>
            </div>
            <button
              v-if="!detail.indexed"
              @click="handleIndex"
              :disabled="indexing"
              class="w-full mt-1 flex items-center justify-center gap-1.5 text-xs font-medium text-white
                     bg-brandGray-700 hover:bg-brandGray-800 px-3 py-2 rounded-lg transition-all disabled:opacity-40"
            >
              <svg v-if="!indexing" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              <span v-else class="block w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin"></span>
              {{ indexing ? "索引中…" : "索引此笔记" }}
            </button>
          </div>
        </section>

        <!-- 标签 -->
        <section v-if="detail.tags.length > 0">
          <h4 class="text-[10px] font-semibold uppercase tracking-wider text-brandGray-400 mb-2.5">标签</h4>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="tag in detail.tags"
              :key="tag"
              class="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-medium
                     bg-brandAccent/10 text-brandGray-600 border border-brandAccent/15"
            >
              {{ tag }}
            </span>
          </div>
        </section>

        <!-- Frontmatter 其他字段 -->
        <section v-if="getFrontmatterEntries().length > 0">
          <h4 class="text-[10px] font-semibold uppercase tracking-wider text-brandGray-400 mb-2.5">Frontmatter</h4>
          <div class="bg-brandGray-50 rounded-xl px-4 py-3 space-y-2 text-xs">
            <div
              v-for="entry in getFrontmatterEntries()"
              :key="entry.key"
              class="flex items-start gap-2"
            >
              <span class="text-brandGray-400 shrink-0 min-w-[60px] font-mono">{{ entry.key }}</span>
              <span class="text-brandGray-600 break-all">{{ entry.value }}</span>
            </div>
          </div>
        </section>

        <!-- 操作 -->
        <section>
          <h4 class="text-[10px] font-semibold uppercase tracking-wider text-brandGray-400 mb-2.5">操作</h4>
          <button
            @click="handleDelete"
            :disabled="deleting"
            class="w-full flex items-center justify-center gap-1.5 text-xs font-medium text-red-500
                   bg-red-50 hover:bg-red-100 border border-red-200 px-3 py-2 rounded-lg transition-all disabled:opacity-40"
          >
            <svg v-if="!deleting" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
            <span v-else class="block w-3.5 h-3.5 rounded-full border-2 border-red-400 border-t-transparent animate-spin"></span>
            {{ deleting ? "删除中…" : "删除此笔记" }}
          </button>
        </section>
      </div>

      <!-- ═══ 内容预览 Tab ═══ -->
      <div v-else class="flex-1 overflow-y-auto px-5 py-4">
        <div class="prose prose-sm max-w-none prose-headings:text-brandGray-700 prose-p:text-brandGray-600">
          <VueMarkdownRender
            v-if="detail.content"
            :source="detail.content.slice(0, 3000) + (detail.content.length > 3000 ? '\n\n*…内容较长，仅显示前 3000 个字符*' : '')"
          />
          <p v-else class="text-xs text-brandGray-400 italic text-center py-8">笔记内容为空</p>
        </div>
      </div>
    </template>

    <!-- 空状态 -->
    <div v-else class="flex-1 flex items-center justify-center">
      <div class="text-center select-none px-6">
        <svg class="w-10 h-10 mx-auto text-brandGray-300 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
            d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p class="text-xs text-brandGray-400">无法加载笔记详情</p>
      </div>
    </div>
  </div>
</template>
