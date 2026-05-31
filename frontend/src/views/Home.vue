<script setup lang="ts">
import { ref, onMounted } from "vue";
import SearchBar from "../components/SearchBar.vue";
import ChatPanel from "../components/ChatPanel.vue";
import { useChatStore } from "../stores/chat";
import { fetchNotes, triggerIndex, type NoteInfo, type IndexResponse } from "../api";

const store = useChatStore();

// ── 折叠状态 ──
const sidebarCollapsed = ref(false);
function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
}

// ── 左侧 Tab ──
const activeTab = ref<"notes" | "sessions">("notes");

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

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso);
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${pad(d.getMonth() + 1)}/${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  } catch {
    return "";
  }
}

onMounted(loadNotes);
</script>

<template>
  <div class="flex w-full h-[calc(100vh-56px)]">
    <!-- ═══ 左侧栏 — 可折叠 (w-72 ↔ w-14) ═══ -->
    <aside
      :class="sidebarCollapsed ? 'w-14' : 'w-72'"
      class="relative shrink-0 bg-brandBg/80 border-r border-brandAccent/15
             flex flex-col overflow-hidden transition-all duration-300 ease-in-out"
    >
      <!-- 折叠状态: 仅图标 -->
      <div
        v-if="sidebarCollapsed"
        class="flex flex-col items-center gap-3 pt-4 px-1"
      >
        <!-- 📁 笔记 -->
        <button
          @click="activeTab = 'notes'"
          :class="activeTab === 'notes' ? 'bg-brandAccent/15 text-brandAccent' : 'text-brandGray-400 hover:text-brandGray-600'"
          class="w-9 h-9 rounded-xl flex items-center justify-center text-sm transition-all"
          title="笔记列表"
        >
          📁
        </button>
        <!-- 💬 历史 -->
        <button
          @click="activeTab = 'sessions'"
          :class="activeTab === 'sessions' ? 'bg-brandAccent/15 text-brandAccent' : 'text-brandGray-400 hover:text-brandGray-600'"
          class="w-9 h-9 rounded-xl flex items-center justify-center text-sm transition-all"
          title="历史对话"
        >
          💬
        </button>
        <!-- 刷新 (笔记 tab 下) / 新建 (会话 tab 下) -->
        <button
          v-if="activeTab === 'notes'"
          @click="handleRefreshIndex"
          :disabled="indexing"
          class="w-9 h-9 rounded-xl flex items-center justify-center text-brandGray-400 hover:text-brandGray-600 transition-all disabled:opacity-40"
          title="刷新索引"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': indexing }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        </button>
        <button
          v-else
          @click="store.createNewSession()"
          class="w-9 h-9 rounded-xl flex items-center justify-center text-brandGray-400 hover:text-brandGray-600 transition-all"
          title="新建对话"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
        </button>
      </div>

      <!-- ═══ 展开状态: 全部内容 ═══ -->
      <div v-else class="flex flex-col h-full">
        <!-- Tab 切换 -->
        <div class="flex border-b border-brandAccent/10 px-3 pt-2">
          <button
            @click="activeTab = 'notes'"
            :class="activeTab === 'notes'
              ? 'text-brandGray-700 border-b-2 border-brandGray-700'
              : 'text-brandGray-400 hover:text-brandGray-600 border-b-2 border-transparent'"
            class="flex-1 text-xs font-medium py-2.5 transition-all"
          >
            📁 笔记列表
          </button>
          <button
            @click="activeTab = 'sessions'"
            :class="activeTab === 'sessions'
              ? 'text-brandGray-700 border-b-2 border-brandGray-700'
              : 'text-brandGray-400 hover:text-brandGray-600 border-b-2 border-transparent'"
            class="flex-1 text-xs font-medium py-2.5 transition-all"
          >
            💬 历史对话
          </button>
        </div>

        <!-- Tab: 笔记列表 -->
        <template v-if="activeTab === 'notes'">
          <div class="px-3 pt-3 pb-2 space-y-2">
            <button
              @click="handleRefreshIndex"
              :disabled="indexing"
              class="flex items-center justify-center gap-1 text-xs text-brandGray-400 hover:text-brandGray-700
                     w-full px-2 py-1 rounded-lg hover:bg-brandAccent/8 transition-all disabled:opacity-40"
            >
              <svg class="w-3.5 h-3.5" :class="{ 'animate-spin': indexing }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              {{ indexing ? "索引中…" : "刷新索引" }}
            </button>
            <SearchBar />
            <div
              v-if="indexMessage"
              class="text-xs text-brandGray-400 bg-brandGray-50 rounded-lg px-3 py-1.5 animate-fade-in"
            >
              {{ indexMessage }}
            </div>
          </div>
          <div class="flex-1 overflow-y-auto px-3 pb-3">
            <div v-if="loadingNotes" class="flex items-center justify-center gap-2 text-xs text-brandGray-400 py-4">
              <span class="w-3 h-3 rounded-full border-2 border-brandAccent/30 border-t-transparent animate-spin"></span>
              加载中…
            </div>
            <div v-else-if="notes.length === 0" class="text-center py-10">
              <svg class="w-8 h-8 mx-auto text-brandGray-300 mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
              </svg>
              <p class="text-xs text-brandGray-400">暂无笔记</p>
              <p class="text-[10px] text-brandGray-300 mt-1">放入 .md 到 data/markdown/</p>
            </div>
            <ul v-else class="space-y-0.5">
              <li
                v-for="note in notes"
                :key="note.path"
                class="group flex items-center gap-2 px-2.5 py-2 rounded-lg text-sm hover:bg-brandAccent/6 transition-colors cursor-default"
              >
                <svg class="w-4 h-4 shrink-0 text-brandGray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <div class="flex-1 min-w-0">
                  <p class="text-xs text-brandGray-700 truncate font-medium">{{ note.title || note.path }}</p>
                  <p class="text-[10px] text-brandGray-400 truncate">{{ note.path }}</p>
                </div>
                <span class="text-[10px] text-brandGray-400 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                  {{ formatSize(note.size_bytes) }}
                </span>
              </li>
            </ul>
          </div>
        </template>

        <!-- Tab: 历史对话 -->
        <template v-if="activeTab === 'sessions'">
          <div class="px-3 pt-3 pb-2">
            <button
              @click="store.createNewSession()"
              class="w-full flex items-center justify-center gap-1.5 text-xs font-medium text-white
                     bg-brandGray-700 hover:bg-brandGray-800 rounded-lg px-3 py-2 transition-all"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
              </svg>
              新建对话
            </button>
          </div>
          <div class="flex-1 overflow-y-auto px-3 pb-3 space-y-0.5">
            <div
              v-for="s in store.sessionList"
              :key="s.id"
              @click="store.switchSession(s.id)"
              :class="{
                'bg-brandAccent/10 border-brandAccent/25': store.currentSessionId === s.id,
                'border-transparent hover:bg-brandAccent/6': store.currentSessionId !== s.id,
              }"
              class="group flex items-center gap-2 px-2.5 py-2.5 rounded-lg border cursor-pointer transition-all"
            >
              <svg class="w-4 h-4 shrink-0 text-brandGray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
              <div class="flex-1 min-w-0">
                <p class="text-xs text-brandGray-700 truncate font-medium">{{ s.title }}</p>
                <p class="text-[10px] text-brandGray-400">{{ formatTime(s.createdAt) }} · {{ s.messages.length }} 条</p>
              </div>
              <button
                @click.stop="store.deleteSession(s.id)"
                class="shrink-0 p-1 rounded text-brandGray-400 opacity-0 group-hover:opacity-100
                       hover:text-red-400 hover:bg-red-50 transition-all"
                title="删除会话"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
            <div v-if="store.sessionList.length === 0" class="text-center py-10">
              <p class="text-xs text-brandGray-400">暂无历史对话</p>
              <p class="text-[10px] text-brandGray-300 mt-1">发送一条消息开始对话</p>
            </div>
          </div>
        </template>
      </div>

      <!-- ═══ 折叠/展开 切换按钮 (固定在底部) ═══ -->
      <div class="mt-auto border-t border-brandAccent/10">
        <button
          @click="toggleSidebar"
          class="w-full flex items-center justify-center gap-2 py-2.5
                 text-xs text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/6
                 transition-all cursor-pointer"
          :title="sidebarCollapsed ? '展开侧栏' : '折叠侧栏'"
        >
          <svg
            class="w-3.5 h-3.5 transition-transform duration-300"
            :class="{ 'rotate-180': sidebarCollapsed }"
            fill="none" stroke="currentColor" viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M15 19l-7-7 7-7" />
          </svg>
          <span v-if="!sidebarCollapsed" class="text-[10px]">折叠侧栏</span>
          <span v-if="sidebarCollapsed" class="text-[10px]">展开</span>
        </button>
      </div>
    </aside>

    <!-- ═══ 右侧 — flex-1 w-full 撑满剩余空间 ═══ -->
    <main class="flex-1 w-full min-w-0 flex flex-col bg-brandBg/40">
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
