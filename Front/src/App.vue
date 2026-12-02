<script setup lang="ts">
import AppTabBar from '@/components/layout/AppTabBar.vue'
import AppToast from '@/components/ui/AppToast.vue'
</script>

<template>
  <!-- Columna centrada de ancho máximo "móvil": en escritorio se ve como un teléfono -->
  <div class="mx-auto flex min-h-dvh max-w-md flex-col">
    <main class="flex flex-1 flex-col pb-tabbar">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>

    <AppTabBar />
    <AppToast />
  </div>
</template>
