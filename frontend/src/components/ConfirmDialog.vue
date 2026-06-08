<script setup lang="ts">
defineProps<{
  visible: boolean;
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  danger?: boolean;
}>();

const emit = defineEmits<{
  confirm: [];
  cancel: [];
}>();
</script>

<template>
  <Teleport to="body">
    <div
      v-if="visible"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/20 backdrop-blur-sm"
      @click.self="emit('cancel')"
    >
      <div
        class="w-full max-w-sm mx-4 bg-white rounded-2xl shadow-xl border border-brandAccent/15
               overflow-hidden animate-slide-up"
      >
        <!-- 头部 -->
        <div class="flex items-center justify-between px-6 pt-5 pb-2">
          <div class="flex items-center gap-2.5">
            <div
              class="w-8 h-8 rounded-xl flex items-center justify-center text-base"
              :class="danger
                ? 'bg-red-50 text-red-500'
                : 'bg-brandGray-100 text-brandGray-500'"
            >
              <svg v-if="danger" class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4.5c-.77-.833-2.694-.833-3.464 0L3.34 16.5c-.77.833.192 2.5 1.732 2.5z" />
              </svg>
              <svg v-else class="w-4.5 h-4.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <h2 class="text-sm font-semibold text-brandGray-700">{{ title }}</h2>
          </div>
        </div>

        <!-- 消息 -->
        <div class="px-6 py-3">
          <p class="text-xs text-brandGray-500 leading-relaxed">{{ message }}</p>
        </div>

        <!-- 按钮区 -->
        <div class="flex items-center justify-end gap-2 px-6 pb-5 pt-2">
          <button
            @click="emit('cancel')"
            class="px-4 py-2 text-xs font-medium text-brandGray-500
                   border border-brandAccent/20 rounded-xl
                   hover:border-brandAccent/40 hover:text-brandGray-700
                   transition-all"
          >
            {{ cancelText || '取消' }}
          </button>
          <button
            @click="emit('confirm')"
            class="px-4 py-2 text-xs font-medium text-white rounded-xl transition-all"
            :class="danger
              ? 'bg-red-500 hover:bg-red-600'
              : 'bg-brandGray-700 hover:bg-brandGray-800'"
          >
            {{ confirmText || '确定' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
