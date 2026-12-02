import type { Garment } from '@/types/garment'
import { ENDPOINTS, USE_MOCKS } from './config'
import { buildUrl, request } from './http'

/** Forma de una prenda tal y como la devuelve el backend (`prenda_publica` en main.py). */
interface GarmentResponse {
  id: string | number
  /** Ruta relativa al backend, p. ej. /armario/prendas/{id}/imagen?userId=demo */
  imageUrl: string
  createdAt?: string
  /** Categoría predicha por el modelo (DeepFashion) */
  category?: string
  categoryType?: string
  /** Confianza de la predicción, en % */
  confidence?: number
}

/** Traduce la respuesta del backend al modelo de la interfaz. */
function toGarment(raw: GarmentResponse): Garment {
  return {
    id: String(raw.id),
    imageUrl: buildUrl(raw.imageUrl),
    createdAt: raw.createdAt,
    category: raw.category,
    confidence: raw.confidence,
  }
}

/**
 * GET ENDPOINTS.listGarments → GarmentResponse[]
 */
export async function getGarments(signal?: AbortSignal): Promise<Garment[]> {
  if (USE_MOCKS) return (await import('./mocks')).mockGetGarments()

  const data = await request<GarmentResponse[]>(ENDPOINTS.listGarments, { signal })
  return data.map(toGarment)
}

/**
 * POST ENDPOINTS.uploadGarment (multipart, campo `image`) → GarmentResponse
 */
export async function uploadGarment(image: Blob): Promise<Garment> {
  if (USE_MOCKS) return (await import('./mocks')).mockUploadGarment(image)

  const form = new FormData()
  form.append('image', image, `prenda-${Date.now()}.jpg`)

  const data = await request<GarmentResponse>(ENDPOINTS.uploadGarment, {
    method: 'POST',
    body: form,
  })
  return toGarment(data)
}

/**
 * DELETE ENDPOINTS.deleteGarment(id) → 204 sin cuerpo
 */
export async function deleteGarment(id: string): Promise<void> {
  if (USE_MOCKS) return (await import('./mocks')).mockDeleteGarment(id)

  await request<void>(ENDPOINTS.deleteGarment(id), { method: 'DELETE' })
}
