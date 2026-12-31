import { describe, expect, it } from 'vitest'
import type { PageTree } from '@/types/tutorial'
import { migratePageTree } from './blockMigrations'

type Props = Record<string, unknown>
const CURRENT = '1.8'
const FILE = '6f1f0c1e-9c6f-4b0e-8a55-0d5f3c2b1a90'

function tree(version: string, type: string, props: Props): PageTree {
  return {
    schema_version: version,
    layout: [
      {
        id: 'b1',
        type,
        grid: { x: 0, y: 0, w: 12, h: 4 },
        display_order: 0,
        visible: true,
        props,
        children: [],
      },
    ],
  } as unknown as PageTree
}

function migrated(version: string, type: string, props: Props): Props {
  const out = migratePageTree(tree(version, type, props))
  expect(out.schema_version).toBe(CURRENT)
  return out.layout[0].props as Props
}

// One block of each type a migration changes: [the version it was saved in,
// type, the old props, the props now].
const CASES: [string, string, Props, Props][] = [
  ['1.0', 'image', { asset_id: 'a1', alt: 'x' }, { asset_id: 'a1', alt: 'x' }],
  // Saved after an earlier release had renamed them:
  ['1.8', 'image', { src: FILE, alt: 'x' }, { asset_id: FILE, alt: 'x' }],
  ['1.8', 'image', { src: 'https://i', alt: 'x' }, { src: 'https://i', alt: 'x' }],
  [
    '1.0',
    'video',
    { source_type: 'external', embed_url: 'https://v' },
    { source_type: 'external', embed_url: 'https://v' },
  ],
  [
    '1.8',
    'video',
    { sourceType: 'external', embedUrl: 'https://v' },
    { source_type: 'external', embed_url: 'https://v' },
  ],
  [
    '1.8',
    'video',
    { sourceType: 'external', source_type: 'asset', asset_id: FILE },
    { source_type: 'asset', asset_id: FILE },
  ],
  [
    '1.8',
    'code_block',
    { lineNumbers: true, showCopy: false, highlightLines: [1], lineHeight: 1.6 },
    { line_numbers: true, copy_button: false, highlight_lines: [1], line_height: 1.6 },
  ],
  [
    '1.0',
    'math_equation',
    { latex: 'E', displayMode: true },
    { latex_source: 'E', display_mode: true },
  ],
  [
    '1.0',
    'math_equation',
    { latex_source: 'E', display: 'inline' },
    { latex_source: 'E', display_mode: false },
  ],
  ['1.0', 'mermaid', { diagram: 'graph TD' }, { diagram_source: 'graph TD' }],
  [
    '1.0',
    'mqtt_chart',
    { broker_id: 'b', chart_type: 'line', window_seconds: 60 },
    { brokerId: 'b', chartType: 'line', windowSeconds: 60 },
  ],
  [
    '1.0',
    'sensor_feed',
    { decimal_places: 2, display_mode: 'table' },
    { decimals: 2, displayMode: 'table' },
  ],
  [
    '1.1',
    'quiz',
    { passScore: 70, showAnswers: true, allowRetry: false },
    { pass_score: 70, show_answers: true, retry: false },
  ],
  ['1.3', 'poll', { showResults: true }, { show_results_after: true }],
  [
    '1.4',
    'tabs',
    { tabs: [], defaultTab: 1, tabStyle: 'pills', children_map: {} },
    { tabs: [], default_tab: 1, tab_style: 'pills' },
  ],
  [
    '1.5',
    'accordion',
    { items: [{ id: 'i1', title: 'One' }], defaultOpen: 0, flush: true },
    { items: [{ id: 'i1', title: 'One', align: 'start', blockIds: [] }], default_open: [] },
  ],
  [
    '1.6',
    'timeline',
    {
      layout: 'left',
      connectorStyle: 'x',
      showDots: true,
      events: [{ color: 'red', date: '2026', description: 'd' }],
    },
    { side: 'start', events: [{ dot_color: 'red', opposite: '2026', body: 'd' }] },
  ],
  ['1.6', 'timeline', { layout: 'right' }, { side: 'end' }],
  ['1.6', 'timeline', { layout: 'alternate' }, {}],
  [
    '1.7',
    'button',
    { actionType: 'url', newTab: true, icon: 'mdi-x', style: 'danger', size: 'lg' },
    {
      action_type: 'url',
      new_tab: true,
      icon_start: 'mdi-x',
      variant: 'elevated',
      color: 'error',
      size: 'large',
    },
  ],
  ['1.7', 'button', { style: 'unknown', size: 'x-large' }, { size: 'x-large' }],
]

