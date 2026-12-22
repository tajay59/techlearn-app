import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { tokenChanges } from '@/utils/cssColour'

vi.mock('vuetify', () => ({
  useTheme: () => ({
    current: {
      value: {
        colors: { primary: '#133250', warning: '#9a5700', error: '#c0262d', surface: '#ffffff' },
      },
    },
  }),
}))

const { default: ViewerTimeline } = await import('./ViewerTimeline.vue')

// The tokens these tests use, as assets/main.css sets them.
const tokens = document.createElement('style')
tokens.textContent = ':root { --b-ink: #0e1116; --b-surface: #f8f9fb; --b-sky: #80b5d7; }'
document.head.appendChild(tokens)

// Vuetify isn't installed in unit tests: plain stand-ins that keep the slots.
const stubs = {
  VTimeline: { template: '<div class="timeline"><slot /></div>' },
  VTimelineItem: {
    template:
      '<div class="item"><span class="opp"><slot name="opposite" /></span><slot name="icon" /><slot /></div>',
  },
  VCard: { template: '<div class="card"><slot /></div>' },
  VCardTitle: { template: '<div class="card-title"><slot /></div>' },
  VCardText: { template: '<div><slot /></div>' },
  VAlert: { template: '<div><slot /></div>' },
  AppIcon: { template: '<i />' },
}

function render(dotColor: string, cardStyle: string, extra: Record<string, unknown> = {}) {
  const block = {
    id: 'b',
    type: 'timeline',
    props: {
      card_style: cardStyle,
      events: [{ id: 'e', title: 'T', body: 'B', opposite: '2026', dot_color: dotColor, ...extra }],
    },
  }
  return mount(ViewerTimeline, { props: { block } as never, global: { stubs } })
}

const WHITE = ['#ffffff', '#fff', 'rgb(255, 255, 255)', 'white']

describe('ViewerTimeline coloured-card titles', () => {
  it('uses ink, not white, on a colour with alpha (white on 10% black was 1.3:1)', () => {
    const title = render('rgba(0,0,0,0.1)', 'colored-card').find('.card-title')
      .element as HTMLElement
    expect(WHITE).not.toContain(title.style.color)
    expect(title.getAttribute('style')).toContain('var(--b-ink)')
  })

  it('uses ink, not white, on a light var() token (white on --b-sky was 2.2:1)', () => {
    const title = render('var(--b-sky)', 'colored-card').find('.card-title').element as HTMLElement
    expect(WHITE).not.toContain(title.style.color)
    expect(title.getAttribute('style')).toContain('var(--b-ink)')
  })

  it('uses ink, not white, on a var() token that is not set (it paints nothing)', () => {
    const title = render('var(--not-set)', 'colored-card').find('.card-title')
      .element as HTMLElement
    expect(WHITE).not.toContain(title.style.color)
    expect(title.getAttribute('style')).toContain('var(--b-ink)')
  })

  it('keeps white on a dark theme colour', () => {
    const title = render('primary', 'colored-card').find('.card-title').element as HTMLElement
    expect(WHITE).toContain(title.style.color)
  })

  it('fills the title with a colour name the author typed', () => {
    const title = render('red', 'colored-card').find('.card-title').element as HTMLElement
    expect(title.style.backgroundColor).toMatch(/^(#ff0000|rgb\(255, 0, 0\))$/)
  })
})

describe('ViewerTimeline text in the event colour', () => {
  it('shows a readable named colour as typed, not the brand colour', () => {
    const opposite = render('darkred', 'plain').find('.opp span').element as HTMLElement
    expect(opposite.style.color).toMatch(/^(#8b0000|rgb\(139, 0, 0\))$/)
  })

  it('falls back to ink for a transparent colour, so the text stays visible', () => {
    const opposite = render('transparent', 'plain').find('.opp span').element as HTMLElement
    expect(opposite.getAttribute('style')).toContain('var(--b-ink)')
  })
})

describe('ViewerTimeline when the tokens change', () => {
  it('chooses the title text again once the theme signals new tokens', async () => {
    const root = document.documentElement
    root.style.setProperty('--event-colour', '#80b5d7') // light: ink
    const title = render('var(--event-colour)', 'colored-card').find('.card-title')
      .element as HTMLElement
    expect(title.getAttribute('style')).toContain('var(--b-ink)')
    root.style.setProperty('--event-colour', '#133250') // dark: white
    tokenChanges.value++
    await nextTick()
    expect(WHITE).toContain(title.style.color)
    root.style.removeProperty('--event-colour')
  })
})
