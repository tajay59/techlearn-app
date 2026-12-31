import type { RouteLocationNormalized, RouteLocationRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import type { Role } from '@/types/user'

// A page that anyone may read doesn't wait longer than this for the session.
// When the answer comes later, the page takes it in: the store is reactive.
const SESSION_WAIT_MS = 2000

/** Restores the session, and keeps people off pages that aren't for them. */
export async function guard(to: RouteLocationNormalized): Promise<RouteLocationRaw | true> {
  const auth = useAuthStore()
  const meta = to.meta as { requiresAuth?: boolean; roles?: Role[] }

  const session = auth.init()
  if (meta.requiresAuth || meta.roles) await session
  else await Promise.race([session, new Promise(done => setTimeout(done, SESSION_WAIT_MS))])

  if (meta.requiresAuth && !auth.isAuthenticated) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (meta.roles && (!auth.role || !meta.roles.includes(auth.role))) return '/'
  return true
}
