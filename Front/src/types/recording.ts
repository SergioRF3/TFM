/** Resultado de una grabación de audio terminada. */
export interface Recording {
  blob: Blob
  /** MIME real con el que grabó el navegador (audio/webm, audio/mp4…) */
  mimeType: string
  durationMs: number
}
