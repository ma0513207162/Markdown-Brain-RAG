<script setup lang="ts">
import { ref, onMounted } from "vue";
import ChatPanel from "../components/ChatPanel.vue";
import { useChatStore } from "../stores/chat";

const store = useChatStore();

// ── 折叠状态 ──
const sidebarCollapsed = ref(false);
function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
}

// ── 格式化 ──
function formatTime(iso: string): string {
  try {
    const d = new Date(iso);
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${pad(d.getMonth() + 1)}/${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  } catch {
    return "";
  }
}

onMounted(async () => {
  await store.loadFromBackend();
});
</script>

<template>
  <div class="flex w-full h-[calc(100vh-56px)]">
    <!-- ═══ 左侧栏 — 可折叠 (w-72 ↔ w-14) ═══ -->
    <aside
      :class="sidebarCollapsed ? 'w-14' : 'w-72'"
      class="relative shrink-0 bg-brandBg/80 border-r border-brandAccent/15
             flex flex-col overflow-hidden h-full transition-all duration-300 ease-in-out"
    >
      <!-- 内容区 -->
      <div class="flex-1 min-h-0 flex flex-col overflow-hidden">
        <!-- 折叠状态: 仅图标 -->
        <div
          v-if="sidebarCollapsed"
          class="flex flex-col items-center min-h-0 flex-1 pt-4 px-1 overflow-hidden"
        >
          <!-- 新建对话 -->
          <button
            @click="store.createNewSession()"
            class="w-9 h-9 rounded-xl flex items-center justify-center text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all shrink-0"
            title="新建对话"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
          </button>

          <!-- 会话图标列表（可滚动） -->
          <div class="flex-1 overflow-y-auto min-h-0 w-full px-1 py-2 space-y-1 collapsed-session-list mt-1">
            <div
              v-for="s in store.sessionList"
              :key="s.id"
              class="relative group/session"
            >
              <button
                @click="store.switchSession(s.id)"
                :class="{
                  'bg-brandAccent/15 text-brandAccent': store.currentSessionId === s.id,
                  'text-brandGray-400 hover:text-brandGray-600': store.currentSessionId !== s.id,
                }"
                class="w-9 h-9 rounded-xl flex items-center justify-center hover:bg-brandAccent/8 transition-all text-sm mx-auto"
                :title="s.title"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <!-- hover 悬浮弹出标题 -->
              <div
                class="absolute left-[calc(100%+4px)] top-0 hidden group-hover/session:block hover:block z-50 pointer-events-none"
              >
                <div
                  class="bg-white rounded-lg shadow-lg border border-brandAccent/15 px-3 py-1.5 whitespace-nowrap text-xs text-brandGray-700"
                >
                  {{ s.title }}
                </div>
              </div>
            </div>
            <div
              v-if="store.sessionList.length === 0"
              class="w-9 h-9 mx-auto flex items-center justify-center text-brandGray-300"
              title="暂无对话"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
            </div>
          </div>
        </div>

        <!-- ═══ 展开状态 ═══ -->
        <div v-else class="flex flex-col min-h-0 flex-1 overflow-hidden">
          <!-- 标题区 -->
          <div class="px-4 pt-3 pb-2 shrink-0 flex items-center gap-2">
            <svg class="w-4 h-4 text-brandGray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
            <span class="text-xs font-medium text-brandGray-500">历史对话</span>
          </div>

          <!-- 新建对话按钮 -->
          <div class="px-3 pb-2 shrink-0">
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

          <!-- 会话列表（可滚动） -->
          <div class="flex-1 overflow-y-auto min-h-0 px-3 pb-3 space-y-0.5 note-scroll-area">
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
                <p class="text-[10px] text-brandGray-400">{{ formatTime(s.updatedAt) }} · {{ s.messages.length }} 条</p>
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
        </div>
      </div>

      <!-- ═══ 折叠/展开 切换按钮 (固定底部，不随内容滚动) ═══ -->
      <div class="shrink-0 border-t border-brandAccent/10 bg-brandBg">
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
/* ── 会话列表强制纵向滚动 ── */
.note-scroll-area {
  overflow-y: auto !important;
}
.note-scroll-area::-webkit-scrollbar {
  width: 4px;
}
.note-scroll-area::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 999px;
}

/* ── 折叠状态会话图标列表滚动 ── */
.collapsed-session-list {
  overflow-y: auto !important;
}
.collapsed-session-list::-webkit-scrollbar {
  width: 3px;
}
.collapsed-session-list::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 999px;
}
</style>
