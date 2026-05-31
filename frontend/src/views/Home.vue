<script setup lang="ts">
import { ref, onMounted } from "vue";
import SearchBar from "../components/SearchBar.vue";
import ChatPanel from "../components/ChatPanel.vue";
import { fetchNotes, triggerIndex, type NoteInfo, type IndexResponse } from "../api";

// ── 笔记列表 ──
const notes = ref<NoteInfo[]>([]);
const loadingNotes = ref(false);
const indexing = ref(false);
const indexMessage = ref("");

async function loadNotes() {
  loadingNotes.value = true;
  try {
    notes.value = await fetchNotes();
  } catch {
    notes.value = [];
  } finally {
    loadingNotes.value = false;
  }
}

async function handleRefreshIndex() {
  indexing.value = true;
  indexMessage.value = "索引中…";
  try {
    const res: IndexResponse = await triggerIndex();
    indexMessage.value = res.message;
    await loadNotes();
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    indexMessage.value = `❌ ${msg}`;
  } finally {
    indexing.value = false;
    setTimeout(() => { indexMessage.value = ""; }, 3000);
  }
}

// ── 格式化文件大小 ──
function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

onMounted(loadNotes);
</script>

<template>
  <div class="flex h-[calc(100vh-56px)]">
    <!-- ═══ 左侧栏 (30%) ═══ -->
    <aside
      class="w-[30%] min-w-[260px] max-w-[360px] bg-gray-50/80 border-r border-gray-200/60
             flex flex-col overflow-hidden"
    >
      <!-- 头部区域 -->
      <div class="px-4 pt-4 pb-2 space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="text-xs font-semibold text-gray-500 uppercase tracking-wider">知识库</h2>
          <button
            @click="handleRefreshIndex"
            :disabled="indexing"
            class="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-800
                   px-2 py-1 rounded-lg hover:bg-gray-200/60 transition-all disabled:opacity-40"
          >
            <svg
              class="w-3.5 h-3.5"
              :class="{ 'animate-spin': indexing }"
              fill="none" stroke="currentColor" viewBox="0 0 24 24"
            >
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {{ indexing ? "索引中…" : "刷新索引" }}
          </button>
        </div>

        <!-- 搜索 -->
        <SearchBar />

        <!-- 索引状态提示 -->
        <div
          v-if="indexMessage"
          class="text-xs text-gray-500 bg-gray-100 rounded-lg px-3 py-1.5 animate-fade-in"
        >
          {{ indexMessage }}
        </div>
      </div>

      <!-- 文档树列表 -->
      <div class="flex-1 overflow-y-auto px-4 pb-4">
        <!-- 加载中 -->
        <div v-if="loadingNotes" class="flex items-center gap-2 text-xs text-gray-400 py-3">
          <span class="w-3 h-3 rounded-full border-2 border-gray-300 border-t-transparent animate-spin"></span>
          加载中…
        </div>

        <!-- 空状态 -->
        <div v-else-if="notes.length === 0" class="text-center py-8">
          <svg class="w-8 h-8 mx-auto text-gray-300 mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
              d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
          </svg>
          <p class="text-xs text-gray-400">暂无笔记</p>
          <p class="text-[10px] text-gray-300 mt-1">放入 .md 文件到 data/markdown/</p>
        </div>

        <!-- 文件列表 -->
        <ul v-else class="space-y-0.5">
          <li
            v-for="note in notes"
            :key="note.path"
            class="group flex items-center gap-2 px-2.5 py-2 rounded-lg text-sm
                   hover:bg-gray-100/80 transition-colors cursor-default"
          >
            <!-- 文件图标 -->
            <svg class="w-4 h-4 shrink-0 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <!-- 文件名 -->
            <div class="flex-1 min-w-0">
              <p class="text-xs text-gray-700 truncate font-medium">{{ note.title || note.path }}</p>
              <p class="text-[10px] text-gray-400 truncate">{{ note.path }}</p>
            </div>
            <!-- 大小 -->
            <span class="text-[10px] text-gray-400 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
              {{ formatSize(note.size_bytes) }}
            </span>
          </li>
        </ul>
      </div>
    </aside>

    <!-- ═══ 右侧栏 (70%) ═══ -->
    <main class="flex-1 flex flex-col bg-gray-50/40 p-4">
      <ChatPanel />
    </main>
  </div>
</template>

<style scoped>
@keyframes fade-in {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}
.animate-fade-in {
  animation: fade-in 0.2s ease-out;
}
</style>
