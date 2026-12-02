import { onScopeDispose, readonly, ref } from 'vue'
import type { Recording } from '@/types/recording'

/**
 * - idle:       sin grabar
 * - requesting: pidiendo acceso al micrófono (puede mostrar el diálogo de permisos)
 * - recording:  grabando
 */
export type RecorderStatus = 'idle' | 'requesting' | 'recording'

export class RecorderError extends Error {
  constructor(message: string, options?: ErrorOptions) {
    super(message, options)
    this.name = 'RecorderError'
  }
}

/** Formatos en orden de preferencia. Safari (iOS) solo soporta audio/mp4. */
const PREFERRED_MIME_TYPES = [
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/mp4',
  'audio/ogg;codecs=opus',
]

function pickMimeType(): string | undefined {
  return PREFERRED_MIME_TYPES.find((type) => MediaRecorder.isTypeSupported(type))
}

function toRecorderError(error: unknown): RecorderError {
  const name = error instanceof DOMException ? error.name : ''
  switch (name) {
    case 'NotAllowedError':
    case 'SecurityError':
      return new RecorderError('Permiso de micrófono denegado', { cause: error })
    case 'NotFoundError':
    case 'OverconstrainedError':
      return new RecorderError('No se ha encontrado ningún micrófono', { cause: error })
    case 'NotReadableError':
      return new RecorderError('El micrófono está siendo usado por otra aplicación', {
        cause: error,
      })
    default:
      return new RecorderError('No se pudo acceder al micrófono', { cause: error })
  }
}

/**
 * Encapsula MediaRecorder con una API de "pulsar / soltar":
 *   await start()           → empieza a grabar
 *   const rec = await stop() → termina y devuelve el audio (o null si no llegó a grabar)
 *
 * El micrófono se libera al terminar cada grabación, para que el sistema
 * no muestre el indicador de "micrófono en uso" mientras no se graba.
 */
export function useAudioRecorder() {
  const status = ref<RecorderStatus>('idle')
  const elapsedMs = ref(0)

  /** Motivo por el que no se puede grabar, o null si todo está disponible. */
  const unsupportedReason: string | null = !window.isSecureContext
    ? // El micrófono requiere contexto seguro (HTTPS o localhost).
      'Para usar el micrófono la app debe abrirse por HTTPS'
    : !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined'
      ? 'Este navegador no permite grabar audio'
      : null
  const isSupported = unsupportedReason === null

  let stream: MediaStream | null = null
  let recorder: MediaRecorder | null = null
  let chunks: Blob[] = []
  let startedAt = 0
  let ticker: ReturnType<typeof setInterval> | undefined
  /** El usuario soltó el botón mientras aún se pedía el permiso. */
  let releasedWhileRequesting = false

  function releaseResources() {
    clearInterval(ticker)
    ticker = undefined
    stream?.getTracks().forEach((track) => track.stop())
    stream = null
    recorder = null
    chunks = []
    elapsedMs.value = 0
    status.value = 'idle'
  }

  async function start(): Promise<void> {
    if (status.value !== 'idle') return
    if (unsupportedReason) throw new RecorderError(unsupportedReason)

    status.value = 'requesting'
    releasedWhileRequesting = false

    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      })
    } catch (error) {
      releaseResources()
      throw toRecorderError(error)
    }

    // Si el usuario ya soltó (p. ej. mientras aceptaba el permiso), no grabamos.
    if (releasedWhileRequesting) {
      releaseResources()
      return
    }

    const mimeType = pickMimeType()
    recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
    chunks = []
    recorder.addEventListener('dataavailable', (event) => {
      if (event.data.size > 0) chunks.push(event.data)
    })
    recorder.start()

    startedAt = performance.now()
    status.value = 'recording'
    ticker = setInterval(() => (elapsedMs.value = performance.now() - startedAt), 200)
  }

  /** Termina la grabación. Devuelve null si no llegó a empezar. */
  function stop(): Promise<Recording | null> {
    if (status.value === 'requesting') {
      releasedWhileRequesting = true
      return Promise.resolve(null)
    }

    const activeRecorder = recorder
    if (status.value !== 'recording' || !activeRecorder) return Promise.resolve(null)

    const durationMs = performance.now() - startedAt

    return new Promise((resolve) => {
      activeRecorder.addEventListener(
        'stop',
        () => {
          const mimeType = activeRecorder.mimeType || chunks[0]?.type || 'audio/webm'
          const blob = new Blob(chunks, { type: mimeType })
          releaseResources()
          resolve({ blob, mimeType, durationMs })
        },
        { once: true },
      )
      activeRecorder.stop()
    })
  }

  /** Descarta la grabación en curso sin devolver nada (p. ej. al salir de la pantalla). */
  function cancel() {
    if (status.value === 'requesting') releasedWhileRequesting = true
    if (recorder && recorder.state !== 'inactive') recorder.stop()
    releaseResources()
  }

  // Si el componente que usa el composable se desmonta, se libera el micrófono.
  onScopeDispose(cancel)

  return {
    status: readonly(status),
    elapsedMs: readonly(elapsedMs),
    isSupported,
    unsupportedReason,
    start,
    stop,
    cancel,
  }
}
