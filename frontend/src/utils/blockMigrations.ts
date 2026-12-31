import type { PageTree, AnyBlock, ElementStyle } from '@/types/tutorial'
import type {
  TextComponentConfig,
  TypographyConfig,
  LayoutConfig,
  AppearanceConfig,
} from '@/types/blocks/textConfig'

type MigrationFn = (tree: PageTree) => PageTree

// Each entry migrates from its key version to the next.
// Keys are the schema_version strings that need upgrading.
const MIGRATIONS: Record<string, MigrationFn> = {
  // '1.0' → '1.1': settings renamed since. Pictures, videos and code keep their
  // names, which are today's (currentNames below).
  '1.0': tree => {
    const layout = tree.layout.map(block => {
      if (block.type === 'math_equation') {
        const p = block.props as Record<string, unknown>
        const migrated: Record<string, unknown> = { ...p }
        // old drawer wrote 'latex'; canonical is 'latex_source'
        if ('latex' in migrated && !('latex_source' in migrated)) {
          migrated.latex_source = migrated.latex
          delete migrated.latex
        }
        // old drawer wrote 'displayMode'; canonical is 'display_mode'
        if ('displayMode' in migrated && !('display_mode' in migrated)) {
          migrated.display_mode = migrated.displayMode
          delete migrated.displayMode
        }
        // palette wrote 'display: block'; convert to display_mode boolean
        if ('display' in migrated && !('display_mode' in migrated)) {
          migrated.display_mode = migrated.display === 'block'
          delete migrated.display
        }
        return { ...block, props: migrated }
      }
      if (block.type === 'mermaid') {
        const p = block.props as Record<string, unknown>
        const migrated: Record<string, unknown> = { ...p }
        if ('diagram' in migrated && !('diagram_source' in migrated)) {
          migrated.diagram_source = migrated.diagram
          delete migrated.diagram
        }
        return { ...block, props: migrated }
      }
      if (['mqtt_chart', 'mqtt_value', 'mqtt_gauge', 'sensor_feed'].includes(block.type)) {
        const p = block.props as Record<string, unknown>
        const migrated: Record<string, unknown> = { ...p }
        if ('broker_id' in migrated && !('brokerId' in migrated)) {
          migrated.brokerId = migrated.broker_id
          delete migrated.broker_id
        }
        if ('chart_type' in migrated && !('chartType' in migrated)) {
          migrated.chartType = migrated.chart_type
          delete migrated.chart_type
        }
        if ('window_seconds' in migrated && !('windowSeconds' in migrated)) {
          migrated.windowSeconds = migrated.window_seconds
          delete migrated.window_seconds
        }
        if ('decimal_places' in migrated && !('decimals' in migrated)) {
          migrated.decimals = migrated.decimal_places
          delete migrated.decimal_places
        }
        if ('display_mode' in migrated && !('displayMode' in migrated)) {
          migrated.displayMode = migrated.display_mode
          delete migrated.display_mode
        }
        return { ...block, props: migrated }
      }
      return block
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.1' }
  },

  // '1.1' → '1.2': migrate quiz camelCase props to snake_case
  '1.1': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'quiz') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }
      if ('passScore' in migrated && !('pass_score' in migrated)) {
        migrated.pass_score = migrated.passScore
        delete migrated.passScore
      }
      if ('showAnswers' in migrated && !('show_answers' in migrated)) {
        migrated.show_answers = migrated.showAnswers
        delete migrated.showAnswers
      }
      if ('allowRetry' in migrated && !('retry' in migrated)) {
        migrated.retry = migrated.allowRetry
        delete migrated.allowRetry
      }
      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.2' }
  },

  // '1.2' → '1.3': migrate flat titleStyle/subtitleStyle to TextComponentConfig
  '1.2': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'hero') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }

      if (p.titleStyle && !p.titleConfig) {
        migrated.titleConfig = elementStyleToTextConfig(p.titleStyle as ElementStyle)
        delete migrated.titleStyle
      }
      if (p.subtitleStyle && !p.subtitleConfig) {
        migrated.subtitleConfig = elementStyleToTextConfig(p.subtitleStyle as ElementStyle)
        delete migrated.subtitleStyle
      }

      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.3' }
  },

  // '1.3' → '1.4': migrate poll camelCase props to snake_case
  '1.3': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'poll') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }
      if ('showResults' in migrated && !('show_results_after' in migrated)) {
        migrated.show_results_after = migrated.showResults
        delete migrated.showResults
      }
      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.4' }
  },

  // '1.4' → '1.5': migrate tabs flat structure (tab_labels/defaultTab/tabStyle) to new TabItem[] structure
  '1.4': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'tabs') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }

      if (Array.isArray(migrated.tab_labels) && !migrated.tabs) {
        migrated.tabs = (migrated.tab_labels as string[]).map(label => ({
          id: `tab_${Math.random().toString(36).slice(2, 10)}`,
          label,
          align: 'start',
          blockIds: [],
        }))
        delete migrated.tab_labels
      }
      if ('defaultTab' in migrated && !('default_tab' in migrated)) {
        migrated.default_tab = migrated.defaultTab
        delete migrated.defaultTab
      }
      if ('tabStyle' in migrated && !('tab_style' in migrated)) {
        migrated.tab_style = migrated.tabStyle
        delete migrated.tabStyle
      }
      delete migrated.children_map

      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.5' }
  },

  // '1.5' → '1.6': accordion items hold blocks instead of a text. An item's text
  // becomes a paragraph; an item that has its blocks already stays as it is.
  '1.5': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'accordion') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }
      const children = [...(block.children ?? [])]

      if (Array.isArray(migrated.items)) {
        migrated.items = (migrated.items as any[]).map(item => {
          if (Array.isArray(item.blockIds)) return item
          const blockIds: string[] = []
          const text = item.body ?? item.content
          if (typeof text === 'string' && text.trim()) {
            const child = paragraph(text, children.length)
            children.push(child)
            blockIds.push(child.id)
          }
          return {
            id: item.id ?? `acc_${Math.random().toString(36).slice(2, 10)}`,
            title: item.title ?? '',
            align: 'start',
            blockIds,
          }
        })
      }
      // camelCase → snake_case
      if ('defaultOpen' in migrated && !('default_open' in migrated)) {
        migrated.default_open = []
        delete migrated.defaultOpen
      }
      delete migrated.flush

      return { ...block, props: migrated, children }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.6' }
  },

  // '1.6' → '1.7': migrate timeline old props to new Vuetify-aligned shape
  '1.6': tree => {
    const layout = tree.layout.map(block => {
      if (block.type !== 'timeline') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }

      // layout → side
      if ('layout' in migrated && !('side' in migrated)) {
        if (migrated.layout === 'left') migrated.side = 'start'
        else if (migrated.layout === 'right') migrated.side = 'end'
        // 'alternate' → no side prop (Vuetify default)
        delete migrated.layout
      }
      delete migrated.connectorStyle
      delete migrated.showDots

      // Migrate event fields: color → dot_color, date → opposite, description → body
      if (Array.isArray(migrated.events)) {
        migrated.events = (migrated.events as any[]).map(ev => {
          const e: Record<string, unknown> = { ...ev }
          if ('color' in e && !('dot_color' in e)) {
            e.dot_color = e.color
            delete e.color
          }
          if ('date' in e && !('opposite' in e)) {
            e.opposite = e.date
            delete e.date
          }
          if ('description' in e && !('body' in e)) {
            e.body = e.description
            delete e.description
          }
          return e
        })
      }

      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.7' }
  },

  // '1.7' → '1.8': migrate button camelCase + legacy style prop to Vuetify VBtn props
  '1.7': tree => {
    const STYLE_MAP: Record<string, { variant: string; color: string }> = {
      primary: { variant: 'elevated', color: 'primary' },
      secondary: { variant: 'tonal', color: 'primary' },
      outline: { variant: 'outlined', color: 'primary' },
      ghost: { variant: 'text', color: 'primary' },
      danger: { variant: 'elevated', color: 'error' },
    }
    const SIZE_MAP: Record<string, string> = { sm: 'small', md: 'default', lg: 'large' }

    const layout = tree.layout.map(block => {
      if (block.type !== 'button') return block
      const p = block.props as Record<string, unknown>
      const migrated: Record<string, unknown> = { ...p }

      if ('actionType' in migrated && !('action_type' in migrated)) {
        migrated.action_type = migrated.actionType
        delete migrated.actionType
      }
      if ('newTab' in migrated && !('new_tab' in migrated)) {
        migrated.new_tab = migrated.newTab
        delete migrated.newTab
      }
      if ('icon' in migrated && !('icon_start' in migrated)) {
        migrated.icon_start = migrated.icon
        delete migrated.icon
      }
      if ('style' in migrated && !('variant' in migrated)) {
        const mapped = STYLE_MAP[migrated.style as string]
        if (mapped) {
          migrated.variant = mapped.variant
          migrated.color = mapped.color
        }
        delete migrated.style
      }
      if ('size' in migrated) {
        const mapped = SIZE_MAP[migrated.size as string]
        if (mapped) migrated.size = mapped
      }

      return { ...block, props: migrated }
    })
    return { ...tree, layout: layout as AnyBlock[], schema_version: '1.8' }
  },
}

