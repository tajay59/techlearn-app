import { createRouter, createWebHistory } from 'vue-router'
import { routes } from 'vue-router/auto-routes'
import { setPageMeta } from '@/utils/pageMeta'
import { guard } from './guard'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...routes,
    // Tutorials were once linked as /learn/<slug>, and stored banners still are
    { path: '/learn/:slug', redirect: to => to.path.replace('/learn/', '/tutorial/') },
  ],
})

router.beforeEach(guard)

// A page that sets no title of its own must not keep the previous page's
router.afterEach((to, from) => {
  if (to.path !== from.path) setPageMeta()
})

export default router
