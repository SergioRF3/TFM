<script setup lang="ts">
defineProps<{
  /** Texto pequeño sobre el título */
  eyebrow?: string
  title: string
}>()
</script>

<template>
  <header class="flex items-end justify-between gap-4">
    <div>
      <p v-if="eyebrow" class="text-[11px] font-medium tracking-[0.22em] text-muted uppercase">
        {{ eyebrow }}
      </p>
      <h1 class="mt-1 text-[28px] leading-tight font-semibold tracking-tight">{{ title }}</h1>
    </div>
    <slot name="aside" />
  </header>
</template>
