import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { useThemeStore } from '@/stores/theme'
import type { ThemeConfig } from '@/types/theme'

vi.mock('vuetify', () => ({
  useTheme: () => ({ current: { value: { colors: { primary: '#133250', surface: '#ffffff' } } } }),
}))

const { default: ViewerButton } = await import('./ViewerButton.vue')

// The tokens as assets/main.css sets them: a light default accent.
const tokens = document.createElement('style')
tokens.textContent = ':root { --b-ink: #0e1116; --b-surface: #f8f9fb; --brand-accent: #fbbc04; }'
document.head.appendChild(tokens)

const stubs = {
  VBtn: { template: '<button class="btn"><slot /></button>' },
  AppIcon: { template: '<i />' },
}
const WHITE = ['#ffffff', 'rgb(255, 255, 255)']

beforeEach(() => {
  setActivePinia(createPinia())
  document.documentElement.style.removeProperty('--brand-accent')
})

describe('ViewerButton text on a token colour', () => {
  it('is chosen again when the site theme sets the token after the first render', async () => {
    const block = {
      id: 'b',
      type: 'button',
      props: { label: 'Go', color: 'var(--brand-accent)', variant: 'flat' },
    }
    const button = mount(ViewerButton, { props: { block } as never, global: { stubs } }).find(
      '.btn',
    ).element as HTMLElement
    expect(button.getAttribute('style')).toContain('var(--b-ink)') // ink on the light default

    useThemeStore().inject({ brand_accent: '#133250' } as ThemeConfig) // a dark accent arrives
    await nextTick()
    expect(WHITE).toContain(button.style.color)
  })
})
