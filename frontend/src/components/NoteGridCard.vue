<script setup lang="ts">
import type { NoteInfo } from "../api";

const props = defineProps<{
  note: NoteInfo;
  selected: boolean;
}>();

const emit = defineEmits<{
  click: [note: NoteInfo];
  toggleSelect: [note: NoteInfo, ctrl: boolean];
}>();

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

function handleClick(_e: MouseEvent) {
  emit("click", props.note);
}

function handleSelect(e: MouseEvent) {
  e.stopPropagation();
  emit("toggleSelect", props.note, e.ctrlKey || e.metaKey);
}

const fileName = (path: string) => path.split("/").pop() || path;
</script>

<template>
  <div
    class="group relative bg-white rounded-xl border-2 transition-all duration-200 cursor-pointer select-none
           hover:shadow-md hover:-translate-y-0.5
           flex flex-col overflow-hidden"
    :class="selected
      ? 'border-brandAccent ring-2 ring-brandAccent/30 shadow-md'
      : 'border-brandAccent/15 hover:border-brandAccent/30'"
    @click="handleClick"
  >
    <!-- 选择框 -->
    <div
      class="absolute top-2.5 left-2.5 z-10 w-5 h-5 rounded-md border-2 flex items-center justify-center
             transition-all duration-150 cursor-pointer"
      :class="selected
        ? 'bg-brandAccent border-brandAccent text-white'
        : 'border-brandGray-300 bg-white/80 opacity-0 group-hover:opacity-100 hover:border-brandAccent'"
      @click="handleSelect"
    >
      <svg v-if="selected" class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7" />
      </svg>
    </div>

    <!-- 顶部图标区 -->
    <div class="pt-6 pb-2 flex items-center justify-center">
      <div
        class="w-12 h-12 rounded-2xl flex items-center justify-center"
        :class="note.indexed
          ? 'bg-emerald-50 text-emerald-500'
          : 'bg-brandGray-50 text-brandGray-400'"
      >
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
      </div>
    </div>

    <!-- 标题 -->
    <div class="px-3.5 pb-1 flex-1 min-w-0">
      <p class="text-sm font-medium text-brandGray-700 truncate leading-snug" :title="note.title || fileName(note.path)">
        {{ note.title || fileName(note.path) }}
      </p>
      <p class="text-[11px] text-brandGray-400 truncate mt-0.5" :title="note.path">
        {{ fileName(note.path) }}
      </p>
    </div>

    <!-- 底部信息栏 -->
    <div class="px-3.5 py-2.5 border-t border-brandAccent/8 bg-brandGray-50/50">
      <div class="flex items-center justify-between text-[10px] text-brandGray-400">
        <div class="flex items-center gap-1.5">
          <!-- 索引状态 -->
          <span
            class="inline-flex items-center gap-1"
            :class="note.indexed ? 'text-emerald-500' : 'text-brandGray-400'"
          >
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="note.indexed ? 'bg-emerald-400' : 'bg-brandGray-300'"
            ></span>
            {{ note.indexed ? '已索引' : '未索引' }}
          </span>
        </div>
        <div class="flex items-center gap-2">
          <span>{{ formatSize(note.size_bytes) }}</span>
          <span v-if="note.last_modified">{{ formatTime(note.last_modified) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
