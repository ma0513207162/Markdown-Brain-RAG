<script setup lang="ts">
import { ref, onMounted } from "vue";
import {
  fetchSettings,
  saveSettings,
  testApiKey,
  SETTINGS_DEFAULTS,
  type AppSettings,
} from "../api";

const emit = defineEmits<{ back: [] }>();

// ── Tab 切换 ──
const activeTab = ref<"api" | "retrieval" | "llm">("api");

// ── 表单状态 ──
const form = ref<Record<string, string>>({ ...SETTINGS_DEFAULTS });

const showKey = ref(false);
const saving = ref(false);
const testing = ref(false);
const testResult = ref<{ ok: boolean; message: string } | null>(null);
const saveMessage = ref("");

// ── 加载当前设置 ──
onMounted(async () => {
  try {
    const remote = await fetchSettings();
    for (const key of Object.keys(form.value)) {
      if (remote[key] !== undefined && remote[key] !== null) {
        form.value[key] = remote[key];
      }
    }
  } catch {
    // 使用默认值
  }
});

// ── 保存 ──
async function handleSave() {
  saving.value = true;
  saveMessage.value = "";
  testResult.value = null;

  try {
    const payload: AppSettings = {};
    for (const [key, value] of Object.entries(form.value)) {
      payload[key] = String(value).trim();
    }
    await saveSettings(payload);
    saveMessage.value = "✅ 保存成功";
    setTimeout(() => saveMessage.value = "", 3000);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    saveMessage.value = `❌ 保存失败: ${msg}`;
  } finally {
    saving.value = false;
  }
}

// ── 测试连接 ──
async function handleTest() {
  testing.value = true;
  testResult.value = null;

  try {
    const res = await testApiKey({
      DEEPSEEK_API_KEY: form.value.DEEPSEEK_API_KEY || undefined,
      DEEPSEEK_BASE_URL: form.value.DEEPSEEK_BASE_URL || undefined,
    });
    testResult.value = {
      ok: res.status === "ok",
      message: res.message,
    };
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    testResult.value = { ok: false, message: `请求失败: ${msg}` };
  } finally {
    testing.value = false;
  }
}
</script>

