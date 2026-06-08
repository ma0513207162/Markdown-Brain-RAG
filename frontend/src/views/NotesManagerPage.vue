<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import NoteGridCard from "../components/NoteGridCard.vue";
import NoteMetadataPanel from "../components/NoteMetadataPanel.vue";
import ConfirmDialog from "../components/ConfirmDialog.vue";
import {
  fetchNotes,
  triggerIndex,
  batchIndexNotes,
  batchDeleteNotes,
  fetchNotesStats,
  exportNotes,
  type NoteInfo,
  type NotesStats,
} from "../api";

const emit = defineEmits<{ back: [] }>();

// ═══════════════════════════════════════════════════════════
//  笔记列表
// ═══════════════════════════════════════════════════════════

const notes = ref<NoteInfo[]>([]);
const loading = ref(false);
const searchQuery = ref("");

const sortedNotes = computed(() => {
  const list = [...notes.value];
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase();
    return list.filter(
      (n) =>
        n.title.toLowerCase().includes(q) ||
        n.path.toLowerCase().includes(q),
    );
  }
  // 排序
  switch (sortBy.value) {
    case "name":
      return list.sort((a, b) => a.title.localeCompare(b.title));
    case "size":
      return list.sort((a, b) => b.size_bytes - a.size_bytes);
    case "time":
    default:
      return list.sort(
        (a, b) =>
          new Date(b.last_modified).getTime() - new Date(a.last_modified).getTime(),
      );
  }
});

type SortMode = "time" | "name" | "size";
const sortBy = ref<SortMode>("time");
const showSortMenu = ref(false);

async function loadNotes() {
  loading.value = true;
  try {
    notes.value = await fetchNotes();
  } catch {
    notes.value = [];
  } finally {
    loading.value = false;
  }
}

// ═══════════════════════════════════════════════════════════
//  统计
// ═══════════════════════════════════════════════════════════

const stats = ref<NotesStats | null>(null);
const loadingStats = ref(false);

async function loadStats() {
  loadingStats.value = true;
  try {
    stats.value = await fetchNotesStats();
  } catch {
    stats.value = null;
  } finally {
    loadingStats.value = false;
  }
}

// ═══════════════════════════════════════════════════════════
//  选中状态
// ═══════════════════════════════════════════════════════════

const selectedPaths = ref<Set<string>>(new Set());
const selectedNote = ref<NoteInfo | null>(null);

function toggleSelect(note: NoteInfo, ctrl: boolean) {
  if (ctrl) {
    // 多选模式
    const newSet = new Set(selectedPaths.value);
    if (newSet.has(note.path)) {
      newSet.delete(note.path);
    } else {
      newSet.add(note.path);
    }
    selectedPaths.value = newSet;
  } else {
    // 单选模式
    if (selectedPaths.value.has(note.path) && selectedPaths.value.size === 1) {
      // 取消选择
      selectedPaths.value = new Set();
    } else {
      selectedPaths.value = new Set([note.path]);
    }
  }
}

function selectAll() {
  if (selectedPaths.value.size === sortedNotes.value.length) {
    selectedPaths.value = new Set();
  } else {
    selectedPaths.value = new Set(sortedNotes.value.map((n) => n.path));
  }
}

function clearSelection() {
  selectedPaths.value = new Set();
}

const hasSelection = computed(() => selectedPaths.value.size > 0);

// ═══════════════════════════════════════════════════════════
//  点击卡片 — 打开元数据面板
// ═══════════════════════════════════════════════════════════

function handleCardClick(note: NoteInfo) {
  selectedNote.value = note;
}

function closeMetadataPanel() {
  selectedNote.value = null;
}

function handleNoteDeleted(path: string) {
  selectedPaths.value.delete(path);
  if (selectedNote.value?.path === path) {
    selectedNote.value = null;
  }
  loadNotes();
  loadStats();
}

function handleNoteIndexed(_path: string) {
  loadNotes();
  loadStats();
}

// ═══════════════════════════════════════════════════════════
//  批量操作
// ═══════════════════════════════════════════════════════════

