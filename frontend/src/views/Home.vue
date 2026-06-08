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

// ── 下拉菜单状态 ──
const openDropdownId = ref<string | null>(null);

function toggleDropdown(id: string) {
  openDropdownId.value = openDropdownId.value === id ? null : id;
}

function closeDropdown() {
  openDropdownId.value = null;
}

// ── 重命名对话框状态 ──
const renameDialogId = ref<string | null>(null);
const renameInput = ref("");

function openRename(id: string, currentTitle: string) {
  renameDialogId.value = id;
  renameInput.value = currentTitle;
  openDropdownId.value = null;
}

function confirmRename() {
  const id = renameDialogId.value;
  const name = renameInput.value.trim();
  if (id && name) {
    store.renameSession(id, name);
  }
  renameDialogId.value = null;
}

function cancelRename() {
  renameDialogId.value = null;
}

// ── 删除确认 ──
const deleteConfirmId = ref<string | null>(null);

function confirmDelete() {
  const id = deleteConfirmId.value;
  if (id) {
    store.deleteSession(id);
  }
  deleteConfirmId.value = null;
}

function cancelDelete() {
  deleteConfirmId.value = null;
}

// ── 点击外部关闭下拉 & 对话框 ──
function onSidebarClick(e: MouseEvent) {
  const target = e.target as HTMLElement;
  // 如果点击的不是下拉按钮区域，关闭下拉
  if (!target.closest('[data-dropdown-btn]') && !target.closest('[data-dropdown-menu]')) {
    openDropdownId.value = null;
  }
}

