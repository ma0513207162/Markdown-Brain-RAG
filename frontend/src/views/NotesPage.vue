<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import SearchBar from "../components/SearchBar.vue";
import NoteReader from "../components/NoteReader.vue";
import ConfirmDialog from "../components/ConfirmDialog.vue";
import {
  fetchNotes,
  uploadNote,
  deleteNote,
  indexNote,
  triggerIndex,
  type NoteInfo,
} from "../api";

const emit = defineEmits<{ back: []; goToNotesManager: [] }>();

const sidebarCollapsed = ref(false);
function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
}

const notes = ref<NoteInfo[]>([]);
const loadingNotes = ref(false);
const indexMessage = ref("");
const searchQuery = ref("");

const sortedNotes = computed(() =>
  [...notes.value].sort(
    (a, b) => new Date(b.last_modified).getTime() - new Date(a.last_modified).getTime(),
  ),
);

async function loadNotes() {
  loadingNotes.value = true;
  try {
    if (searchQuery.value) {
      const filtered = await fetchNotes(searchQuery.value);
      notes.value = filtered;
    } else {
      const all = await fetchNotes();
      notes.value = all;
    }
  } catch {
    notes.value = [];
  } finally {
    loadingNotes.value = false;
  }
}

function handleSearchResults(results: NoteInfo[], query: string) {
  notes.value = results;
  searchQuery.value = query;
}

function handleRefreshDone(message: string) {
  indexMessage.value = message;
  loadNotes();
  setTimeout(() => { indexMessage.value = ""; }, 3000);
}

async function silentRefreshIndex() {
  try {
    await triggerIndex();
  } catch {
  }
}

const fileInput = ref<HTMLInputElement | null>(null);
const uploading = ref(false);
const uploadMsg = ref("");

function triggerUpload() {
  fileInput.value?.click();
}

function validateFiles(files: File[]): { valid: File[]; errors: string[] } {
  const validExts = [".md", ".mdx"];
  const valid: File[] = [];
  const errors: string[] = [];

  for (const file of files) {
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    if (!validExts.includes(ext)) {
      errors.push("\u300c" + file.name + "\u300d\u4e0d\u652f\u6301 " + ext + " \u683c\u5f0f");
      continue;
    }
    if (file.size === 0) {
      errors.push("\u300c" + file.name + "\u300d\u6587\u4ef6\u4e3a\u7a7a");
      continue;
    }
    valid.push(file);
  }

  return { valid, errors };
}

async function uploadFiles(files: File[]): Promise<{ success: number; errors: string[] }> {
  const { valid, errors } = validateFiles(files);

  if (valid.length === 0) {
    return { success: 0, errors };
  }

  let successCount = 0;

  for (let i = 0; i < valid.length; i++) {
    const file = valid[i];
    uploadMsg.value = "\u2b06\ufe0f \u4e0a\u4f20\u4e2d (" + (i + 1) + "/" + valid.length + ") " + file.name + "\u2026";
    try {
      await uploadNote(file);
      successCount++;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      errors.push("\u300c" + file.name + "\u300d" + msg);
    }
  }

  return { success: successCount, errors };
}

function showUploadResult(success: number, errors: string[]) {
  const parts: string[] = [];
  if (success > 0) parts.push("\u2705 " + success + " \u4e2a\u6587\u4ef6\u4e0a\u4f20\u6210\u529f");
  if (errors.length > 0) parts.push("\u274c " + errors.length + " \u4e2a\u5931\u8d25: " + errors.join("\uff1b"));
  uploadMsg.value = parts.join("\n");
  setTimeout(() => { uploadMsg.value = ""; }, 4000);
}

async function handleFileSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files;
  if (!files || files.length === 0) return;

  uploading.value = true;
  const { success, errors } = await uploadFiles(Array.from(files));
  showUploadResult(success, errors);

  if (success > 0) {
    await loadNotes();
    await silentRefreshIndex();
  }

  uploading.value = false;
  input.value = "";
}

const isDragging = ref(false);
let dragCounter = 0;

function onDragEnter(e: DragEvent) {
  e.preventDefault();
  dragCounter++;
  if (dragCounter === 1) {
    isDragging.value = true;
  }
}

function onDragLeave(e: DragEvent) {
  e.preventDefault();
  dragCounter--;
  if (dragCounter === 0) {
    isDragging.value = false;
  }
}

