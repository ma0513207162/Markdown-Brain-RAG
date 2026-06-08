<script setup lang="ts">
import { ref, nextTick, watch } from "vue";
import Landing from "./views/Landing.vue";
import Home from "./views/Home.vue";
import SettingsPage from "./views/SettingsPage.vue";
import NotesPage from "./views/NotesPage.vue";
import NotesManagerPage from "./views/NotesManagerPage.vue";

type ViewName = "landing" | "home" | "settings" | "notes" | "notes-manager";

const STORAGE_KEY = "markdown-brain-current-view";

function loadSavedView(): ViewName {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved && ["landing", "home", "settings", "notes", "notes-manager"].includes(saved)) {
    return saved as ViewName;
  }
  return "home";
}

const currentView = ref<ViewName>(loadSavedView());

watch(currentView, (val) => {
  localStorage.setItem(STORAGE_KEY, val);
});

function enterApp() {
  currentView.value = "home";
  nextTick(() => window.scrollTo({ top: 0, behavior: "smooth" }));
}

function goToSettings() {
  currentView.value = "settings";
}

function goToHome() {
  currentView.value = "home";
}

function goToNotes() {
  currentView.value = "notes";
}

function goToNotesManager() {
  currentView.value = "notes-manager";
}


</script>

<template>
  <!-- ═══ Landing ═══ -->
  <Landing v-if="currentView === 'landing'" @enter="enterApp" />

  <!-- ═══ 设置页 ═══ -->
  <SettingsPage v-else-if="currentView === 'settings'" @back="goToHome" />

  <!-- ═══ 笔记管理页 (侧栏模式) ═══ -->
  <NotesPage v-else-if="currentView === 'notes'" @back="goToHome" @go-to-notes-manager="goToNotesManager" />

  <!-- ═══ 笔记库 (独立网格页面) ═══ -->
  <NotesManagerPage v-else-if="currentView === 'notes-manager'" @back="goToNotes" />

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
          @click="goToNotes"
          class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                 px-2 py-1 rounded-md hover:bg-brandAccent/8 transition-all"
          title="笔记管理"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          笔记
        </button>


        <button
          @click="goToSettings"
          class="flex items-center gap-1 text-[11px] text-brandGray-400 hover:text-brandGray-600
                 px-2 py-1 rounded-md hover:bg-brandAccent/8 transition-all"
          title="设置"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          设置
        </button>

        <button
          @click="currentView = 'landing'"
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
