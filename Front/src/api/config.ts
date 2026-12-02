/*
 * ─────────────────────────────────────────────────────────────
 *  CONFIGURACIÓN DEL BACKEND  ← punto único a rellenar
 * ─────────────────────────────────────────────────────────────
 *  1. Define VITE_API_BASE_URL en `.env.local` (ver `.env.example`).
 *     En desarrollo usa `/api`: Vite lo reenvía al backend local (vite.config.ts).
 *  2. Pon VITE_USE_MOCKS=false para dejar de usar datos simulados.
 */

/** URL base que se antepone a todas las rutas. Vacía = mismo dominio que el frontend. */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

/** Si es true, las llamadas no salen a la red y se usan datos simulados (src/api/mocks.ts). */
export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true'

/** Rutas del backend (FastAPI, main.py). */
export const ENDPOINTS = {
  /** POST multipart/form-data con el campo `audio` (archivo) */
  uploadAudio: '/process-audio-recommendation/',

  /** GET → lista de prendas del armario */
  listGarments: '/armario/prendas',

  /** POST multipart/form-data con el campo `image` (archivo) → prenda creada y clasificada */
  uploadGarment: '/armario/prendas',

  /** DELETE → elimina la prenda indicada */
  deleteGarment: (id: string) => `/armario/prendas/${encodeURIComponent(id)}`,
} as const

/**
 * Usuario del armario. Aún no hay autenticación: se envía un identificador fijo
 * (VITE_USER_ID, por defecto `demo`) en la cabecera X-User-Id.
 */
export const USER_ID = import.meta.env.VITE_USER_ID || 'demo'

/**
 * Cabeceras que se añaden a TODAS las peticiones.
 * Cuando haya autenticación real, devolver aquí p. ej.
 * `{ Authorization: \`Bearer ${token}\` }`.
 */
export function getDefaultHeaders(): Record<string, string> {
  return { 'X-User-Id': USER_ID }
}
