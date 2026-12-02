import { createRouter, createWebHistory } from 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** Texto que se muestra en la pestaña del navegador */
    title?: string
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: { name: 'record' } },
    {
      path: '/grabar',
      name: 'record',
      // Carga diferida: cada vista se descarga solo cuando se visita.
      component: () => import('@/views/RecordView.vue'),
      meta: { title: 'Grabar' },
    },
    {
      path: '/armario',
      name: 'wardrobe',
      component: () => import('@/views/WardrobeView.vue'),
      meta: { title: 'Armario' },
    },
    // Cualquier ruta desconocida vuelve a la pantalla principal.
    { path: '/:pathMatch(.*)*', redirect: { name: 'record' } },
  ],
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · Armario` : 'Armario'
})

export default router
