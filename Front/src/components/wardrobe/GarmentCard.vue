<script setup lang="ts">
import { ref } from 'vue'
import IconClose from '@/components/icons/IconClose.vue'
import IconHanger from '@/components/icons/IconHanger.vue'
import AppSpinner from '@/components/ui/AppSpinner.vue'

defineProps<{
  imageUrl: string
  /** Categoría asignada por el modelo (se muestra como etiqueta) */
  category?: string
  /** La prenda se está subiendo (no se puede borrar todavía) */
  uploading?: boolean
  /** La prenda se está borrando */
  deleting?: boolean
}>()

const emit = defineEmits<{ remove: [] }>()

const loaded = ref(false)
const failed = ref(false)
</script>

<template>
  <figure class="relative aspect-[3/4] overflow-hidden rounded-2xl bg-subtle">
    <img
      v-if="!failed"
      :src="imageUrl"
      alt="Prenda"
      loading="lazy"
      decoding="async"
      draggable="false"
      class="size-full object-cover transition-opacity duration-300"
      :class="loaded ? 'opacity-100' : 'opacity-0'"
      @load="loaded = true"
      @error="failed = true"
    />
    <div v-else class="grid size-full place-items-center text-muted">
      <IconHanger class="size-8" />
    </div>

    <figcaption
      v-if="category"
      class="absolute bottom-2 left-2 max-w-[calc(100%-1rem)] truncate rounded-full bg-surface/85 px-2.5 py-1 text-xs font-medium text-ink shadow-[0_2px_8px_-2px_rgb(0_0_0/0.2)] backdrop-blur"
    >
      {{ category }}
    </figcaption>

    <!-- Estado ocupado: subiendo o borrando -->
    <div
      v-if="uploading || deleting"
      class="absolute inset-0 grid place-items-center bg-paper/55 backdrop-blur-[2px]"
    >
      <AppSpinner class="size-6 text-ink" />
    </div>

    <button
      v-else
      type="button"
      aria-label="Eliminar prenda"
      class="absolute top-2 right-2 grid size-8 place-items-center rounded-full bg-surface/85 text-ink shadow-[0_2px_8px_-2px_rgb(0_0_0/0.2)] backdrop-blur transition active:scale-90"
      @click="emit('remove')"
    >
      <IconClose class="size-4" />
    </button>
  </figure>
</template>
