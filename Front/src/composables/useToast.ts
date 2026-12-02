import { readonly, ref } from 'vue'

export type ToastTone = 'neutral' | 'success' | 'error'

export interface Toast {
  id: number
  message: string
  tone: ToastTone
}

/*
 * Estado a nivel de módulo: un único aviso compartido por toda la app.
 * Para algo tan pequeño no hace falta un store de Pinia.
 */
const current = ref<Toast | null>(null)
let hideTimer: ReturnType<typeof setTimeout> | undefined
let nextId = 0

function show(message: string, tone: ToastTone = 'neutral', durationMs = 2600) {
  clearTimeout(hideTimer)
  current.value = { id: ++nextId, message, tone }
  hideTimer = setTimeout(() => (current.value = null), durationMs)
}

function dismiss() {
  clearTimeout(hideTimer)
  current.value = null
}

export function useToast() {
  return {
    toast: readonly(current),
    show,
    success: (message: string) => show(message, 'success'),
    error: (message: string) => show(message, 'error', 3600),
    dismiss,
  }
}
