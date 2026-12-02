import { ENDPOINTS, USE_MOCKS } from './config'
import { request } from './http'

/** Extensión de archivo según el MIME que haya usado el navegador. */
function extensionFor(mimeType: string): string {
  if (mimeType.includes('mp4') || mimeType.includes('aac')) return 'm4a'
  if (mimeType.includes('ogg')) return 'ogg'
  if (mimeType.includes('wav')) return 'wav'
  return 'webm'
}

/**
 * Envía una grabación al backend.
 *
 * TODO backend:
 *  - Ruta: ENDPOINTS.uploadAudio (src/api/config.ts)
 *  - Petición: multipart/form-data con el campo `audio` (archivo).
 *  - Respuesta: se devuelve tal cual (`unknown`). Si tu backend devuelve algo útil
 *    (p. ej. una transcripción), tipa aquí la respuesta y úsala en RecordView.vue.
 */
export async function uploadAudio(audio: Blob, mimeType: string): Promise<unknown> {
  if (USE_MOCKS) return (await import('./mocks')).mockUploadAudio(audio)

  const form = new FormData()
  form.append('audio', audio, `grabacion-${Date.now()}.${extensionFor(mimeType)}`)

  return request<unknown>(ENDPOINTS.uploadAudio, { method: 'POST', body: form })
}
