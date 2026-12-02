<script setup lang="ts">
import type { Garment, PendingGarment } from '@/types/garment'
import GarmentCard from './GarmentCard.vue'

defineProps<{
  garments: Garment[]
  pending: PendingGarment[]
  deletingIds: ReadonlySet<string>
}>()

const emit = defineEmits<{ remove: [garment: Garment] }>()
</script>

<template>
  <TransitionGroup
    tag="ul"
    class="grid grid-cols-2 gap-3"
    enter-active-class="transition duration-300 ease-out"
    enter-from-class="scale-95 opacity-0"
    leave-active-class="transition duration-200 ease-in"
    leave-to-class="scale-95 opacity-0"
  >
    <li v-for="item in pending" :key="item.tempId">
      <GarmentCard :image-url="item.previewUrl" uploading />
    </li>
    <li v-for="garment in garments" :key="garment.id">
      <GarmentCard
        :image-url="garment.imageUrl"
        :category="garment.category"
        :deleting="deletingIds.has(garment.id)"
        @remove="emit('remove', garment)"
      />
    </li>
  </TransitionGroup>
</template>
