import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('./views/HomeView.vue') },
    {
      path: '/characters',
      name: 'characters',
      component: () => import('./views/CharactersView.vue'),
    },
    {
      path: '/characters/:slug',
      name: 'character',
      component: () => import('./views/CharacterView.vue'),
    },
    { path: '/npcs', name: 'npcs', component: () => import('./views/NpcsView.vue') },
    { path: '/role-days', name: 'role-days', component: () => import('./views/RoleDaysView.vue') },
    { path: '/gallery', name: 'gallery', component: () => import('./views/GalleryView.vue') },
    { path: '/stories', name: 'stories', component: () => import('./views/StoriesView.vue') },
    {
      path: '/stories/:slug',
      name: 'chapter',
      component: () => import('./views/ChapterView.vue'),
    },
    { path: '/analysis', name: 'analysis', component: () => import('./views/AnalysisView.vue') },
    {
      path: '/analysis/:slug',
      name: 'insight',
      component: () => import('./views/InsightView.vue'),
    },
    { path: '/graph', name: 'graph', component: () => import('./views/GraphView.vue') },
    { path: '/about', name: 'about', component: () => import('./views/AboutView.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, top: 96, behavior: 'smooth' }
    return { top: 0 }
  },
})

export default router
