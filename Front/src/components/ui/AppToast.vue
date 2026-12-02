<script setup lang="ts">
import { useToast } from '@/composables/useToast'

const { toast, dismiss } = useToast()
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 top-safe z-50 flex justify-center px-5"
    role="status"
    aria-live="polite"
  >
    <Transition
      enter-active-class="transition duration-250 ease-out"
      enter-from-class="-translate-y-3 opacity-0"
      leave-active-class="transition duration-200 ease-in"
      leave-to-class="-translate-y-2 opacity-0"
      mode="out-in"
    >
      <button
        v-if="toast"
        :key="toast.id"
        type="button"
        class="pointer-events-auto flex items-center gap-2.5 rounded-full bg-ink py-2.5 pr-5 pl-4 text-sm font-medium text-paper shadow-[0_10px_30px_-10px_rgb(0_0_0/0.45)]"
        @click="dismiss"
      >
        <span
          class="size-2 shrink-0 rounded-full"
          :class="{
            'bg-success': toast.tone === 'success',
            'bg-accent': toast.tone === 'error',
            'bg-muted': toast.tone === 'neutral',
          }"
        />
        {{ toast.message }}
      </button>
    </Transition>
  </div>
</template>
