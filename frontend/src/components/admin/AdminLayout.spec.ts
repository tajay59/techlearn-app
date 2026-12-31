import { flushPromises, mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import AdminLayout from './AdminLayout.vue'

async function layout() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:all(.*)*', component: { template: '<i />' } }],
  })
  await router.push('/admin/users')
  const w = mount(AdminLayout, {
    props: { title: 'Users' },
    slots: { default: '<p>The list</p>' },
    global: { plugins: [createPinia(), router], stubs: { AppIcon: true } },
    attachTo: document.body,
  })
  return { w, router }
}

describe('the frame of the admin pages', () => {
  it('has one heading, and marks the page one is on', async () => {
    const { w } = await layout()
    expect(w.findAll('h1').map(h => h.text())).toEqual(['Users'])
    expect(w.findAll('[aria-current=page]').map(a => a.attributes('href'))).toEqual([
      '/admin/users',
    ])
    w.unmount()
  })

  it('closes its menu with Escape and on the way to another page', async () => {
    const { w, router } = await layout()
    const button = w.get('button[aria-controls=admin-menu]')
    await button.trigger('click')
    expect(button.attributes('aria-expanded')).toBe('true')
    await button.trigger('keydown', { key: 'Escape' })
    expect(button.attributes('aria-expanded')).toBe('false')
    expect(document.activeElement).toBe(button.element)

    await button.trigger('click')
    await router.push('/admin/theme')
    await flushPromises()
    expect(button.attributes('aria-expanded')).toBe('false')
    w.unmount()
  })
})