describe('migratePageTree', () => {
  it.each(CASES)('from %s: %s', (version, type, before, after) => {
    expect(migrated(version, type, before)).toEqual(after)
  })

  it.each(CASES)('from %s: %s, a second time changes nothing', (version, type, before) => {
    const once = migratePageTree(tree(version, type, before))
    expect(migratePageTree(structuredClone(once))).toEqual(once)
    // An unknown version runs every migration again: already new props survive it.
    expect(
      migratePageTree({ ...structuredClone(once), schema_version: 'unknown' }).layout[0].props,
    ).toEqual(once.layout[0].props)
  })

  it('leaves a tree that a later release saved as it is', () => {
    const later = tree('1.10', 'accordion', { items: [{ id: 'i', blockIds: ['b'] }] })
    expect(migratePageTree(structuredClone(later))).toEqual(later)
  })

  it('upgrades a tree saved at any version, or an unknown one, to the current version', () => {
    for (const version of ['1.0', '1.1', '1.2', '1.3', '1.4', '1.5', '1.6', '1.7', '1.8', '0.1']) {
      const out = migratePageTree(tree(version, 'paragraph', { text: 'Unchanged' }))
      expect(out.schema_version).toBe(CURRENT)
      expect(out.layout[0].props).toEqual({ text: 'Unchanged' })
    }
  })

  it('leaves the tree it was given alone', () => {
    const before = tree('1.0', 'image', { asset_id: 'a1' })
    const copy = structuredClone(before)
    migratePageTree(before)
    expect(before).toEqual(copy)
  })

  it('gives tabs saved as labels their ids', () => {
    const { tabs } = migrated('1.4', 'tabs', { tab_labels: ['First', 'Second'] }) as {
      tabs: Props[]
    }
    expect(tabs.map(t => t.label)).toEqual(['First', 'Second'])
    expect(new Set(tabs.map(t => t.id)).size).toBe(2)
    expect(tabs[0]).toMatchObject({
      align: 'start',
      blockIds: [],
      id: expect.stringMatching(/^tab_/),
    })
  })

  it('gives accordion items without an id or title both', () => {
    const { items } = migrated('1.5', 'accordion', { items: [{}] }) as { items: Props[] }
    expect(items[0]).toEqual({
      id: expect.stringMatching(/^acc_/),
      title: '',
      align: 'start',
      blockIds: [],
    })
  })

  it("keeps an accordion's text, as a paragraph in its item", () => {
    const out = migratePageTree(
      tree('1.5', 'accordion', {
        items: [
          { id: 'i1', title: 'One', body: 'First' },
          { title: 'Two', body: ' ' },
        ],
      }),
    ).layout[0]
    const items = (out.props as { items: { blockIds: string[] }[] }).items
    expect(out.children!.map(c => [c.type, c.props])).toEqual([['paragraph', { text: 'First' }]])
    expect(items.map(i => i.blockIds)).toEqual([[out.children![0].id], []])
  })

  it("leaves today's accordion alone in a page marked with the first version", () => {
    const page = tree('1.0', 'accordion', {
      items: [{ id: 'i1', title: 'One', blockIds: ['c1'] }],
      multiple: true,
    })
    page.layout[0].children = [{ ...page.layout[0], id: 'c1', type: 'video' } as never]
    page.layout[0].children[0].props = { sourceType: 'asset' } as never
    const out = migratePageTree(page).layout[0]
    expect(out.props).toEqual(page.layout[0].props)
    // Blocks inside it get their names back too
    expect(out.children!.map(c => [c.id, c.props])).toEqual([['c1', { source_type: 'asset' }]])
  })

  it('turns the hero title and subtitle styles into text settings', () => {
    const props = migrated('1.2', 'hero', {
      title: 'Hello',
      titleStyle: {
        fontFamily: 'Inter',
        fontWeight: '700',
        color: '#111',
        textDecoration: 'none',
        fontSize: '40px',
        lineHeight: '1.2',
        letterSpacing: '1px',
        textAlign: 'center',
        margin: '1px',
        marginTop: '2px',
        marginRight: '3px',
        marginBottom: '4px',
        marginLeft: '5px',
        padding: '6px',
        paddingTop: '7px',
        paddingRight: '8px',
        paddingBottom: '9px',
        paddingLeft: '10px',
        width: '50%',
        maxWidth: '600px',
        backgroundColor: '#eee',
        borderRadius: '4px',
        opacity: '0.5',
      },
      subtitleStyle: {},
    })
    expect(props).toEqual({
      title: 'Hello',
      titleConfig: {
        typography: {
          fontFamily: 'Inter',
          fontWeight: '700',
          color: '#111',
          textDecoration: 'none',
          fontSize: { desktop: '40px' },
          lineHeight: { desktop: '1.2' },
          letterSpacing: { desktop: '1px' },
          alignment: { desktop: 'center' },
        },
        layout: {
          margin: { desktop: '1px' },
          marginTop: '2px',
          marginRight: '3px',
          marginBottom: '4px',
          marginLeft: '5px',
          padding: { desktop: '6px' },
          paddingTop: '7px',
          paddingRight: '8px',
          paddingBottom: '9px',
          paddingLeft: '10px',
          width: { desktop: '50%' },
          maxWidth: { desktop: '600px' },
        },
        appearance: { background: '#eee', borderRadius: '4px', opacity: 0.5 },
      },
      subtitleConfig: {},
    })
  })

  // TPF-13: blocks inside tabs or an accordion are skipped. Only the page’s own
  // blocks are upgraded.
  it.fails('upgrades the blocks inside a container too', () => {
    const page = tree('1.6', 'tabs', { tabs: [] })
    page.layout[0].children = tree('1.6', 'timeline', { layout: 'left' }).layout
    expect(migratePageTree(page).layout[0].children?.[0].props).toEqual({ side: 'start' })
  })
})