function onDragOver(e: DragEvent) {
  e.preventDefault();
}

async function onDrop(e: DragEvent) {
  e.preventDefault();
  dragCounter = 0;
  isDragging.value = false;

  const droppedFiles = e.dataTransfer?.files;
  if (!droppedFiles || droppedFiles.length === 0) return;

  uploading.value = true;
  const { success, errors } = await uploadFiles(Array.from(droppedFiles));
  showUploadResult(success, errors);

  if (success > 0) {
    await loadNotes();
    await silentRefreshIndex();
  }

  uploading.value = false;
}

const selectedNote = ref<NoteInfo | null>(null);

function openReader(note: NoteInfo) {
  selectedNote.value = note;
}

function closeReader() {
  selectedNote.value = null;
}

function handleSearchSelect(result: NoteInfo) {
  openReader(result);
}

const deletingPath = ref<string | null>(null);
const indexingPath = ref<string | null>(null);

const confirmDelete = ref<{ visible: boolean; note: NoteInfo | null }>({
  visible: false,
  note: null,
});

function handleDeleteNote(note: NoteInfo) {
  confirmDelete.value = { visible: true, note };
}

async function confirmDeleteNote() {
  const note = confirmDelete.value.note;
  if (!note) return;

  confirmDelete.value = { visible: false, note: null };
  deletingPath.value = note.path;
  try {
    await deleteNote(note.path);
    if (selectedNote.value?.path === note.path) {
      closeReader();
    }
    await loadNotes();
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    alert("\u5220\u9664\u5931\u8d25: " + msg);
  } finally {
    deletingPath.value = null;
  }
}

function cancelDeleteNote() {
  confirmDelete.value = { visible: false, note: null };
}

async function handleIndexNote(note: NoteInfo) {
  indexingPath.value = note.path;
  try {
    const res = await indexNote(note.path);
    indexMessage.value = res.message;
    await loadNotes();
    setTimeout(() => { indexMessage.value = ""; }, 3000);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    indexMessage.value = "\u274c \u7d22\u5f15\u5931\u8d25: " + msg;
    setTimeout(() => { indexMessage.value = ""; }, 3000);
  } finally {
    indexingPath.value = null;
  }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso);
    const pad = (n: number) => String(n).padStart(2, "0");
    return pad(d.getMonth() + 1) + "/" + pad(d.getDate()) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
  } catch {
    return "";
  }
}

