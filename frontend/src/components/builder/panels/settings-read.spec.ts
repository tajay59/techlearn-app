// A setting that a panel offers must do something on the page. Compared by
// name in the source: whatever a panel saves, the reader's block has to use.
import { describe, expect, it } from 'vitest'
import drawer from '../BlockDrawer.vue?raw'
import viewerBlock from '../../viewer/ViewerBlock.vue?raw'

const panels = import.meta.glob('./DrawerPanel*.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>
const viewers = import.meta.glob('../../viewer/blocks/*.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>
const components = import.meta.glob('../../viewer/blocks/Viewer*.vue', { eager: true }) as Record<
  string,
  { default: { props?: Record<string, { type?: unknown; default?: unknown }> } }
>

// Saved for the panel itself, or read outside the block's component
const ELSEWHERE: Record<string, string[]> = {
  hero: ['bgGradientStops', 'bgGradientAngle'], // to edit `bgGradient` again
  poll: ['results_visibility', 'show_results_after'], // utils/poll.ts
}

const camel = (name: string) => name.replace(/[-_](\w)/g, (_, c: string) => c.toUpperCase())
const has = (source: string, name: string) => new RegExp(`\\b${name}\\b`).test(source)
const template = viewerBlock.slice(viewerBlock.indexOf('<template>'))

const blocks = [...drawer.matchAll(/<(DrawerPanel\w+)[^>]*?block\.type === '(\w+)'/g)].map(
  ([, panel, type]) => {
    const [bound = '', viewer = ''] =
      new RegExp(`<(Viewer\\w+)\\s+v-(?:else-)?if="block\\.type === '${type}'"[^]*?/>`).exec(
        template,
      ) ?? []
    return { type, panel: panels[`./${panel}.vue`], viewer, bound }
  },
)

describe('a setting does something on the page', () => {
  it('finds every block', () => {
    expect(blocks.length).toBeGreaterThan(30)
    expect(blocks.filter(b => !b.panel || !b.viewer)).toEqual([])
  })

  it.each(blocks)('$type', ({ type, panel, viewer, bound }) => {
    const source = viewers[`../../viewer/blocks/${viewer}.vue`]
    // Its own props are only declared there; that isn't using them
    const used = source.replace(/defineProps<\{[^]*?\n\s*\}>/, '')
    const saved = [...panel.matchAll(/\bupdate\(\s*'(\w+)'/g)].map(m => m[1])
    const unread = [...new Set(saved)].filter(name => {
      if (ELSEWHERE[type]?.includes(name)) return false
      if (bound.includes(':block="block"')) return !has(used, name)
      const as = new RegExp(`:([\\w-]+)="[^"]*\\bp\\.${name}\\b`).exec(bound)?.[1]
      if (!as && !bound.includes('declaredProps')) return true
      return !has(used, camel(as ?? name))
    })
    expect(unread).toEqual([])
  })

  // Vue gives an absent switch the value false, so `!== false` never holds
  it.each(blocks.filter(b => b.bound.includes('declaredProps')))(
    '$type: a switch that is on by itself says so',
    ({ viewer }) => {
      const path = `../../viewer/blocks/${viewer}.vue`
      const wrong = Object.entries(components[path].default.props ?? {})
        .filter(([, o]) => [o?.type].flat().includes(Boolean) && !('default' in o))
        .map(([name]) => name)
        .filter(name => new RegExp(`\\b${name} !== false`).test(viewers[path]))
      expect(wrong).toEqual([])
    },
  )
})
