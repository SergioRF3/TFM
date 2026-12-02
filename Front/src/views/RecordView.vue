<script setup lang="ts">
import { computed, ref } from 'vue'
import { uploadAudio } from '@/api/audio'
import { ApiError } from '@/api/http'
import RecordButton, { type RecordButtonMode } from '@/components/record/RecordButton.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import { RecorderError, useAudioRecorder } from '@/composables/useAudioRecorder'
import { useToast } from '@/composables/useToast'
import { formatDuration } from '@/utils/format'

/** Grabaciones más cortas se consideran un toque accidental y se descartan. */
const MIN_DURATION_MS = 500

const recorder = useAudioRecorder()
const toast = useToast()

const isSending = ref(false)
/** Mensaje puntual que sustituye a la ayuda por defecto (p. ej. "demasiado corto"). */
const hint = ref<string | null>(null)

const mode = computed<RecordButtonMode>(() => {
  if (isSending.value) return 'sending'
  return recorder.status.value === 'recording' ? 'recording' : 'idle'
})

const statusText = computed(() => {
  if (recorder.unsupportedReason) return recorder.unsupportedReason
  if (isSending.value) return 'Enviando…'
  if (recorder.status.value === 'requesting') return 'Preparando micrófono…'
  if (recorder.status.value === 'recording') return 'Suelta para enviar'
  return hint.value ?? 'Mantén pulsado para grabar'
})

const elapsed = computed(() => formatDuration(recorder.elapsedMs.value))

async function onPress() {
  hint.value = null
  try {
    await recorder.start()
    if (recorder.status.value === 'recording') navigator.vibrate?.(12)
  } catch (error) {
    toast.error(error instanceof RecorderError ? error.message : 'No se pudo iniciar la grabación')
  }
}

async function onRelease() {
  const recording = await recorder.stop()
  if (!recording) return

  if (recording.durationMs < MIN_DURATION_MS) {
    hint.value = 'Mantén pulsado un poco más'
    return
  }

  isSending.value = true
  try {
    await uploadAudio(recording.blob, recording.mimeType)
    toast.success('Audio enviado')
  } catch (error) {
    toast.error(error instanceof ApiError ? error.message : 'No se pudo enviar el audio')
  } finally {
    isSending.value = false
  }
}
</script>

<template>
  <section class="flex flex-1 flex-col px-6 pt-safe">
    <PageHeader eyebrow="Nota de voz" title="Grabar" />

    <div class="flex flex-1 flex-col items-center justify-center pb-8">
      <p
        class="mb-2 text-4xl font-light tracking-tight tabular-nums transition-opacity duration-200"
        :class="mode === 'recording' ? 'text-ink opacity-100' : 'opacity-0'"
        aria-hidden="true"
      >
        {{ elapsed }}
      </p>

      <RecordButton
        :mode="mode"
        :disabled="!recorder.isSupported"
        @press="onPress"
        @release="onRelease"
      />

      <p
        class="mt-4 h-5 text-sm font-medium transition-colors"
        :class="mode === 'recording' ? 'text-accent' : 'text-muted'"
        aria-live="polite"
      >
        {{ statusText }}
      </p>
    </div>
  </section>
</template>