onMounted(async () => {
  await loadNotes();
});
</script>
<template>
  <div class="h-screen bg-brandBg text-brandGray-700 flex flex-col overflow-hidden">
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
            N
          </div>
          <div>
            <h1 class="text-sm font-semibold text-brandGray-700 leading-tight">笔记管理</h1>
            <p class="text-[10px] text-brandGray-400 leading-tight">上传 · 搜索 · 管理你的本地笔记</p>
          </div>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <button
          @click="emit('goToNotesManager')"
          class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                 px-2 py-1.5 rounded-md hover:bg-brandAccent/8 transition-all"
          title="笔记库"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
          </svg>
          笔记库
        </button>

        <div
          v-if="indexMessage || uploadMsg"
          class="text-xs text-brandGray-400 bg-brandGray-50 rounded-lg px-3 py-1.5 max-w-xs truncate"
        >
          {{ indexMessage || uploadMsg }}
        </div>
      </div>
    </header>

    <main class="flex-1 flex min-h-0 overflow-hidden">
      <aside
        :class="sidebarCollapsed ? 'w-14' : 'w-80'"
        class="relative shrink-0 border-r border-brandAccent/15 bg-brandBg/60
               flex flex-col self-stretch overflow-hidden
               transition-all duration-300 ease-in-out"
        @dragenter="onDragEnter"
        @dragleave="onDragLeave"
        @dragover="onDragOver"
        @drop="onDrop"
      >
        <div
          v-if="isDragging"
          class="absolute inset-0 z-20 flex items-center justify-center
                 bg-brandGray-700/80 backdrop-blur-sm rounded-lg transition-all"
        >
          <div class="text-center text-white pointer-events-none select-none">
            <svg class="w-10 h-10 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <p class="text-sm font-medium">释放以上传 .md / .mdx 文件</p>
          </div>
        </div>

        <div class="flex-1 min-h-0 flex flex-col overflow-hidden">
          <div
            v-if="sidebarCollapsed"
            class="flex flex-col items-center min-h-0 flex-1 pt-4 px-1 overflow-hidden"
          >
            <button
              @click="triggerUpload"
              :disabled="uploading"
              class="w-9 h-9 rounded-xl flex items-center justify-center text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all shrink-0"
              title="上传笔记"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
            </button>

            <div class="flex-1 overflow-y-auto overflow-x-hidden min-h-0 w-full px-1 py-2 space-y-1 mt-1">
              <div
                v-for="note in sortedNotes"
                :key="note.path"
                class="relative group/session"
              >
                <button
                  @click="openReader(note)"
                  :class="{
                    'bg-brandAccent/15 text-brandAccent': selectedNote?.path === note.path,
                    'text-brandGray-400 hover:text-brandGray-600': selectedNote?.path !== note.path,
                  }"
                  class="w-9 h-9 rounded-xl flex items-center justify-center hover:bg-brandAccent/8 transition-all text-sm mx-auto"
                  :title="note.title || note.path"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </button>
                <div
                  class="absolute left-[calc(100%+4px)] top-0 hidden group-hover/session:block hover:block z-50 pointer-events-none"
                >
                  <div
                    class="bg-white rounded-lg shadow-lg border border-brandAccent/15 px-3 py-1.5 text-xs text-brandGray-700 max-w-56"
                  >
                    <div class="truncate font-medium">{{ note.path.split('/').pop() || note.path }}</div>
                    <div v-if="note.title" class="text-brandGray-400 truncate mt-0.5">{{ note.title }}</div>
                    <div class="mt-1 flex items-center gap-1">
                      <span
                        v-if="note.indexed"
                        class="inline-block w-1.5 h-1.5 rounded-full bg-green-400"
                      ></span>
                      <span
                        v-else
                        class="inline-block w-1.5 h-1.5 rounded-full bg-brandGray-300"
                      ></span>
                      <span class="text-[10px]" :class="note.indexed ? 'text-green-500' : 'text-brandGray-400'">
                        {{ note.indexed ? '已向量化' : '未索引' }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
              <div
                v-if="sortedNotes.length === 0"
                class="w-9 h-9 mx-auto flex items-center justify-center text-brandGray-300"
                title="暂无笔记"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
            </div>
          </div>

          <div v-else class="flex flex-col min-h-0 flex-1 overflow-hidden">
            <div class="px-3 pt-3 pb-2 shrink-0">
              <button
                @click="triggerUpload"
                :disabled="uploading"
                class="w-full flex items-center justify-center gap-1.5 text-xs font-medium text-white
                       bg-brandGray-700 hover:bg-brandGray-800 px-3 py-2.5 rounded-lg transition-all disabled:opacity-40"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
                {{ uploading ? "上传中…" : "上传笔记（.md / .mdx）" }}
              </button>
            </div>

            <div class="px-3 pb-2 shrink-0">
              <SearchBar
                @refresh-done="handleRefreshDone"
                @search-results="handleSearchResults"
                @select-result="handleSearchSelect"
              />
            </div>

            <div class="flex-1 min-h-0 px-3 pb-3 overflow-y-auto note-scroll-area">
              <div v-if="loadingNotes" class="flex items-center justify-center gap-2 text-xs text-brandGray-400 py-8">
                <span class="w-3 h-3 rounded-full border-2 border-brandAccent/30 border-t-transparent animate-spin"></span>
                加载中…
              </div>

              <div v-else-if="notes.length === 0 && searchQuery" class="text-center py-12">
                <svg class="w-10 h-10 mx-auto text-brandGray-300 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                <p class="text-xs text-brandGray-400">未找到匹配「{{ searchQuery }}」的笔记</p>
                <p class="text-[10px] text-brandGray-300 mt-1">试试其他关键词</p>
              </div>

              <div v-else-if="notes.length === 0" class="text-center py-12">
                <svg class="w-10 h-10 mx-auto text-brandGray-300 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
                <p class="text-xs text-brandGray-400">暂无笔记</p>
                <p class="text-[10px] text-brandGray-300 mt-1">点击上方按钮上传或放入 .md 到 data/markdown/</p>
              </div>

              <ul v-else class="space-y-0.5">
                <li
                  v-for="note in sortedNotes"
                  :key="note.path"
                  @click="openReader(note)"
                  :class="{
                    'bg-brandAccent/10 border-brandAccent/25': selectedNote?.path === note.path,
                    'border-transparent hover:bg-brandAccent/6': selectedNote?.path !== note.path,
                  }"
                  class="group relative flex items-center gap-2 px-2.5 py-2.5 rounded-lg border cursor-pointer transition-all"
                >
                  <div
                    v-if="note.indexed"
                    class="shrink-0 w-2 h-2 rounded-full bg-green-400"
                    title="已向量化"
                  ></div>
                  <div
                    v-else
                    class="shrink-0 w-2 h-2 rounded-full bg-brandGray-300"
                    title="未索引"
                  ></div>
                  <svg class="w-4 h-4 shrink-0 text-brandGray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <div class="flex-1 min-w-0">
                    <p
                      class="text-xs text-brandGray-700 truncate font-medium"
                      :title="note.path.split('/').pop() || note.path"
                    >
                      {{ note.title || note.path }}
                    </p>
                    <p class="text-[10px] text-brandGray-400 truncate flex items-center gap-1">
                      <span :title="note.path">{{ note.path }}</span>
                      <span class="text-brandGray-300">·</span>
                      <span>{{ formatSize(note.size_bytes) }}</span>
                      <span v-if="note.last_modified" class="text-brandGray-300">·</span>
                      <span v-if="note.last_modified">{{ formatTime(note.last_modified) }}</span>
                    </p>
                  </div>
                  <button
                    v-if="!note.indexed"
                    @click.stop="handleIndexNote(note)"
                    :disabled="indexingPath === note.path"
                    class="shrink-0 p-1 rounded text-brandGray-400 opacity-0 group-hover:opacity-100
                           hover:text-blue-500 hover:bg-blue-50 transition-all disabled:opacity-30"
                    title="索引此笔记"
                  >
                    <svg
                      v-if="indexingPath !== note.path"
                      class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"
                    >
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                    <span
                      v-else
                      class="block w-3.5 h-3.5 rounded-full border-2 border-brandGray-400 border-t-transparent animate-spin"
                    ></span>
                  </button>
                  <button
                    @click.stop="handleDeleteNote(note)"
                    :disabled="deletingPath === note.path"
                    class="shrink-0 p-1 rounded text-brandGray-400 opacity-0 group-hover:opacity-100
                           hover:text-red-500 hover:bg-red-50 transition-all disabled:opacity-30"
                    title="删除笔记"
                  >
                    <svg
                      v-if="deletingPath !== note.path"
                      class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"
                    >
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                    <span
                      v-else
                      class="block w-3.5 h-3.5 rounded-full border-2 border-brandGray-400 border-t-transparent animate-spin"
                    ></span>
                  </button>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <input
          ref="fileInput"
          type="file"
          accept=".md,.mdx"
          multiple
          class="hidden"
          @change="handleFileSelected"
        />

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

      <section class="flex-1 min-w-0 min-h-0 flex flex-col bg-brandBg/40 overflow-hidden">
        <NoteReader
          v-if="selectedNote"
          :note="selectedNote"
          @close="closeReader"
        />
        <div v-else class="flex-1 flex items-center justify-center">
          <div class="text-center select-none">
            <svg class="w-14 h-14 mx-auto text-brandGray-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <p class="text-sm font-medium text-brandGray-400">选择一篇笔记</p>
            <p class="text-xs text-brandGray-300 mt-1">从左侧列表点击笔记标题即可阅读</p>
            <p class="text-xs text-brandGray-300 mt-2">也可拖拽 .md 文件到左侧面板直接上传</p>
          </div>
        </div>
      </section>
    </main>

    <ConfirmDialog
      :visible="confirmDelete.visible"
      title="删除笔记"
      :message="'确定删除「' + (confirmDelete.note?.title || confirmDelete.note?.path || '') + '」？\n删除后索引将自动同步。'"
      confirm-text="删除"
      cancel-text="取消"
      :danger="true"
      @confirm="confirmDeleteNote"
      @cancel="cancelDeleteNote"
    />
  </div>
</template>

<style scoped>
.note-scroll-area {
  overflow-y: auto !important;
  scrollbar-gutter: stable;
}
.note-scroll-area::-webkit-scrollbar {
  width: 5px;
}
.note-scroll-area::-webkit-scrollbar-track {
  background: transparent;
}
.note-scroll-area::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 999px;
}
.note-scroll-area::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
