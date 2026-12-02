<script setup lang="ts">
import { useTemplateRef } from 'vue'
import IconPlus from '@/components/icons/IconPlus.vue'

defineProps<{ disabled?: boolean }>()
const emit = defineEmits<{ select: [file: File] }>()

const fileInput = useTemplateRef<HTMLInputElement>('fileInput')

function openPicker() {
  fileInput.value?.click()
}

function onChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  // Se limpia para poder elegir la misma foto otra vez si hiciera falta.
  input.value = ''
  if (file) emit('select', file)
}
</script>

<template>
  <!-- Contenedor alineado con la columna de la app, para que en escritorio no se vaya al borde -->
  <div
    class="pointer-events-none fixed inset-x-0 bottom-above-tabbar z-20 mx-auto flex max-w-md justify-end px-5"
  >
    <button
      type="button"
      aria-label="Añadir prenda"
      class="pointer-events-auto grid size-14 place-items-center rounded-full bg-ink text-paper shadow-[0_14px_30px_-10px_rgb(28_27_25/0.6)] transition active:scale-95 disabled:opacity-40"
      :disabled="disabled"
      @click="openPicker"
    >
      <IconPlus class="size-6" />
    </button>

    <!--
      accept="image/*" + capture="environment":
        · Móvil  → abre directamente la cámara trasera.
        · PC     → se ignora `capture` y aparece el selector de archivos.
    -->
    <input
      ref="fileInput"
      type="file"
      accept="image/*"
      capture="environment"
      class="hidden"
      @change="onChange"
    />
  </div>
</template>
