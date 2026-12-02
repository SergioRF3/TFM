/*
 * Datos simulados para desarrollar sin backend (VITE_USE_MOCKS=true).
 * Se cargan con import() dinámico desde la capa api, así que no se incluyen
 * en el bundle de producción cuando los mocks están desactivados.
 */
import type { Garment } from '@/types/garment'

const delay = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms))

/** Siluetas sencillas (SVG) para que el armario simulado tenga algo que mostrar. */
const SHAPES = {
  camiseta:
    'M42 40 L30 44 L16 62 L28 72 L36 64 L36 120 L84 120 L84 64 L92 72 L104 62 L90 44 L78 40 Q60 52 42 40 Z',
  pantalon: 'M38 36 H82 L88 124 H66 L60 66 L54 124 H32 Z',
  vestido: 'M48 34 H72 L70 56 L92 124 H28 L50 56 Z',
  chaqueta:
    'M44 36 L28 42 L20 110 L32 112 L38 64 L38 124 L82 124 L82 64 L88 112 L100 110 L92 42 L76 36 L60 60 Z',
  falda: 'M42 50 H78 L92 116 H28 Z',
}

function placeholder(shape: keyof typeof SHAPES, bg: string, fg: string): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 160"><rect width="120" height="160" fill="${bg}"/><path d="${SHAPES[shape]}" fill="${fg}"/></svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}

let garments: Garment[] = [
  { id: 'm1', imageUrl: placeholder('camiseta', '#efe9e1', '#cdbda8') },
  { id: 'm2', imageUrl: placeholder('pantalon', '#e7ebe6', '#a2b3a1') },
  { id: 'm3', imageUrl: placeholder('vestido', '#ece7ef', '#b6a5bf') },
  { id: 'm4', imageUrl: placeholder('chaqueta', '#e9edf1', '#9eafc2') },
  { id: 'm5', imageUrl: placeholder('falda', '#f3e7e0', '#d3a38e') },
]

export async function mockGetGarments(): Promise<Garment[]> {
  await delay(700)
  return [...garments]
}

export async function mockUploadGarment(image: Blob): Promise<Garment> {
  await delay(1200)
  const garment: Garment = {
    id: `m${Date.now()}`,
    imageUrl: URL.createObjectURL(image),
    createdAt: new Date().toISOString(),
  }
  garments = [garment, ...garments]
  return garment
}

export async function mockDeleteGarment(id: string): Promise<void> {
  await delay(500)
  garments = garments.filter((g) => g.id !== id)
}

export async function mockUploadAudio(audio: Blob): Promise<unknown> {
  await delay(900)
  console.info('[mock] Audio recibido:', audio.type, `${(audio.size / 1024).toFixed(1)} KB`)
  return { ok: true }
}
