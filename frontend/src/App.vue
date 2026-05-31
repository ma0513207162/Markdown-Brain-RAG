<script setup lang="ts">
import Home from "./views/Home.vue";
</script>

<template>
  <div class="min-h-screen bg-gray-50 text-gray-900 flex flex-col">
    <!-- 顶栏: 极简 + 毛玻璃 -->
    <header
      class="sticky top-0 z-10 bg-white/70 backdrop-blur-lg border-b border-gray-200/60
             px-6 py-3 flex items-center justify-between select-none"
    >
      <div class="flex items-center gap-3">
        <div class="w-7 h-7 rounded-lg bg-gray-900 flex items-center justify-center text-white text-xs font-bold">
          B
        </div>
        <div>
          <h1 class="text-sm font-semibold text-gray-800 leading-tight">Markdown Brain</h1>
          <p class="text-[10px] text-gray-400 leading-tight">本地第二大脑 · RAG</p>
        </div>
      </div>
      <div class="flex items-center gap-2 text-[10px] text-gray-400">
        <span class="hidden sm:inline">DeepSeek + ChromaDB</span>
        <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
      </div>
    </header>

    <!-- 主体 -->
    <main class="flex-1 flex">
      <Home />
    </main>

    <!-- 脚注 (极小) -->
    <footer class="text-center text-[10px] text-gray-300 py-1.5 border-t border-gray-100/50">
      Markdown-Brain-RAG · Open Source
    </footer>
  </div>
</template>

<style>
/* 全局滚动条 */
::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 999px;
}
::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
