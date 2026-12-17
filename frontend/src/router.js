import { createRouter, createWebHistory } from 'vue-router'
import { auth, loadUser } from './auth'
import Login from './views/Login.vue'
import Register from './views/Register.vue'
import Password from './views/Password.vue'
import Submit from './views/Submit.vue'
import List from './views/List.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/complaints' },
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/password', component: Password, meta: { auth: true } },
    { path: '/submit', component: Submit, meta: { auth: true } },
    { path: '/complaints', component: List, meta: { auth: true } },
  ],
})

router.beforeEach(async (to) => {
  if (!auth.loaded) await loadUser()   // /auth/me tells us user + role
  if (to.meta.auth && !auth.user) return '/login'
})

export default router