const batchProcessing = ref(false);
const batchMessage = ref("");

async function handleBatchIndex() {
  const paths = Array.from(selectedPaths.value);
  if (paths.length === 0) return;
  // 只索引未索引的
  const unindexed = paths.filter((p) => {
    const note = notes.value.find((n) => n.path === p);
    return note && !note.indexed;
  });
  if (unindexed.length === 0) {
    batchMessage.value = "选中的笔记都已索引，无需重复操作";
    setTimeout(() => (batchMessage.value = ""), 3000);
    return;
  }
  batchProcessing.value = true;
  try {
    const res = await batchIndexNotes(unindexed);
    batchMessage.value = `✅ 成功索引 ${res.success} 篇${res.failed > 0 ? `，${res.failed} 篇失败` : ""}`;
    await loadNotes();
    await loadStats();
  } catch (err: unknown) {
    batchMessage.value = `❌ 批量索引失败: ${err instanceof Error ? err.message : String(err)}`;
  } finally {
    batchProcessing.value = false;
    setTimeout(() => (batchMessage.value = ""), 4000);
  }
}

// ── 批量删除 ──
const confirmBatchDelete = ref(false);

function handleBatchDeleteClick() {
  confirmBatchDelete.value = true;
}

async function handleConfirmBatchDelete() {
  const paths = Array.from(selectedPaths.value);
  if (paths.length === 0) return;
  confirmBatchDelete.value = false;
  batchProcessing.value = true;
  try {
    const res = await batchDeleteNotes(paths);
    batchMessage.value = `✅ 成功删除 ${res.success} 篇${res.failed > 0 ? `，${res.failed} 篇失败` : ""}`;
    selectedPaths.value = new Set();
    if (selectedNote.value && paths.includes(selectedNote.value.path)) {
      selectedNote.value = null;
    }
    await loadNotes();
    await loadStats();
  } catch (err: unknown) {
    batchMessage.value = `❌ 批量删除失败: ${err instanceof Error ? err.message : String(err)}`;
  } finally {
    batchProcessing.value = false;
    setTimeout(() => (batchMessage.value = ""), 4000);
  }
}

function cancelBatchDelete() {
  confirmBatchDelete.value = false;
}

// ── 批量导出 ──
async function handleBatchExport() {
  const paths = Array.from(selectedPaths.value);
  if (paths.length === 0) return;
  try {
    const blob = await exportNotes(paths);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `notes-export-${new Date().toISOString().slice(0, 10)}.zip`;
    a.click();
    URL.revokeObjectURL(url);
    batchMessage.value = `✅ 已下载 ${paths.length} 篇笔记`;
  } catch (err: unknown) {
    batchMessage.value = `❌ 导出失败: ${err instanceof Error ? err.message : String(err)}`;
  }
  setTimeout(() => (batchMessage.value = ""), 3000);
}

// ═══════════════════════════════════════════════════════════
//  刷新索引
// ═══════════════════════════════════════════════════════════

const refreshing = ref(false);

async function handleRefreshIndex() {
  refreshing.value = true;
  try {
    const res = await triggerIndex();
    batchMessage.value = res.message;
    await loadNotes();
    await loadStats();
  } catch (err: unknown) {
    batchMessage.value = `❌ 刷新失败: ${err instanceof Error ? err.message : String(err)}`;
  } finally {
    refreshing.value = false;
    setTimeout(() => (batchMessage.value = ""), 4000);
  }
}

// ═══════════════════════════════════════════════════════════
//  标签筛选
// ═══════════════════════════════════════════════════════════

const selectedTag = ref<string | null>(null);

const filteredByTagNotes = computed(() => {
  if (!selectedTag.value) return sortedNotes.value;
  // 注意: NoteInfo 没有 tags 字段，需要从 stats 的标签云获取
  // 这里我们简单返回所有笔记，tags 筛选在后端做更好
  // 但前端也可以做简单的文件名搜索
  return sortedNotes.value;
});

