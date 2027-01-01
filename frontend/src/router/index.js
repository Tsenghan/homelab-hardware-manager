import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Topology', component: () => import('../views/Topology.vue') },
  { path: '/topology', redirect: '/' },
  { path: '/computers', name: 'Computers', component: () => import('../views/ComputerList.vue') },
  { path: '/hardware', name: 'Hardware', component: () => import('../views/HardwarePool.vue') },
  { path: '/services', name: 'Services', component: () => import('../views/ServiceList.vue') },
  { path: '/network', name: 'Network', component: () => import('../views/NetworkView.vue') },
  { path: '/settings', name: 'Settings', component: () => import('../views/Settings.vue') }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
