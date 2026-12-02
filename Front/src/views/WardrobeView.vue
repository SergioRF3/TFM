<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import IconHanger from '@/components/icons/IconHanger.vue'
import ConfirmSheet from '@/components/ui/ConfirmSheet.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import AddGarmentButton from '@/components/wardrobe/AddGarmentButton.vue'
import GarmentGrid from '@/components/wardrobe/GarmentGrid.vue'
import { useToast } from '@/composables/useToast'
import { useWardrobeStore } from '@/stores/wardrobe'
import type { Garment } from '@/types/garment'

const store = useWardrobeStore()
const { garments, pending, deletingIds, status, isEmpty, count } = storeToRefs(store)
const toast = useToast()

const countLabel = computed(() => `${count.value} ${count.value === 1 ? 'prenda' : 'prendas'}`)

// ── Carga ──────────────────────────────────────────────
async function load() {
  try {
    await store.fetchGarments()
  } catch {
    // Si no había datos, la propia pantalla muestra el error; si los había, basta un aviso.
    if (status.value === 'ready') toast.error('No se pudo actualizar el armario')
  }
}

onMounted(load)

// ── Añadir ─────────────────────────────────────────────
async function onSelectPhoto(file: File) {
  try {
    await store.addGarment(file)
    toast.success('Prenda añadida')
  } catch {
    toast.error('No se pudo subir la foto')
  }
}

// ── Borrar ─────────────────────────────────────────────
// `selected` se conserva al cerrar para que la hoja no se vacíe durante la animación de salida.
const selected = ref<Garment | null>(null)
const isSheetOpen = ref(false)
const isDeleting = computed(() => !!selected.value && deletingIds.value.has(selected.value.id))

function askRemove(garment: Garment) {
  selected.value = garment
  isSheetOpen.value = true
}

async function confirmRemove() {
  if (!selected.value) return
  try {
    await store.removeGarment(selected.value.id)
    toast.success('Prenda eliminada')
  } catch {
    toast.error('No se pudo eliminar la prenda')
  } finally {
    isSheetOpen.value = false
  }
}
</script>

<template>
  <section class="flex flex-1 flex-col px-5 pt-safe">
    <PageHeader eyebrow="Tu colección" title="Armario">
      <template #aside>
        <span v-if="status === 'ready'" class="pb-1.5 text-sm text-muted tabular-nums">
          {{ countLabel }}
        </span>
      </template>
    </PageHeader>

    <!-- Cargando: esqueletos con la forma de las tarjetas -->
    <ul
      v-if="status === 'loading' || status === 'idle'"
      class="mt-6 grid grid-cols-2 gap-3"
      aria-busy="true"
    >
      <li v-for="n in 6" :key="n" class="aspect-[3/4] animate-pulse rounded-2xl bg-subtle" />
    </ul>

    <!-- Error en la primera carga -->
    <div
      v-else-if="status === 'error'"
      class="flex flex-1 flex-col items-center justify-center gap-4 pb-16 text-center"
    >
      <p class="text-sm text-muted">No se pudieron cargar tus prendas.</p>
      <button
        type="button"
        class="h-11 rounded-full border border-line bg-surface px-6 text-sm font-medium transition active:scale-[0.98]"
        @click="load"
      >
        Reintentar
      </button>
    </div>

    <!-- Vacío -->
    <div
      v-else-if="isEmpty"
      class="flex flex-1 flex-col items-center justify-center gap-3 pb-16 text-center"
    >
      <div class="mb-2 grid size-20 place-items-center rounded-full bg-subtle text-muted">
        <IconHanger class="size-9" />
      </div>
      <h2 class="font-medium">Tu armario está vacío</h2>
      <p class="max-w-60 text-sm leading-relaxed text-muted">
        Pulsa <span class="font-semibold text-ink">+</span> para fotografiar tu primera prenda.
      </p>
    </div>

    <!-- Lista -->
    <GarmentGrid
      v-else
      class="mt-6 pb-28"
      :garments="garments"
      :pending="pending"
      :deleting-ids="deletingIds"
      @remove="askRemove"
    />

    <AddGarmentButton :disabled="status === 'loading'" @select="onSelectPhoto" />

    <ConfirmSheet
      :open="isSheetOpen"
      title="¿Eliminar esta prenda?"
      message="Se borrará de tu armario. Esta acción no se puede deshacer."
      confirm-label="Eliminar"
      :loading="isDeleting"
      @confirm="confirmRemove"
      @cancel="isSheetOpen = false"
    >
      <template #media>
        <img
          v-if="selected"
          :src="selected.imageUrl"
          alt=""
          class="size-16 shrink-0 rounded-xl bg-subtle object-cover"
        />
      </template>
    </ConfirmSheet>
  </section>
</template>