<template>
  <div class="min-h-screen bg-brandBg text-brandGray-700">
    <!-- ═══ 顶部导航 (与主界面风格一致) ═══ -->
    <header
      class="sticky top-0 z-10 bg-brandBg/80 backdrop-blur-lg border-b border-brandAccent/15
             px-6 py-3 flex items-center justify-between select-none"
    >
      <div class="flex items-center gap-3">
        <button
          @click="emit('back')"
          class="w-8 h-8 flex items-center justify-center rounded-lg text-brandGray-400
                 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all"
          title="返回"
        >
          <svg class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 12H5m0 0l7 7m-7-7l7-7" />
          </svg>
        </button>

        <div class="flex items-center gap-2.5">
          <div
            class="w-7 h-7 rounded-lg bg-brandGray-700 flex items-center justify-center text-white text-xs font-bold"
          >
            S
          </div>
          <div>
            <h1 class="text-sm font-semibold text-brandGray-700 leading-tight">设置</h1>
            <p class="text-[10px] text-brandGray-400 leading-tight">DeepSeek API、模型与检索参数配置</p>
          </div>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <div
          v-if="saveMessage"
          class="text-xs"
          :class="saveMessage.startsWith('✅') ? 'text-green-600' : 'text-red-500'"
        >
          {{ saveMessage }}
        </div>
      </div>
    </header>

    <!-- ═══ 表单主体 ═══ -->
    <div class="max-w-2xl mx-auto px-6 py-8">
      <!-- ── Tab 切换栏 ── -->
      <div class="flex gap-1 mb-6 p-1 bg-brandGray-100/60 rounded-xl w-fit">
        <button
          @click="activeTab = 'api'"
          class="px-5 py-2 text-sm font-medium rounded-lg transition-all whitespace-nowrap"
          :class="activeTab === 'api'
            ? 'bg-white text-brandGray-700 shadow-sm'
            : 'text-brandGray-400 hover:text-brandGray-600'"
        >
           API 连接 &amp; Chat 模型
        </button>
        <button
          @click="activeTab = 'retrieval'"
          class="px-5 py-2 text-sm font-medium rounded-lg transition-all whitespace-nowrap"
          :class="activeTab === 'retrieval'
            ? 'bg-white text-brandGray-700 shadow-sm'
            : 'text-brandGray-400 hover:text-brandGray-600'"
        >
           检索参数
        </button>
        <button
          @click="activeTab = 'llm'"
          class="px-5 py-2 text-sm font-medium rounded-lg transition-all whitespace-nowrap"
          :class="activeTab === 'llm'
            ? 'bg-white text-brandGray-700 shadow-sm'
            : 'text-brandGray-400 hover:text-brandGray-600'"
        >
           对话参数
        </button>
      </div>

      <!-- ── Tab 1: API 连接 & Chat 模型 ── -->
      <div v-if="activeTab === 'api'" class="space-y-8">
        <section>
          <div class="flex items-center gap-2 mb-4">
            <span class="text-lg">🔌</span>
            <h2 class="text-base font-semibold text-brandGray-700">API 连接</h2>
          </div>

          <div class="bg-white rounded-xl border border-brandAccent/15 p-5 space-y-4">
            <!-- API Key -->
            <div>
              <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                DeepSeek API Key
              </label>
              <div class="relative">
                <input
                  v-model="form.DEEPSEEK_API_KEY"
                  :type="showKey ? 'text' : 'password'"
                  placeholder="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
                  class="w-full px-3.5 py-2.5 pr-10 text-sm bg-brandGray-50/80 border border-brandAccent/15
                         rounded-xl placeholder-brandGray-300
                         focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                         transition-all font-mono"
                />
                <button
                  type="button"
                  @click="showKey = !showKey"
                  class="absolute right-2.5 top-1/2 -translate-y-1/2 w-7 h-7 flex items-center justify-center
                         text-brandGray-400 hover:text-brandGray-600 rounded-md hover:bg-brandAccent/8 transition-all"
                  :title="showKey ? '隐藏 Key' : '显示 Key'"
                >
                  <svg v-if="showKey" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                  <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                  </svg>
                </button>
              </div>
              <p class="text-[11px] text-brandGray-400 mt-1.5">
                留空表示不修改现有 Key。首次使用必须填写。
              </p>
            </div>

            <!-- Base URL -->
            <div>
              <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                API Base URL
              </label>
              <input
                v-model="form.DEEPSEEK_BASE_URL"
                type="text"
                placeholder="https://api.deepseek.com"
                class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                       rounded-xl placeholder-brandGray-300
                       focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                       transition-all font-mono"
              />
              <p class="text-[11px] text-brandGray-400 mt-1.5">
                兼容 OpenAI 格式的 API 端点，支持切换至 <code class="text-brandGray-500 bg-brandGray-100 px-1 rounded text-[10px]">https://api.moonshot.cn</code> 等。
              </p>
            </div>

            <!-- 测试连接 -->
            <div class="flex items-center justify-between pt-1">
              <button
                @click="handleTest"
                :disabled="testing"
                class="px-4 py-2 text-xs font-medium text-brandGray-500
                       border border-brandAccent/20 rounded-xl
                       hover:border-brandAccent/40 hover:text-brandGray-700
                       disabled:opacity-40 transition-all"
              >
                <span v-if="testing" class="flex items-center gap-1.5">
                  <span class="w-3 h-3 rounded-full border-2 border-brandGray-400 border-t-transparent animate-spin"></span>
                  测试中…
                </span>
                <span v-else>🔌 测试连接</span>
              </button>

              <div
                v-if="testResult"
                class="text-xs leading-relaxed px-3 py-1.5 rounded-lg"
                :class="testResult.ok
                  ? 'bg-green-50 text-green-700 border border-green-200'
                  : 'bg-red-50 text-red-700 border border-red-200'"
              >
                {{ testResult.message }}
              </div>
            </div>
          </div>
        </section>

        <section>
          <div class="flex items-center gap-2 mb-4">
            <span class="text-lg">🧠</span>
            <h2 class="text-base font-semibold text-brandGray-700">Chat 模型</h2>
          </div>

          <div class="bg-white rounded-xl border border-brandAccent/15 p-5">
            <div>
              <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                模型名称
              </label>
              <input
                v-model="form.CHAT_MODEL"
                type="text"
                placeholder="deepseek-chat"
                class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                       rounded-xl placeholder-brandGray-300
                       focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                       transition-all"
              />
              <p class="text-[11px] text-brandGray-400 mt-1.5">
                用于对话生成。如 <code class="text-brandGray-500 bg-brandGray-100 px-1 rounded text-[10px]">deepseek-chat</code>、<code class="text-brandGray-500 bg-brandGray-100 px-1 rounded text-[10px]">gpt-4o-mini</code>
              </p>
              <p class="text-[11px] text-brandGray-500 mt-2 bg-brandGray-50 rounded-lg px-3 py-2 border border-brandAccent/10">
                向量化（Embedding）使用本地 <code class="text-brandGray-600 bg-brandGray-100 px-1 rounded text-[10px]">all-MiniLM-L6-v2</code> 模型，
                完全本地运行，无需 API Key，零费用。
              </p>
            </div>
          </div>
        </section>
      </div>

      <!-- ── Tab 2: 检索参数 ── -->
      <div v-if="activeTab === 'retrieval'" class="space-y-8">
        <section>
          <div class="flex items-center gap-2 mb-4">
            <span class="text-lg">📐</span>
            <h2 class="text-base font-semibold text-brandGray-700">检索参数</h2>
          </div>

          <div class="bg-white rounded-xl border border-brandAccent/15 p-5">
            <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Chunk Size（分块大小）
                </label>
                <input
                  v-model="form.CHUNK_SIZE"
                  type="number"
                  min="100"
                  max="2000"
                  class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                         rounded-xl focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                         transition-all"
                />
                <p class="text-[11px] text-brandGray-400 mt-1">每块的目标 token 数</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Overlap（重叠窗口）
                </label>
                <input
                  v-model="form.CHUNK_OVERLAP"
                  type="number"
                  min="0"
                  max="500"
                  class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                         rounded-xl focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                         transition-all"
                />
                <p class="text-[11px] text-brandGray-400 mt-1">相邻分块之间的重叠 token 数</p>
              </div>
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Top-K（检索数量）
                </label>
                <input
                  v-model="form.TOP_K"
                  type="number"
                  min="1"
                  max="50"
                  class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                         rounded-xl focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                         transition-all"
                />
                <p class="text-[11px] text-brandGray-400 mt-1">每次检索返回的相关片段数</p>
              </div>
            </div>
            <div class="mt-4 pt-4 border-t border-brandAccent/10">
              <div class="max-w-xs">
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  相似度阈值（Score Threshold）
                </label>
                <div class="flex items-center gap-3">
                  <input
                    v-model="form.SCORE_THRESHOLD"
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    class="flex-1 accent-brandGray-700"
                  />
                  <span class="text-sm font-mono text-brandGray-600 w-10 text-right">{{ form.SCORE_THRESHOLD }}</span>
                </div>
                <p class="text-[11px] text-brandGray-400 mt-1">低于此相似度的结果将被过滤。设为 0 表示不过滤</p>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- ── Tab 3: 对话参数 ── -->
      <div v-if="activeTab === 'llm'" class="space-y-8">
        <section>
          <div class="flex items-center gap-2 mb-4">
            <span class="text-lg">🌡️</span>
            <h2 class="text-base font-semibold text-brandGray-700">生成参数</h2>
          </div>

          <div class="bg-white rounded-xl border border-brandAccent/15 p-5 space-y-5">
            <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
              <!-- Temperature -->
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Temperature
                </label>
                <div class="flex items-center gap-3">
                  <input
                    v-model="form.TEMPERATURE"
                    type="range"
                    min="0"
                    max="2"
                    step="0.05"
                    class="flex-1 accent-brandGray-700"
                  />
                  <span class="text-sm font-mono text-brandGray-600 w-10 text-right">{{ form.TEMPERATURE }}</span>
                </div>
                <p class="text-[11px] text-brandGray-400 mt-1">生成随机性。较低值更确定，较高值更有创造性</p>
              </div>

              <!-- Max Tokens -->
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Max Tokens
                </label>
                <input
                  v-model="form.MAX_TOKENS"
                  type="number"
                  min="256"
                  max="8192"
                  step="256"
                  class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                         rounded-xl focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                         transition-all"
                />
                <p class="text-[11px] text-brandGray-400 mt-1">每次回答的最大 token 数</p>
              </div>

              <!-- Top-P -->
              <div>
                <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                  Top-P
                </label>
                <div class="flex items-center gap-3">
                  <input
                    v-model="form.TOP_P"
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    class="flex-1 accent-brandGray-700"
                  />
                  <span class="text-sm font-mono text-brandGray-600 w-10 text-right">{{ form.TOP_P }}</span>
                </div>
                <p class="text-[11px] text-brandGray-400 mt-1">核采样参数，与 Temperature 配合使用</p>
              </div>
            </div>

            <!-- Max History -->
            <div class="max-w-xs">
              <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                历史消息数（Max History）
              </label>
              <input
                v-model="form.MAX_HISTORY"
                type="number"
                min="1"
                max="50"
                class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                       rounded-xl focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                       transition-all"
              />
              <p class="text-[11px] text-brandGray-400 mt-1">每次对话携带的最近历史消息轮数</p>
            </div>
          </div>
        </section>

        <section>
          <div class="flex items-center gap-2 mb-4">
            <span class="text-lg">📝</span>
            <h2 class="text-base font-semibold text-brandGray-700">系统提示词</h2>
          </div>

          <div class="bg-white rounded-xl border border-brandAccent/15 p-5">
            <div>
              <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
                自定义 System Prompt
              </label>
              <textarea
                v-model="form.SYSTEM_PROMPT"
                rows="8"
                placeholder="留空使用默认提示词模板。可用 {context} 占位符引用检索到的笔记内容。"
                class="w-full px-3.5 py-2.5 text-sm bg-brandGray-50/80 border border-brandAccent/15
                       rounded-xl placeholder-brandGray-300 font-mono
                       focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                       transition-all resize-y"
              ></textarea>
              <p class="text-[11px] text-brandGray-400 mt-1.5">
                留空则使用内置默认提示词。可用 <code class="text-brandGray-500 bg-brandGray-100 px-1 rounded text-[10px]">{context}</code> 占位符引用笔记上下文。
              </p>
            </div>
          </div>
        </section>
      </div>

      <!-- ── 保存按钮 (固定在底部) ── -->
      <div class="sticky bottom-0 bg-brandBg py-4 border-t border-brandAccent/10 -mx-6 px-6">
        <div class="flex items-center justify-between max-w-2xl mx-auto">
          <button
            @click="emit('back')"
            class="px-5 py-2.5 text-sm font-medium text-brandGray-400
                   hover:text-brandGray-600 transition-all"
          >
            ← 返回
          </button>

          <button
            @click="handleSave"
            :disabled="saving"
            class="px-8 py-2.5 text-sm font-medium text-white bg-brandGray-700
                   rounded-xl hover:bg-brandGray-800 disabled:opacity-40
                   transition-all shadow-sm"
          >
            <span v-if="saving" class="flex items-center gap-2">
              <span class="w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin"></span>
              保存中…
            </span>
            <span v-else>保存设置</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