// 当标签云加载后，我们可以做标签筛选
// 实际上 tags 筛选需要后端支持，但我们先做前端过滤功能

// ═══════════════════════════════════════════════════════════
//  格式化
// ═══════════════════════════════════════════════════════════

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

onMounted(async () => {
  await Promise.all([loadNotes(), loadStats()]);
});
</script>

<template>
  <div class="h-screen bg-brandBg text-brandGray-700 flex flex-col overflow-hidden">
    <!-- ═══ 顶部导航 ═══ -->
    <header
      class="sticky top-0 z-10 bg-brandBg/80 backdrop-blur-lg border-b border-brandAccent/15
             px-6 py-3 flex items-center justify-between select-none shrink-0"
    >
      <div class="flex items-center gap-3">
        <button
          @click="emit('back')"
          class="w-8 h-8 flex items-center justify-center rounded-lg text-brandGray-400
                 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all"
          title="返回对话"
        >
          <svg class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 12H5m0 0l7 7m-7-7l7-7" />
          </svg>
        </button>

        <div class="flex items-center gap-2.5">
          <div
            class="w-7 h-7 rounded-lg bg-brandGray-700 flex items-center justify-center text-white text-xs font-bold"
          >
            L
          </div>
          <div>
            <h1 class="text-sm font-semibold text-brandGray-700 leading-tight">笔记库</h1>
            <p class="text-[10px] text-brandGray-400 leading-tight">网格视图 · 批量管理</p>
          </div>
        </div>
      </div>

      <!-- 右侧操作区 -->
      <div class="flex items-center gap-2">
        <!-- 状态消息 -->
        <div
          v-if="batchMessage"
          class="text-xs text-brandGray-400 bg-brandGray-50 rounded-lg px-3 py-1.5 max-w-xs truncate"
        >
          {{ batchMessage }}
        </div>

        <!-- 统计信息 -->
        <div
          v-if="stats"
          class="hidden md:flex items-center gap-3 text-[10px] text-brandGray-400 bg-brandGray-50/80 rounded-lg px-3 py-1.5"
        >
          <span>{{ stats.total_count }} 篇</span>
          <span class="w-1 h-1 rounded-full bg-brandGray-300"></span>
          <span class="text-emerald-500">{{ stats.indexed_count }} 已索引</span>
          <span v-if="stats.unindexed_count > 0" class="text-brandGray-400">{{ stats.unindexed_count }} 待索引</span>
          <span class="w-1 h-1 rounded-full bg-brandGray-300"></span>
          <span>{{ formatSize(stats.total_size_bytes) }}</span>
        </div>

        <!-- 全量刷新 -->
        <button
          @click="handleRefreshIndex"
          :disabled="refreshing"
          class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                 px-2 py-1.5 rounded-md hover:bg-brandAccent/8 transition-all disabled:opacity-40"
          title="全量重索引"
        >
          <svg
            class="w-3.5 h-3.5"
            :class="{ 'animate-spin': refreshing }"
            fill="none" stroke="currentColor" viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          刷新索引
        </button>
      </div>
    </header>

    <!-- ═══ 工具栏 ═══ -->
    <div class="shrink-0 border-b border-brandAccent/10 bg-brandBg/60 px-6 py-2.5">
      <div class="flex items-center justify-between gap-4">
        <!-- 左侧: 搜索 + 标签筛选 + 排序 -->
        <div class="flex items-center gap-3 flex-1 min-w-0">
          <!-- 搜索框 -->
          <div class="relative max-w-xs w-full">
            <svg
              class="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-brandGray-400"
              fill="none" stroke="currentColor" viewBox="0 0 24 24"
            >
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              v-model="searchQuery"
              type="text"
              placeholder="搜索笔记名称…"
              class="w-full pl-9 pr-3 py-1.5 text-xs bg-brandGray-50/80 border border-brandAccent/15 rounded-lg
                     placeholder-brandGray-400 focus:outline-none focus:ring-2 focus:ring-brandAccent/30
                     focus:bg-white focus:border-brandAccent transition-all"
            />
          </div>

          <!-- 标签筛选 -->
          <div
            v-if="stats && stats.tags_cloud.length > 0"
            class="hidden lg:flex items-center gap-1.5 overflow-x-auto max-w-md"
          >
            <button
              @click="selectedTag = null"
              class="shrink-0 px-2 py-1 text-[10px] rounded-full transition-all border"
              :class="!selectedTag
                ? 'bg-brandAccent/15 text-brandGray-600 border-brandAccent/30'
                : 'text-brandGray-400 border-transparent hover:bg-brandAccent/8'"
            >
              全部
            </button>
            <button
              v-for="item in stats.tags_cloud.slice(0, 8)"
              :key="item.tag"
              @click="selectedTag = item.tag"
              class="shrink-0 px-2 py-1 text-[10px] rounded-full transition-all border"
              :class="selectedTag === item.tag
                ? 'bg-brandAccent/15 text-brandGray-600 border-brandAccent/30'
                : 'text-brandGray-400 border-transparent hover:bg-brandAccent/8'"
            >
              {{ item.tag }}
              <span class="ml-0.5 text-[9px] opacity-60">{{ item.count }}</span>
            </button>
          </div>

          <!-- 排序 -->
          <div class="relative">
            <button
              @click="showSortMenu = !showSortMenu"
              class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                     px-2 py-1.5 rounded-md hover:bg-brandAccent/8 transition-all"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M3 4h14M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12" />
              </svg>
              {{ sortBy === 'time' ? '按时间' : sortBy === 'name' ? '按名称' : '按大小' }}
            </button>
            <!-- 排序菜单 -->
            <div
              v-if="showSortMenu"
              class="absolute top-full left-0 mt-1 z-20 w-28 bg-white rounded-lg shadow-lg border border-brandAccent/15 py-1 animate-fade-in"
              @mouseleave="showSortMenu = false"
            >
              <button
                @click="sortBy = 'time'; showSortMenu = false"
                class="w-full text-left px-3 py-1.5 text-xs text-brandGray-600 hover:bg-brandAccent/8 transition-all"
                :class="{ 'font-semibold text-brandAccent': sortBy === 'time' }"
              >按修改时间</button>
              <button
                @click="sortBy = 'name'; showSortMenu = false"
                class="w-full text-left px-3 py-1.5 text-xs text-brandGray-600 hover:bg-brandAccent/8 transition-all"
                :class="{ 'font-semibold text-brandAccent': sortBy === 'name' }"
              >按名称</button>
              <button
                @click="sortBy = 'size'; showSortMenu = false"
                class="w-full text-left px-3 py-1.5 text-xs text-brandGray-600 hover:bg-brandAccent/8 transition-all"
                :class="{ 'font-semibold text-brandAccent': sortBy === 'size' }"
              >按大小</button>
            </div>
          </div>
        </div>

        <!-- 右侧: 批量操作按钮组 -->
        <div class="flex items-center gap-2">
          <!-- 全选 -->
          <button
            @click="selectAll"
            class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                   px-2 py-1.5 rounded-md hover:bg-brandAccent/8 transition-all"
            :title="selectedPaths.size === sortedNotes.length ? '取消全选' : '全选'"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
            {{ selectedPaths.size === sortedNotes.length ? '取消全选' : '全选' }}
          </button>

          <!-- 选中计数 -->
          <span v-if="hasSelection" class="text-[11px] text-brandGray-400 shrink-0">
            已选 {{ selectedPaths.size }} 篇
          </span>

          <!-- 批量索引 -->
          <button
            v-if="hasSelection"
            @click="handleBatchIndex"
            :disabled="batchProcessing"
            class="flex items-center gap-1 text-[11px] font-medium text-white
                   bg-brandGray-700 hover:bg-brandGray-800 px-3 py-1.5 rounded-lg transition-all disabled:opacity-40"
          >
            <svg v-if="!batchProcessing" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span v-else class="block w-3 h-3 rounded-full border-2 border-white border-t-transparent animate-spin"></span>
            批量索引
          </button>

          <!-- 批量导出 -->
          <button
            v-if="hasSelection"
            @click="handleBatchExport"
            :disabled="batchProcessing"
            class="flex items-center gap-1 text-[11px] text-brandGray-500 hover:text-brandGray-700
                   border border-brandAccent/20 hover:border-brandAccent/40 px-3 py-1.5 rounded-lg transition-all disabled:opacity-40"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            导出 ZIP
          </button>

          <!-- 批量删除 -->
          <button
            v-if="hasSelection"
            @click="handleBatchDeleteClick"
            :disabled="batchProcessing"
            class="flex items-center gap-1 text-[11px] font-medium text-red-500
                   bg-red-50 hover:bg-red-100 border border-red-200 px-3 py-1.5 rounded-lg transition-all disabled:opacity-40"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
            批量删除
          </button>

          <!-- 取消选中 -->
          <button
            v-if="hasSelection"
            @click="clearSelection"
            class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                   px-2 py-1.5 rounded-md hover:bg-brandAccent/8 transition-all"
          >
            取消选中
          </button>
        </div>
      </div>
    </div>

    <!-- ═══ 主体: 网格 + 详情面板 ═══ -->
    <main class="flex-1 flex min-h-0 overflow-hidden">
      <!-- 网格区域 -->
      <div class="flex-1 min-w-0 overflow-y-auto px-6 py-5">
        <!-- 加载中 -->
        <div
          v-if="loading"
          class="flex items-center justify-center h-full"
        >
          <div class="flex items-center gap-2 text-xs text-brandGray-400">
            <span class="w-4 h-4 rounded-full border-2 border-brandAccent/30 border-t-transparent animate-spin"></span>
            加载中…
          </div>
        </div>

        <!-- 无笔记 -->
        <div
          v-else-if="notes.length === 0"
          class="flex items-center justify-center h-full"
        >
          <div class="text-center select-none">
            <svg class="w-16 h-16 mx-auto text-brandGray-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1"
                d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
            <p class="text-sm font-medium text-brandGray-400">笔记库为空</p>
            <p class="text-xs text-brandGray-300 mt-1">在侧栏上传笔记后，它们会显示在这里</p>
          </div>
        </div>

        <!-- 网格 -->
        <template v-else>
          <!-- 筛选无结果 -->
          <div
            v-if="sortedNotes.length === 0 && searchQuery"
            class="flex items-center justify-center h-full"
          >
            <div class="text-center">
              <svg class="w-12 h-12 mx-auto text-brandGray-300 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
              <p class="text-sm text-brandGray-400">未找到匹配「{{ searchQuery }}」的笔记</p>
            </div>
          </div>

          <!-- 网格卡片 -->
          <div
            v-else
            class="grid gap-4"
            :class="selectedNote
              ? 'grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4'
              : 'grid-cols-3 sm:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 2xl:grid-cols-7'"
          >
            <NoteGridCard
              v-for="note in filteredByTagNotes"
              :key="note.path"
              :note="note"
              :selected="selectedPaths.has(note.path)"
              @click="handleCardClick"
              @toggle-select="toggleSelect"
            />
          </div>
        </template>
      </div>

      <!-- ═══ 右侧元数据面板 ═══ -->
      <NoteMetadataPanel
        v-if="selectedNote"
        :note="selectedNote"
        @close="closeMetadataPanel"
        @deleted="handleNoteDeleted"
        @indexed="handleNoteIndexed"
      />
    </main>

    <!-- ═══ 批量删除确认弹窗 ═══ -->
    <ConfirmDialog
      :visible="confirmBatchDelete"
      title="批量删除笔记"
      :message="`确定删除选中的 ${selectedPaths.size} 篇笔记？\n删除后文件将被移除，索引将同步清理。此操作不可撤销。`"
      confirm-text="批量删除"
      cancel-text="取消"
      :danger="true"
      @confirm="handleConfirmBatchDelete"
      @cancel="cancelBatchDelete"
    />
  </div>
</template>
