import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as wardrobeApi from '@/api/wardrobe'
import type { Garment, PendingGarment } from '@/types/garment'
import { resizeImage } from '@/utils/image'

type LoadStatus = 'idle' | 'loading' | 'ready' | 'error'

/**
 * Estado del armario. Vive en Pinia para que la lista se conserve al cambiar
 * de pestaña (vuelves al armario y se ve al instante mientras se refresca).
 */
export const useWardrobeStore = defineStore('wardrobe', () => {
  const garments = ref<Garment[]>([])
  const pending = ref<PendingGarment[]>([])
  const deletingIds = ref(new Set<string>())
  const status = ref<LoadStatus>('idle')

  const isEmpty = computed(
    () => status.value === 'ready' && garments.value.length === 0 && pending.value.length === 0,
  )
  const count = computed(() => garments.value.length)

  let controller: AbortController | null = null
  let pendingSeq = 0

  /** Carga (o refresca) la lista. Si ya había datos, se refresca sin mostrar el esqueleto. */
  async function fetchGarments() {
    controller?.abort()
    controller = new AbortController()

    if (status.value !== 'ready') status.value = 'loading'
    try {
      garments.value = await wardrobeApi.getGarments(controller.signal)
      status.value = 'ready'
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      // Si ya teníamos datos, los mantenemos y solo se avisa del error.
      if (status.value !== 'ready') status.value = 'error'
      throw error
    }
  }

  /** Sube una foto. Mientras tanto se muestra una tarjeta provisional con la previsualización. */
  async function addGarment(file: File) {
    const item: PendingGarment = {
      tempId: `pending-${++pendingSeq}`,
      previewUrl: URL.createObjectURL(file),
    }
    pending.value.unshift(item)

    try {
      const image = await resizeImage(file)
      const created = await wardrobeApi.uploadGarment(image)
      garments.value.unshift(created)
      if (status.value !== 'ready') status.value = 'ready'
    } finally {
      pending.value = pending.value.filter((p) => p.tempId !== item.tempId)
      URL.revokeObjectURL(item.previewUrl)
    }
  }

  /** Borra una prenda. Se quita de la lista solo cuando el backend lo confirma. */
  async function removeGarment(id: string) {
    deletingIds.value.add(id)
    try {
      await wardrobeApi.deleteGarment(id)
      garments.value = garments.value.filter((g) => g.id !== id)
    } finally {
      deletingIds.value.delete(id)
    }
  }

  return {
    garments,
    pending,
    deletingIds,
    status,
    isEmpty,
    count,
    fetchGarments,
    addGarment,
    removeGarment,
  }
})
