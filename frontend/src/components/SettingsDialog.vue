<script setup lang="ts">
import { ref, onMounted } from "vue";
import {
  fetchSettings,
  saveSettings,
  testApiKey,
  type AppSettings,
} from "../api";

const emit = defineEmits<{ close: [] }>();

// ── 表单状态 ──
const form = ref<Record<string, string>>({
  DEEPSEEK_API_KEY: "",
  DEEPSEEK_BASE_URL: "https://api.deepseek.com",
  CHAT_MODEL: "deepseek-chat",
  EMBEDDING_MODEL: "deepseek-embedding",
  CHUNK_SIZE: "500",
  CHUNK_OVERLAP: "50",
  TOP_K: "5",
});

const saving = ref(false);
const testing = ref(false);
const testResult = ref<{ ok: boolean; message: string } | null>(null);
const saveMessage = ref("");

// ── 加载当前设置 ──
onMounted(async () => {
  try {
    const remote = await fetchSettings();
    // 只覆盖 API Key 之外的字段 (Key 已被脱敏)
    form.value.DEEPSEEK_BASE_URL = remote.DEEPSEEK_BASE_URL || form.value.DEEPSEEK_BASE_URL;
    form.value.CHAT_MODEL = remote.CHAT_MODEL || form.value.CHAT_MODEL;
    form.value.EMBEDDING_MODEL = remote.EMBEDDING_MODEL || form.value.EMBEDDING_MODEL;
    form.value.CHUNK_SIZE = remote.CHUNK_SIZE || form.value.CHUNK_SIZE;
    form.value.CHUNK_OVERLAP = remote.CHUNK_OVERLAP || form.value.CHUNK_OVERLAP;
    form.value.TOP_K = remote.TOP_K || form.value.TOP_K;
    // Key: 不回显脱敏值, 让用户重新输入(或留空表示不修改)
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
    // 只发送有值的字段
    const payload: AppSettings = {};
    for (const [key, value] of Object.entries(form.value)) {
      if (value.trim() !== "") {
        payload[key] = value.trim();
      }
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

// ── 关闭前如果修改了 Key 或 Model, 提示保存 ──
function handleClose() {
  emit("close");
}
</script>

<template>
  <!-- 遮罩层 -->
  <div
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/20 backdrop-blur-sm"
    @click.self="handleClose"
  >
    <!-- 弹窗 -->
    <div
      class="w-full max-w-lg mx-4 bg-white rounded-2xl shadow-xl border border-brandAccent/15
             overflow-hidden animate-slide-up"
    >
      <!-- 头部 -->
      <div
        class="flex items-center justify-between px-6 py-4 border-b border-brandAccent/10"
      >
        <div>
          <h2 class="text-base font-semibold text-brandGray-700">⚙️ 设置</h2>
          <p class="text-xs text-brandGray-400 mt-0.5">管理 DeepSeek API 连接与模型参数</p>
        </div>
        <button
          @click="handleClose"
          class="w-8 h-8 flex items-center justify-center rounded-lg text-brandGray-400
                 hover:text-brandGray-600 hover:bg-brandAccent/8 transition-all"
        >
          <svg class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <!-- 表单体 -->
      <div class="px-6 py-5 space-y-4 max-h-[60vh] overflow-y-auto">
        <!-- API Key -->
        <div>
          <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
            DeepSeek API Key
          </label>
          <input
            v-model="form.DEEPSEEK_API_KEY"
            type="password"
            placeholder="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
            class="w-full px-3.5 py-2 text-sm bg-brandGray-50/80 border border-brandAccent/15
                   rounded-xl placeholder-brandGray-300
                   focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                   transition-all font-mono"
          />
          <p class="text-[10px] text-brandGray-400 mt-1">
            留空表示不修改现有 Key（首次使用必须填写）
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
            class="w-full px-3.5 py-2 text-sm bg-brandGray-50/80 border border-brandAccent/15
                   rounded-xl placeholder-brandGray-300
                   focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                   transition-all font-mono"
          />
        </div>

        <!-- 模型 -->
        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
              Chat 模型
            </label>
            <input
              v-model="form.CHAT_MODEL"
              type="text"
              placeholder="deepseek-chat"
              class="w-full px-3.5 py-2 text-sm bg-brandGray-50/80 border border-brandAccent/15
                     rounded-xl placeholder-brandGray-300
                     focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                     transition-all"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-brandGray-500 mb-1.5">
              Embedding 模型
            </label>
            <input
              v-model="form.EMBEDDING_MODEL"
              type="text"
              placeholder="deepseek-embedding"
              class="w-full px-3.5 py-2 text-sm bg-brandGray-50/80 border border-brandAccent/15
                     rounded-xl placeholder-brandGray-300
                     focus:outline-none focus:ring-2 focus:ring-brandAccent/30 focus:bg-white
                     transition-all"
            />
          </div>
        </div>

        <!-- 分块参数 -->
        <div class="border-t border-brandAccent/10 pt-4">
          <p class="text-xs font-medium text-brandGray-500 mb-3">📐 检索参数</p>
          <div class="grid grid-cols-3 gap-3">
            <div>
              <label class="block text-[10px] text-brandGray-400 mb-1">Chunk Size</label>
              <input
                v-model="form.CHUNK_SIZE"
                type="number"
                min="100"
                max="2000"
                class="w-full px-2.5 py-1.5 text-xs bg-brandGray-50/80 border border-brandAccent/15
                       rounded-lg focus:outline-none focus:ring-2 focus:ring-brandAccent/30 transition-all"
              />
            </div>
            <div>
              <label class="block text-[10px] text-brandGray-400 mb-1">Overlap</label>
              <input
                v-model="form.CHUNK_OVERLAP"
                type="number"
                min="0"
                max="500"
                class="w-full px-2.5 py-1.5 text-xs bg-brandGray-50/80 border border-brandAccent/15
                       rounded-lg focus:outline-none focus:ring-2 focus:ring-brandAccent/30 transition-all"
              />
            </div>
            <div>
              <label class="block text-[10px] text-brandGray-400 mb-1">Top-K</label>
              <input
                v-model="form.TOP_K"
                type="number"
                min="1"
                max="50"
                class="w-full px-2.5 py-1.5 text-xs bg-brandGray-50/80 border border-brandAccent/15
                       rounded-lg focus:outline-none focus:ring-2 focus:ring-brandAccent/30 transition-all"
              />
            </div>
          </div>
        </div>

        <!-- 测试结果 -->
        <div
          v-if="testResult"
          class="px-3.5 py-2.5 rounded-xl text-xs leading-relaxed"
          :class="testResult.ok
            ? 'bg-green-50 text-green-700 border border-green-200'
            : 'bg-red-50 text-red-700 border border-red-200'"
        >
          {{ testResult.message }}
        </div>

        <!-- 保存状态 -->
        <div
          v-if="saveMessage"
          class="text-xs text-center"
          :class="saveMessage.startsWith('✅') ? 'text-green-600' : 'text-red-500'"
        >
          {{ saveMessage }}
        </div>
      </div>

      <!-- 底部按钮 -->
      <div
        class="flex items-center justify-between px-6 py-4 border-t border-brandAccent/10
               bg-brandGray-50/40"
      >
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

        <div class="flex items-center gap-2">
          <button
            @click="handleClose"
            class="px-4 py-2 text-xs font-medium text-brandGray-400
                   hover:text-brandGray-600 transition-all"
          >
            取消
          </button>
          <button
            @click="handleSave"
            :disabled="saving"
            class="px-5 py-2 text-xs font-medium text-white bg-brandGray-700
                   rounded-xl hover:bg-brandGray-800 disabled:opacity-40
                   transition-all"
          >
            <span v-if="saving" class="flex items-center gap-1.5">
              <span class="w-3 h-3 rounded-full border-2 border-white border-t-transparent animate-spin"></span>
              保存中…
            </span>
            <span v-else>💾 保存</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes slide-up {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0); }
}
.animate-slide-up {
  animation: slide-up 0.2s ease-out;
}
</style>