function paragraph(text: string, order: number): AnyBlock {
  return {
    id: crypto.randomUUID(),
    type: 'paragraph',
    grid: { x: 0, y: 0, w: 12, h: 4 },
    display_order: order,
    visible: true,
    props: { text },
    children: [],
  } as unknown as AnyBlock
}

// The first step above once renamed these the other way, to names nothing reads,
// and pages were saved like that: a picture's address was its bare ID, a video
// had no source. So every page is put right, whatever its version.
const RENAMED_BACK: Record<string, Record<string, string>> = {
  video: { sourceType: 'source_type', embedUrl: 'embed_url' },
  code_block: {
    lineNumbers: 'line_numbers',
    showCopy: 'copy_button',
    highlightLines: 'highlight_lines',
    lineHeight: 'line_height',
  },
}
const FILE_ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i

function currentNames(block: AnyBlock): AnyBlock {
  const props = { ...(block.props as Record<string, unknown>) }
  let changed = false
  for (const [from, to] of Object.entries(RENAMED_BACK[block.type] ?? {})) {
    if (!(from in props)) continue
    if (!(to in props)) props[to] = props[from]
    delete props[from]
    changed = true
  }
  if (block.type === 'image' && !props.asset_id && FILE_ID.test(String(props.src ?? ''))) {
    props.asset_id = props.src
    delete props.src
    changed = true
  }
  const children = block.children?.map(currentNames)
  if (children?.some((child, i) => child !== block.children![i]))
    return { ...block, props, children } as AnyBlock
  return changed ? ({ ...block, props } as AnyBlock) : block
}

