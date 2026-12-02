interface ResizeOptions {
  /** Lado mayor máximo en píxeles */
  maxSize?: number
  /** Calidad JPEG (0–1) */
  quality?: number
}

/** Por debajo de este tamaño no merece la pena recomprimir si ya cabe en maxSize. */
const SKIP_BELOW_BYTES = 1_500_000

function canvasToBlob(canvas: HTMLCanvasElement, type: string, quality: number): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error('No se pudo procesar la imagen'))),
      type,
      quality,
    )
  })
}

/**
 * Reduce una foto antes de subirla. Las fotos de móvil pesan 3–12 MB;
 * a 1600 px y JPEG 0.85 suelen quedar en 200–500 KB sin pérdida visible,
 * lo que acelera mucho la subida con datos móviles.
 *
 * Si el navegador no puede decodificar el formato (p. ej. HEIC en algunos
 * navegadores) se devuelve el archivo original y que decida el backend.
 */
export async function resizeImage(file: File, options: ResizeOptions = {}): Promise<Blob> {
  const { maxSize = 1600, quality = 0.85 } = options

  let bitmap: ImageBitmap
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    return file
  }

  try {
    const scale = Math.min(1, maxSize / Math.max(bitmap.width, bitmap.height))
    if (scale === 1 && file.size < SKIP_BELOW_BYTES) return file

    const canvas = document.createElement('canvas')
    canvas.width = Math.round(bitmap.width * scale)
    canvas.height = Math.round(bitmap.height * scale)

    const ctx = canvas.getContext('2d')
    if (!ctx) return file
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height)

    return await canvasToBlob(canvas, 'image/jpeg', quality)
  } catch {
    return file
  } finally {
    bitmap.close()
  }
}
