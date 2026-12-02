<script setup lang="ts">
import type { Component } from 'vue'
import IconMic from '@/components/icons/IconMic.vue'
import IconHanger from '@/components/icons/IconHanger.vue'

interface Tab {
  label: string
  routeName: 'record' | 'wardrobe'
  icon: Component
}

// Para añadir una pestaña: crea la ruta en src/router/index.ts y añádela aquí.
const tabs: Tab[] = [
  { label: 'Grabar', routeName: 'record', icon: IconMic },
  { label: 'Armario', routeName: 'wardrobe', icon: IconHanger },
]
</script>

<template>
  <nav
    aria-label="Navegación principal"
    class="fixed inset-x-0 bottom-0 z-30 border-t border-line/70 bg-surface/85 backdrop-blur-xl"
  >
    <ul class="mx-auto grid h-tabbar max-w-md grid-cols-2 pb-[env(safe-area-inset-bottom)]">
      <li v-for="tab in tabs" :key="tab.routeName">
        <RouterLink v-slot="{ href, navigate, isActive }" :to="{ name: tab.routeName }" custom>
          <a
            :href="href"
            :aria-current="isActive ? 'page' : undefined"
            class="flex h-full flex-col items-center justify-center gap-1 select-none"
            @click="navigate"
          >
            <span
              class="grid h-8 w-16 place-items-center rounded-full transition-colors duration-200"
              :class="isActive ? 'bg-subtle text-ink' : 'text-muted'"
            >
              <component :is="tab.icon" class="size-[22px]" />
            </span>
            <span
              class="text-[11px] tracking-wide transition-colors duration-200"
              :class="isActive ? 'font-semibold text-ink' : 'font-medium text-muted'"
            >
              {{ tab.label }}
            </span>
          </a>
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