// ── 重命名输入框引用 (自动聚焦) ──
const renameInputRef = ref<HTMLInputElement | null>(null);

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
                <span class="relative">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                      d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                  </svg>
                  <svg v-if="s.pinned" class="absolute -top-1 -right-1.5 w-2.5 h-2.5 text-brandAccent" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M16 12V4h1a1 1 0 000-2H7a1 1 0 000 2h1v8l-2.28 2.28A1.5 1.5 0 007.5 16h9a1.5 1.5 0 001.28-2.28L16 12z"/>
                  </svg>
                </span>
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
          <!-- 占位，仅保留 flex 结构 -->
          <div class="px-4 pt-3 pb-2 shrink-0"></div>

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
          <div class="flex-1 overflow-y-auto min-h-0 px-3 pb-3 space-y-0.5 note-scroll-area" @click="onSidebarClick">
            <div
              v-for="s in store.sessionList"
              :key="s.id"
              @click="store.switchSession(s.id)"
              :class="{
                'bg-brandAccent/10 border-brandAccent/25': store.currentSessionId === s.id,
                'border-transparent hover:bg-brandAccent/6': store.currentSessionId !== s.id,
              }"
              class="group flex items-center gap-2 px-2.5 py-2.5 rounded-lg border cursor-pointer transition-all relative"
            >
              <svg class="w-4 h-4 shrink-0 text-brandGray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
              <div class="flex-1 min-w-0">
                <p class="text-xs text-brandGray-700 truncate font-medium flex items-center gap-1">
                  <svg v-if="s.pinned" class="w-3 h-3 shrink-0 text-brandAccent" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M16 12V4h1a1 1 0 000-2H7a1 1 0 000 2h1v8l-2.28 2.28A1.5 1.5 0 007.5 16h9a1.5 1.5 0 001.28-2.28L16 12z"/>
                  </svg>
                  {{ s.title }}
                </p>
                <p class="text-[10px] text-brandGray-400">{{ formatTime(s.updatedAt) }} · {{ s.messages.length }} 条</p>
              </div>

              <!-- ⋮ 省略号按钮 -->
              <button
                data-dropdown-btn
                @click.stop="toggleDropdown(s.id)"
                class="shrink-0 w-7 h-7 flex items-center justify-center rounded-lg text-brandGray-400
                       opacity-0 group-hover:opacity-100 hover:bg-brandGray-100 hover:text-brandGray-600
                       transition-all"
                title="更多操作"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M12 5v.01M12 12v.01M12 19v.01" />
                </svg>
              </button>

              <!-- 下拉菜单 -->
              <div
                v-if="openDropdownId === s.id"
                data-dropdown-menu
                class="absolute right-2 top-full mt-1 z-50 w-40 bg-white rounded-xl shadow-lg
                       border border-brandAccent/15 py-1 overflow-hidden animate-fade-in"
                @click.stop
              >
                <button
                  @click="openRename(s.id, s.title)"
                  class="w-full flex items-center gap-2.5 px-3 py-2 text-xs text-brandGray-600
                         hover:bg-brandAccent/8 hover:text-brandGray-800 transition-all text-left"
                >
                  <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  重命名
                </button>
                <button
                  @click="store.togglePin(s.id); closeDropdown()"
                  class="w-full flex items-center gap-2.5 px-3 py-2 text-xs text-brandGray-600
                         hover:bg-brandAccent/8 hover:text-brandGray-800 transition-all text-left"
                >
                  <svg class="w-3.5 h-3.5 shrink-0" :class="s.pinned ? 'text-brandAccent' : ''" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M16 12V4h1a1 1 0 000-2H7a1 1 0 000 2h1v8l-2.28 2.28A1.5 1.5 0 007.5 16h9a1.5 1.5 0 001.28-2.28L16 12z"/>
                  </svg>
                  {{ s.pinned ? '取消固定' : '固定到顶部' }}
                </button>
                <div class="border-t border-brandAccent/10 my-1"></div>
                <button
                  @click="deleteConfirmId = s.id; openDropdownId = null"
                  class="w-full flex items-center gap-2.5 px-3 py-2 text-xs text-red-500
                         hover:bg-red-50 transition-all text-left"
                >
                  <svg class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                  删除会话
                </button>
              </div>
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

    <!-- ══════════════════════════════════════════════ -->
    <!--  重命名对话框（Teleport 到 body）              -->
    <!-- ══════════════════════════════════════════════ -->
    <Teleport to="body">
      <div
        v-if="renameDialogId"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/20 backdrop-blur-sm"
        @click.self="cancelRename"
      >
        <div
          class="w-full max-w-sm mx-4 bg-white rounded-2xl shadow-xl border border-brandAccent/15 overflow-hidden"
        >
          <div class="flex items-center gap-2.5 px-6 pt-5 pb-2">
            <div class="w-8 h-8 rounded-xl flex items-center justify-center bg-brandGray-100 text-brandGray-500">
              <svg class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
              </svg>
            </div>
            <h2 class="text-sm font-semibold text-brandGray-700">重命名对话</h2>
          </div>
          <div class="px-6 py-3">
            <input
              v-model="renameInput"
              type="text"
              class="w-full px-3 py-2 text-sm text-brandGray-700 border border-brandAccent/20 rounded-xl
                     outline-none focus:border-brandAccent focus:ring-1 focus:ring-brandAccent/20 transition-all"
              placeholder="输入新名称"
              @keydown.enter="confirmRename"
              @keydown.esc="cancelRename"
              ref="renameInputRef"
            />
          </div>
          <div class="flex items-center justify-end gap-2 px-6 pb-5 pt-2">
            <button
              @click="cancelRename"
              class="px-4 py-2 text-xs font-medium text-brandGray-500 border border-brandAccent/20
                     rounded-xl hover:border-brandAccent/40 hover:text-brandGray-700 transition-all"
            >
              取消
            </button>
            <button
              @click="confirmRename"
              class="px-4 py-2 text-xs font-medium text-white bg-brandGray-700 hover:bg-brandGray-800
                     rounded-xl transition-all"
            >
              确定
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- ══════════════════════════════════════════════ -->
    <!--  删除确认对话框（Teleport 到 body）            -->
    <!-- ══════════════════════════════════════════════ -->
    <Teleport to="body">
      <div
        v-if="deleteConfirmId"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/20 backdrop-blur-sm"
        @click.self="cancelDelete"
      >
        <div
          class="w-full max-w-sm mx-4 bg-white rounded-2xl shadow-xl border border-brandAccent/15 overflow-hidden"
        >
          <div class="flex items-center gap-2.5 px-6 pt-5 pb-2">
            <div class="w-8 h-8 rounded-xl flex items-center justify-center bg-red-50 text-red-500">
              <svg class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4.5c-.77-.833-2.694-.833-3.464 0L3.34 16.5c-.77.833.192 2.5 1.732 2.5z" />
              </svg>
            </div>
            <h2 class="text-sm font-semibold text-brandGray-700">删除对话</h2>
          </div>
          <div class="px-6 py-3">
            <p class="text-xs text-brandGray-500 leading-relaxed">确定要删除此对话吗？删除后无法恢复。</p>
          </div>
          <div class="flex items-center justify-end gap-2 px-6 pb-5 pt-2">
            <button
              @click="cancelDelete"
              class="px-4 py-2 text-xs font-medium text-brandGray-500 border border-brandAccent/20
                     rounded-xl hover:border-brandAccent/40 hover:text-brandGray-700 transition-all"
            >
              取消
            </button>
            <button
              @click="confirmDelete"
              class="px-4 py-2 text-xs font-medium text-white bg-red-500 hover:bg-red-600 rounded-xl transition-all"
            >
              删除
            </button>
          </div>
        </div>
      </div>
    </Teleport>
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

/* ── 下拉菜单淡入动画 ── */
.animate-fade-in {
  animation: fadeIn 0.15s ease-out;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}
</style>
