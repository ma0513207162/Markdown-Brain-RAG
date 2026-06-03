<script setup lang="ts">
import { ref } from "vue";
import { searchNotes, triggerIndex, type ChunkResult, type IndexResponse } from "../api";

const emit = defineEmits<{
  refreshDone: [message: string];
  selectResult: [result: ChunkResult];
}>();

const query = ref("");
const results = ref<ChunkResult[]>([]);
const loading = ref(false);
const searched = ref(false);

// ── 语义搜索 ──

async function doSearch() {
  if (!query.value.trim()) return;
  loading.value = true;
  searched.value = true;
  try {
    results.value = await searchNotes(query.value);
  } catch {
    results.value = [];
  } finally {
    loading.value = false;
  }
}

function clearSearch() {
  query.value = "";
  results.value = [];
  searched.value = false;
}

// ── 刷新索引（集成在搜索框内） ──

const refreshing = ref(false);

async function handleRefresh() {
  if (refreshing.value) return;
  refreshing.value = true;
  try {
    const res: IndexResponse = await triggerIndex();
    emit("refreshDone", res.message);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    emit("refreshDone", `❌ ${msg}`);
  } finally {
    refreshing.value = false;
  }
}
</script>

<template>
  <div>
    <!-- 搜索输入 + 刷新按钮 -->
    <div class="relative">
      <!-- 搜索图标 -->
      <svg
        class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-brandGray-400"
        fill="none" stroke="currentColor" viewBox="0 0 24 24"
      >
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
          d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
      </svg>

      <!-- 搜索输入框 -->
      <input
        v-model="query"
        type="text"
        placeholder="搜索笔记..."
        class="w-full pl-9 pr-16 py-2 text-sm bg-brandGray-50/80 border border-brandAccent/15 rounded-xl placeholder-brandGray-400
               focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white focus:border-brandAccent transition-all"
        @keyup.enter="doSearch"
      />

      <!-- 右侧按钮组 -->
      <div class="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-0.5">
        <!-- 刷新索引 -->
        <button
          @click="handleRefresh"
          :disabled="refreshing"
          class="p-1 rounded-md text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all disabled:opacity-40"
          title="刷新索引"
        >
          <svg
            class="w-4 h-4"
            :class="{ 'animate-spin': refreshing }"
            fill="none" stroke="currentColor" viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        </button>

        <!-- 清除搜索 -->
        <button
          v-if="query"
          @click="clearSearch"
          class="p-1 rounded-md text-brandGray-400 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="mt-3 flex items-center gap-2 text-xs text-brandGray-400">
      <span class="w-3 h-3 rounded-full border-2 border-brandAccent/30 border-t-transparent animate-spin"></span>
      搜索中…
    </div>

    <!-- 空结果 -->
    <div v-else-if="searched && results.length === 0 && !loading" class="mt-3 text-xs text-brandGray-400 italic">
      未找到匹配结果
    </div>

    <!-- 结果列表 -->
    <ul v-else-if="results.length" class="mt-2 space-y-1.5">
      <li
        v-for="(r, i) in results"
        :key="i"
        @click="emit('selectResult', r)"
        class="group bg-white rounded-lg px-3 py-2 border border-brandAccent/10 text-sm
               cursor-pointer transition-all hover:border-brandAccent/25 hover:shadow-sm"
      >
        <p class="text-brandGray-700 text-xs leading-relaxed line-clamp-2">{{ r.content }}</p>
        <div class="flex items-center gap-2 mt-1.5">
          <span class="text-[10px] text-brandGray-400 truncate">{{ r.title || r.source }}</span>
          <span class="text-[10px] text-brandAccent font-medium ml-auto">
            {{ (r.score * 100).toFixed(0) }}%
          </span>
        </div>
      </li>
    </ul>
  </div>
</template>
