import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('./views/Home.vue') },
  { path: '/task/:id', name: 'task', component: () => import('./views/TaskDetail.vue') },
  { path: '/task/:id/matches', name: 'matches', component: () => import('./views/MatchView.vue') },
  { path: '/materials', name: 'materials', component: () => import('./views/Materials.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
