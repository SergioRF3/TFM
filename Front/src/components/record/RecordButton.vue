<script setup lang="ts">
import { ref } from 'vue'
import IconMic from '@/components/icons/IconMic.vue'
import AppSpinner from '@/components/ui/AppSpinner.vue'

export type RecordButtonMode = 'idle' | 'recording' | 'sending'

const props = defineProps<{
  mode: RecordButtonMode
  disabled?: boolean
}>()

/**
 * Componente "tonto": solo traduce gestos a eventos.
 * `press` al empezar a pulsar y `release` al soltar (o si el gesto se cancela).
 * La lógica de grabación vive en la vista / composable.
 */
const emit = defineEmits<{ press: []; release: [] }>()

const isHeld = ref(false)

function press() {
  if (isHeld.value || props.disabled) return
  isHeld.value = true
  emit('press')
}

function release() {
  if (!isHeld.value) return
  isHeld.value = false
  emit('release')
}

function onPointerDown(event: PointerEvent) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  // Captura el puntero: si el dedo se desliza fuera del botón seguimos recibiendo el "soltar".
  ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
  press()
}

function onKeyDown(event: KeyboardEvent) {
  if (!event.repeat) press()
}
</script>

<template>
  <div class="relative grid size-60 place-items-center">
    <!-- Halos animados mientras se graba -->
    <template v-if="mode === 'recording'">
      <span class="absolute size-40 animate-pulse-ring rounded-full bg-accent/30" />
      <span
        class="absolute size-40 animate-pulse-ring rounded-full bg-accent/30 [animation-delay:0.9s]"
      />
    </template>

    <button
      type="button"
      class="record-button relative grid size-40 touch-none place-items-center rounded-full text-paper transition-[transform,background-color,box-shadow] duration-200 ease-out select-none disabled:opacity-40"
      :class="{
        'bg-ink shadow-[0_18px_40px_-14px_rgb(28_27_25/0.55)] ring-[12px] ring-ink/[0.04]':
          mode === 'idle',
        'scale-[0.94] bg-accent shadow-[0_18px_44px_-10px_rgb(192_101_75/0.6)] ring-[12px] ring-accent-soft':
          mode === 'recording',
        'bg-ink/85 ring-[12px] ring-ink/[0.04]': mode === 'sending',
      }"
      :aria-label="
        mode === 'recording' ? 'Grabando. Suelta para enviar' : 'Mantén pulsado para grabar'
      "
      :aria-pressed="mode === 'recording'"
      :disabled="disabled || mode === 'sending'"
      @pointerdown.prevent="onPointerDown"
      @pointerup="release"
      @pointercancel="release"
      @lostpointercapture="release"
      @keydown.space.prevent="onKeyDown"
      @keydown.enter.prevent="onKeyDown"
      @keyup.space.prevent="release"
      @keyup.enter.prevent="release"
      @contextmenu.prevent
    >
      <AppSpinner v-if="mode === 'sending'" class="size-9" />
      <IconMic v-else class="size-12" />
    </button>
  </div>
</template>

<style scoped>
/* Evita el menú contextual / selección al mantener pulsado en iOS y Android */
.record-button {
  -webkit-touch-callout: none;
  -webkit-user-select: none;
}
</style>
