<script setup lang="ts">
import { ref, nextTick } from "vue";
import Landing from "./views/Landing.vue";
import Home from "./views/Home.vue";

const showLanding = ref(false);

function enterApp() {
  showLanding.value = false;
  nextTick(() => window.scrollTo({ top: 0, behavior: "smooth" }));
}
</script>

<template>
  <!-- ═══ Landing ═══ -->
  <Landing v-if="showLanding" @enter="enterApp" />

  <!-- ═══ 主工作区 ═══ -->
  <div v-else class="min-h-screen text-brandGray-700 flex flex-col">
    <header
      class="sticky top-0 z-10 bg-brandBg/80 backdrop-blur-lg border-b border-brandAccent/15
             px-6 py-3 flex items-center justify-between select-none"
    >
      <div class="flex items-center gap-3">
        <div
          class="w-7 h-7 rounded-lg bg-brandGray-700 flex items-center justify-center text-white text-xs font-bold"
        >
          B
        </div>
        <div>
          <h1 class="text-sm font-semibold text-brandGray-700 leading-tight">Markdown Brain</h1>
          <p class="text-[10px] text-brandGray-400 leading-tight">本地第二大脑 · RAG</p>
        </div>
      </div>

      <div class="flex items-center gap-3">
        <span class="hidden sm:inline text-[10px] text-brandGray-400">DeepSeek + ChromaDB</span>
        <span class="w-1.5 h-1.5 rounded-full bg-brandAccent"></span>

        <button
          @click="showLanding = true"
          class="text-[11px] text-brandGray-400 hover:text-brandGray-600
                 px-2 py-1 rounded-md hover:bg-brandAccent/8 transition-all"
        >
          关于
        </button>
      </div>
    </header>

    <main class="flex-1 flex">
      <Home />
    </main>
  </div>
</template>

<style>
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
