<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";

const emit = defineEmits<{ enter: [] }>();

// ── 打字机模拟循环 ──
const demoMessages = [
  { role: "user", text: "什么是 RAG 检索增强生成？" },
  { role: "ai", text: "根据本地笔记，RAG（Retrieval-Augmented Generation）是一种结合信息检索与文本生成的 AI 架构。核心流程：1️⃣ 用户提问 → 2️⃣ 向量相似度搜索 → 3️⃣ 拼接上下文 → 4️⃣ LLM 生成回答。下方引用了你笔记中的内容：" },
];

const citations = [
  { title: "DeepSeek 笔记", score: 0.94, snippet: "RAG 通过检索外部知识库中与用户查询最相关的文档片段..." },
  { title: "ChromaDB 入门", score: 0.87, snippet: "ChromaDB 是一个开源向量数据库，支持余弦相似度搜索..." },
];

const visibleMessages = ref<{ role: string; text: string }[]>([]);
const showCitations = ref(false);
const showCursor = ref(true);
const demoStep = ref(0);

let timer: ReturnType<typeof setInterval> | null = null;

function resetDemo() {
  visibleMessages.value = [];
  showCitations.value = false;
  demoStep.value = 0;

  // Step 1: show user message
  setTimeout(() => {
    visibleMessages.value.push(demoMessages[0]);
  }, 600);

  // Step 2: show AI response (typewriter effect via text reveal)
  setTimeout(() => {
    visibleMessages.value.push(demoMessages[1]);
  }, 2200);

  // Step 3: show citation cards
  setTimeout(() => {
    showCitations.value = true;
  }, 5000);

  // Step 4: loop
  timer = setTimeout(resetDemo, 8000);
}

onMounted(() => {
  resetDemo();
});

onUnmounted(() => {
  if (timer) clearTimeout(timer);
});
</script>

