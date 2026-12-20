import { createRouter, createWebHistory } from 'vue-router'
import { routes } from 'vue-router/auto-routes'
import { useAuthStore } from '@/stores/auth'
import type { Role } from '@/types/user'
import { setPageMeta } from '@/utils/pageMeta'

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

// A page that sets no title of its own must not keep the previous page's
router.afterEach((to, from) => {
  if (to.path !== from.path) setPageMeta()
})

export default router
