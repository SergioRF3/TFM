<script setup lang="ts">
import { nextTick, onBeforeUnmount, useId, useTemplateRef, watch } from 'vue'
import AppSpinner from './AppSpinner.vue'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    message?: string
    confirmLabel?: string
    cancelLabel?: string
    /** Muestra un indicador en el botón de confirmar y bloquea la hoja */
    loading?: boolean
  }>(),
  { confirmLabel: 'Confirmar', cancelLabel: 'Cancelar', loading: false },
)

const emit = defineEmits<{ confirm: []; cancel: [] }>()

const titleId = useId()
const cancelButton = useTemplateRef<HTMLButtonElement>('cancelButton')

function requestClose() {
  if (!props.loading) emit('cancel')
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') requestClose()
}

// Al abrir: foco en "Cancelar" (la opción segura), escucha de Escape y bloqueo del scroll de fondo.
watch(
  () => props.open,
  async (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) {
      window.addEventListener('keydown', onKeydown)
      await nextTick()
      cancelButton.value?.focus()
    } else {
      window.removeEventListener('keydown', onKeydown)
    }
  },
)

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <!-- Fondo -->
    <Transition
      enter-active-class="transition-opacity duration-200"
      enter-from-class="opacity-0"
      leave-active-class="transition-opacity duration-200"
      leave-to-class="opacity-0"
    >
      <div
        v-if="open"
        class="fixed inset-0 z-40 bg-ink/30 backdrop-blur-[2px]"
        aria-hidden="true"
        @click="requestClose"
      />
    </Transition>

    <!-- Hoja inferior -->
    <Transition
      enter-active-class="transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]"
      enter-from-class="translate-y-full"
      leave-active-class="transition-transform duration-200 ease-in"
      leave-to-class="translate-y-full"
    >
      <div
        v-if="open"
        role="alertdialog"
        aria-modal="true"
        :aria-labelledby="titleId"
        class="fixed inset-x-0 bottom-0 z-50 mx-auto max-w-md rounded-t-[28px] bg-surface px-6 pt-3 pb-safe shadow-[0_-12px_40px_-16px_rgb(0_0_0/0.3)]"
      >
        <div class="mx-auto mb-6 h-1 w-10 rounded-full bg-line" aria-hidden="true" />

        <div class="flex items-center gap-4">
          <slot name="media" />
          <div class="min-w-0">
            <h2 :id="titleId" class="text-lg font-semibold tracking-tight">{{ title }}</h2>
            <p v-if="message" class="mt-1 text-sm leading-relaxed text-muted">{{ message }}</p>
          </div>
        </div>

        <div class="mt-7 flex flex-col gap-2">
          <button
            type="button"
            class="flex h-12 items-center justify-center gap-2 rounded-full bg-danger font-medium text-white transition active:scale-[0.98] disabled:opacity-70"
            :disabled="loading"
            @click="emit('confirm')"
          >
            <AppSpinner v-if="loading" class="size-4" />
            {{ confirmLabel }}
          </button>
          <button
            ref="cancelButton"
            type="button"
            class="h-12 rounded-full font-medium text-ink transition hover:bg-subtle active:bg-subtle disabled:opacity-50"
            :disabled="loading"
            @click="requestClose"
          >
            {{ cancelLabel }}
          </button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