<template>
  <div class="min-h-screen bg-brandBg text-brandGray-700 overflow-x-hidden">
    <!-- ═══ Navigation ═══ -->
    <nav
      class="sticky top-0 z-50 bg-brandBg/80 backdrop-blur-xl border-b border-brandAccent/15"
    >
      <div class="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
        <!-- Logo -->
        <div class="flex items-center gap-2.5 select-none">
          <div
            class="w-8 h-8 rounded-lg bg-brandGray-700 flex items-center justify-center
                   text-white text-sm font-bold shadow-sm"
          >
            <span class="drop-shadow-sm">B</span>
          </div>
          <div class="leading-tight">
            <span class="text-sm font-semibold text-brandGray-700">Markdown Brain</span>
            <span class="hidden sm:inline text-sm font-semibold text-brandGray-700"> · RAG</span>
          </div>
        </div>

        <!-- Right -->
        <div class="flex items-center gap-4">
          <!-- Gitee 开源地址 -->
          <a
            href="https://gitee.com/ma0513207162/markdown-brain-rag"
            target="_blank"
            rel="noopener noreferrer"
            class="text-xs text-brandGray-400 hover:text-brandGray-600 transition-colors px-2 py-1 rounded-md hover:bg-brandAccent/8"
          >
            Gitee 开源地址
          </a>

          <!-- CTA 按钮 -->
          <button
            @click="emit('enter')"
            class="px-4 py-1.5 text-sm font-medium text-white bg-brandGray-700
                   rounded-lg hover:bg-brandGray-800 active:scale-[0.97]
                   transition-all duration-200 shadow-sm"
          >
            进入系统
          </button>
        </div>
      </div>
    </nav>

    <!-- ═══ Hero + 交互式预览：左右布局 ═══ -->
    <section class="relative overflow-hidden">
      <!-- 背景装饰圆 -->
      <div
        class="absolute -top-40 -right-40 w-[500px] h-[500px] rounded-full opacity-[0.03] pointer-events-none"
        style="background: radial-gradient(circle, #99afb5 0%, transparent 70%);"
      ></div>
      <div
        class="absolute -bottom-40 -left-40 w-[400px] h-[400px] rounded-full opacity-[0.02] pointer-events-none"
        style="background: radial-gradient(circle, #99afb5 0%, transparent 70%);"
      ></div>

      <div class="max-w-6xl mx-auto px-6 pt-24 pb-16 md:pt-32 md:pb-28 relative z-10">
        <div class="flex flex-col lg:flex-row lg:items-center gap-12 lg:gap-16">
          <!-- 左栏：Hero -->
          <div class="flex-1 min-w-0">
            <!-- 徽章 -->
            <div
              class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs
                     text-brandAccent bg-brandAccent/10 border border-brandAccent/20 mb-6
                     animate-fade-in"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-brandAccent animate-pulse-slow"></span>
              v0.1.0 · 开源 · 本地优先
            </div>

            <!-- 主标题 -->
            <h1
              class="text-4xl md:text-5xl lg:text-6xl xl:text-7xl font-bold tracking-tight text-brandGray-700 leading-[1.08] animate-slide-up"
              style="animation-delay: 0.1s"
            >
              让本地笔记<br />
              成为触手可及的
              <span class="relative whitespace-nowrap">
                <span class="relative z-10">第二大脑</span>
                <span
                  class="absolute inset-x-0 bottom-1 h-3 bg-brandAccent/15 -skew-x-3 rounded-sm"
                ></span>
              </span>
            </h1>

            <!-- Tagline -->
            <p
              class="mt-6 text-base md:text-lg text-brandGray-400 max-w-xl leading-relaxed animate-fade-in"
              style="animation-delay: 0.2s"
            >
              基于 DeepSeek + ChromaDB 构建的本地 AI 第二大脑。<br />
              将你的 Markdown 笔记转化为可智能检索、流式对话的知识系统。<br />
              零数据上传，百分百隐私安全。
            </p>

            <!-- CTA -->
            <div
              class="mt-8 flex items-center gap-4 animate-fade-in"
              style="animation-delay: 0.3s"
            >
              <button
                @click="emit('enter')"
                class="px-8 py-3 text-base font-medium text-white bg-brandGray-700
                       rounded-xl hover:bg-brandGray-800 active:scale-[0.97]
                       transition-all duration-200 shadow-md hover:shadow-lg
                       hover:-translate-y-0.5"
              >
                <span class="flex items-center gap-2">
                  立即启动
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                  </svg>
                </span>
              </button>

              <a
                href="https://gitee.com/ma0513207162/markdown-brain-rag"
                target="_blank"
                rel="noopener noreferrer"
                class="px-8 py-3 text-base font-medium text-brandGray-500
                       border border-brandAccent/30 rounded-xl
                       hover:border-brandAccent/60 hover:text-brandGray-700
                       active:scale-[0.97] transition-all duration-200"
              >
                Gitee
              </a>
            </div>
          </div>

          <!-- 右栏：交互式动态预览 -->
          <div class="flex-1 min-w-0">
            <div class="mb-6 animate-fade-in">
              <h2 class="text-xl font-bold text-brandGray-700">看它如何工作</h2>
              <p class="mt-1 text-sm text-brandGray-400">
                模拟一次完整的 RAG 流式对话 — 从提问到 AI 引用笔记片段
              </p>
            </div>

            <!-- 模拟终端 -->
            <div
              class="rounded-2xl border border-brandAccent/20 bg-white/60 backdrop-blur-sm
                     shadow-sm overflow-hidden animate-slide-up"
            >
              <!-- 终端标题栏 -->
              <div
                class="flex items-center gap-2 px-4 py-3 border-b border-brandAccent/10
                       bg-brandGray-50/50"
              >
                <span class="w-2.5 h-2.5 rounded-full bg-red-300"></span>
                <span class="w-2.5 h-2.5 rounded-full bg-yellow-300"></span>
                <span class="w-2.5 h-2.5 rounded-full bg-green-300"></span>
                <span class="ml-2 text-[10px] text-brandGray-400 font-mono">chat /api/chat/stream — SSE</span>
                <span class="ml-auto text-[10px] text-brandGray-400/60 font-mono">streaming</span>
              </div>

              <!-- 终端内容 -->
              <div class="p-5 space-y-4 min-h-[280px]">
                <!-- 用户消息 -->
                <div v-for="(msg, i) in visibleMessages" :key="i">
                  <div v-if="msg.role === 'user'" class="flex justify-end">
                    <div
                      class="max-w-[80%] px-4 py-2.5 rounded-2xl rounded-br-md text-sm
                             text-white leading-relaxed animate-slide-up"
                      style="background-color: #2d3748;"
                    >
                      {{ msg.text }}
                    </div>
                  </div>

                  <!-- AI 回复 -->
                  <div v-else class="flex justify-start">
                    <div
                      class="max-w-[90%] px-4 py-2.5 rounded-2xl rounded-bl-md text-sm
                             text-brandGray-700 leading-relaxed bg-white border border-brandAccent/15 animate-slide-up"
                    >
                      <div class="flex items-center gap-2 mb-1 text-[10px] text-brandAccent font-medium">
                        <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                            d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                        </svg>
                        AI 助手 · 基于笔记回答
                      </div>
                      <p class="leading-relaxed">
                        {{ msg.text }}
                        <span v-if="i === visibleMessages.length - 1 && showCursor" class="inline-block w-[2px] h-4 bg-brandAccent ml-0.5 animate-blink align-middle"></span>
                      </p>
                    </div>
                  </div>
                </div>

                <!-- 引用来源卡片 (动画弹出) -->
                <transition name="citation">
                  <div v-if="showCitations" class="flex justify-start pl-2">
                    <div class="space-y-2 w-full max-w-[90%]">
                      <p class="text-[10px] text-brandGray-400 font-medium pl-1 animate-fade-in">📎 引用的笔记来源</p>
                      <div class="flex flex-wrap gap-2">
                        <div
                          v-for="(c, ci) in citations"
                          :key="ci"
                          class="flex items-center gap-2 px-3 py-2 rounded-lg bg-white/80 border border-brandAccent/15
                                 text-xs text-brandGray-500 shadow-sm animate-slide-up"
                          :style="{ animationDelay: `${ci * 0.1}s` }"
                        >
                          <svg class="w-3.5 h-3.5 shrink-0 text-brandAccent" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                          <span>{{ c.title }}</span>
                          <span class="text-[10px] text-brandAccent font-mono">{{ (c.score * 100).toFixed(0) }}%</span>
                        </div>
                      </div>
                      <!-- 片段预览 -->
                      <div
                        class="mt-2 px-3 py-2 rounded-lg bg-brandGray-50/80 border border-brandAccent/10
                               text-[11px] text-brandGray-400 leading-relaxed animate-fade-in"
                      >
                        "{{ citations[0].snippet }}"
                      </div>
                    </div>
                  </div>
                </transition>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ═══ Bento Grid 功能网格 ═══ -->
    <section class="max-w-5xl mx-auto px-6 pb-20 md:pb-28">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <!-- 卡片 1: 隐私 -->
        <div
          class="group relative p-6 md:p-7 rounded-2xl border border-brandAccent/20
                 bg-white/40 backdrop-blur-sm hover:bg-white/60
                 transition-all duration-300 hover:shadow-sm hover:-translate-y-0.5
                 animate-fade-in"
          style="animation-delay: 0.15s"
        >
          <div
            class="w-10 h-10 rounded-xl bg-brandAccent/10 flex items-center justify-center
                   text-brandAccent mb-4 group-hover:scale-110 transition-transform"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
          <h3 class="text-base font-semibold text-brandGray-700 mb-2">隐私安全</h3>
          <p class="text-sm text-brandGray-400 leading-relaxed">
            ChromaDB 本地持久化存储，所有笔记与向量数据
            <span class="text-brandGray-500 font-medium">不出本地</span>。
            无需云端同步，无需担心数据泄露。
          </p>
        </div>

        <!-- 卡片 2: 缓存 -->
        <div
          class="group relative p-6 md:p-7 rounded-2xl border border-brandAccent/20
                 bg-white/40 backdrop-blur-sm hover:bg-white/60
                 transition-all duration-300 hover:shadow-sm hover:-translate-y-0.5
                 animate-fade-in"
          style="animation-delay: 0.25s"
        >
          <div
            class="w-10 h-10 rounded-xl bg-brandAccent/10 flex items-center justify-center
                   text-brandAccent mb-4 group-hover:scale-110 transition-transform"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <h3 class="text-base font-semibold text-brandGray-700 mb-2">缓存优先</h3>
          <p class="text-sm text-brandGray-400 leading-relaxed">
            围绕 DeepSeek 前缀缓存深度优化，重复前缀命中时
            <span class="text-brandGray-500 font-medium">节省 90% Token 消耗</span>。
            本地 Embedding 缓存进一步降低 API 调用。
          </p>
        </div>

        <!-- 卡片 3: 速度 -->
        <div
          class="group relative p-6 md:p-7 rounded-2xl border border-brandAccent/20
                 bg-white/40 backdrop-blur-sm hover:bg-white/60
                 transition-all duration-300 hover:shadow-sm hover:-translate-y-0.5
                 animate-fade-in"
          style="animation-delay: 0.35s"
        >
          <div
            class="w-10 h-10 rounded-xl bg-brandAccent/10 flex items-center justify-center
                   text-brandAccent mb-4 group-hover:scale-110 transition-transform"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          </div>
          <h3 class="text-base font-semibold text-brandGray-700 mb-2">丝滑对话</h3>
          <p class="text-sm text-brandGray-400 leading-relaxed">
            基于 FastAPI SSE 的
            <span class="text-brandGray-500 font-medium">逐 Token 毫秒级</span>
            流式响应。检索 → 排序 → 拼接 → 生成，全链路异步非阻塞，
            首 Token 延迟 < 500ms。
          </p>
        </div>
      </div>
    </section>

    <!-- ═══ Footer ═══ -->
    <footer
      class="border-t border-brandAccent/10 py-8 text-center text-xs text-brandGray-400"
    >
      <div class="max-w-4xl mx-auto px-6">
        <p class="mb-1">Markdown-Brain-RAG · 开源 · MIT License</p>
        <p class="text-brandGray-300">
          基于 DeepSeek + ChromaDB + FastAPI + Vue 3
        </p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.citation-enter-active {
  transition: all 0.5s ease-out;
}
.citation-enter-from {
  opacity: 0;
  transform: translateY(12px);
}
</style>
