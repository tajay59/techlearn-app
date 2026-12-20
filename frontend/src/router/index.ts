import { createRouter, createWebHistory } from 'vue-router'
import { routes } from 'vue-router/auto-routes'
import { useAuthStore } from '@/stores/auth'
import type { Role } from '@/types/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...routes,
    // Tutorials were once linked as /learn/<slug>, and stored banners still are
    { path: '/learn/:slug', redirect: to => to.path.replace('/learn/', '/tutorial/') },
  ],
})

router.beforeEach(async (to, _from, next) => {
  const auth = useAuthStore()
  await auth.init()

  const meta = to.meta as { requiresAuth?: boolean; roles?: Role[] }

  if (meta.requiresAuth && !auth.isAuthenticated) {
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }

  if (meta.roles && (!auth.role || !meta.roles.includes(auth.role))) {
    return next('/')
  }

  next()
})

export default router