// Maps a flat ElementStyle (legacy titleStyle/subtitleStyle) to the new TextComponentConfig shape.
function elementStyleToTextConfig(s: ElementStyle): TextComponentConfig {
  const typography: TypographyConfig = {}
  const layout: LayoutConfig = {}
  const appearance: AppearanceConfig = {}

  if (s.fontFamily) typography.fontFamily = s.fontFamily
  if (s.fontWeight) typography.fontWeight = s.fontWeight
  if (s.color) typography.color = s.color
  if (s.textDecoration) typography.textDecoration = s.textDecoration
  if (s.fontSize) typography.fontSize = { desktop: s.fontSize }
  if (s.lineHeight) typography.lineHeight = { desktop: s.lineHeight }
  if (s.letterSpacing) typography.letterSpacing = { desktop: s.letterSpacing }
  if (s.textAlign) typography.alignment = { desktop: s.textAlign as any }

  if (s.margin) layout.margin = { desktop: s.margin }
  if (s.marginTop) layout.marginTop = s.marginTop
  if (s.marginRight) layout.marginRight = s.marginRight
  if (s.marginBottom) layout.marginBottom = s.marginBottom
  if (s.marginLeft) layout.marginLeft = s.marginLeft
  if (s.padding) layout.padding = { desktop: s.padding }
  if (s.paddingTop) layout.paddingTop = s.paddingTop
  if (s.paddingRight) layout.paddingRight = s.paddingRight
  if (s.paddingBottom) layout.paddingBottom = s.paddingBottom
  if (s.paddingLeft) layout.paddingLeft = s.paddingLeft
  if (s.width) layout.width = { desktop: s.width }
  if (s.maxWidth) layout.maxWidth = { desktop: s.maxWidth }

  if (s.backgroundColor) appearance.background = s.backgroundColor
  if (s.borderRadius) appearance.borderRadius = s.borderRadius
  if (s.opacity != null) appearance.opacity = Number(s.opacity)

  const config: TextComponentConfig = {}
  if (Object.keys(typography).length) config.typography = typography
  if (Object.keys(layout).length) config.layout = layout
  if (Object.keys(appearance).length) config.appearance = appearance
  return config
}

const VERSION_ORDER = ['1.0', '1.1', '1.2', '1.3', '1.4', '1.5', '1.6', '1.7', '1.8']
const CURRENT_VERSION = VERSION_ORDER[VERSION_ORDER.length - 1]

const isLater = (version: unknown) =>
  /^\d+\.\d+$/.test(String(version)) &&
  String(version).localeCompare(CURRENT_VERSION, 'en', { numeric: true }) > 0

export function migratePageTree(tree: PageTree): PageTree {
  // Saved by a later release, before a rollback: the steps below would undo it.
  if (isLater(tree.schema_version)) return tree
  let current = tree
  let idx = VERSION_ORDER.indexOf(current.schema_version)
  if (idx === -1) idx = 0 // unknown version — run all migrations

  while (idx < VERSION_ORDER.length - 1) {
    const version = VERSION_ORDER[idx]
    const migrate = MIGRATIONS[version]
    if (migrate) current = migrate(current)
    idx++
  }

  return {
    ...current,
    schema_version: CURRENT_VERSION,
    layout: current.layout.map(currentNames),
  }
}
