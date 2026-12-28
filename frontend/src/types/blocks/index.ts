export type { HeroProps } from './hero'
export type {
  ResponsiveValue,
  BlockBreakpoints,
  SemanticTag,
  TextTransform,
  TextAlignment,
  FontStyle,
  Position,
  Overflow,
  BlendMode,
  EntranceAnimationType,
  AnimationDirection,
  AnimationTrigger,
  AnimationEasing,
  HoverAnimationType,
  TextShadow,
  TextStroke,
  EntranceAnimation,
  HoverAnimation,
  TextContentConfig,
  TypographyConfig,
  LayoutConfig,
  AppearanceConfig,
  AnimationConfig,
  VisibilityConfig,
  AccessibilityConfig,
  TextComponentConfig,
  Breakpoint,
} from './textConfig'
export {
  VARIABLE_FONT_AXES,
  DEFAULT_BREAKPOINTS,
  getVariableAxes,
  resolveResponsive,
} from './textConfig'

// ── Content ───────────────────────────────────────────────────────────────────

export interface SectionHeadingProps {
  number?: string
  text?: string
  level?: 'h2' | 'h3' | 'h4'
}

export interface HeadingProps {
  text?: string
  level?: 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6'
  alignment?: 'left' | 'center' | 'right'
}

export interface ParagraphProps {
  text?: string
  alignment?: 'left' | 'center' | 'right' | 'justify'
}

export interface CalloutProps {
  variant?: 'note' | 'info' | 'warning' | 'danger' | 'success' | 'tip'
  header?: string
  body?: string
}

export interface NoteProps {
  variant?: 'note' | 'info' | 'warning' | 'danger' | 'success' | 'tip'
  badge?: string
  subtitle?: string
  body?: string
}

export interface ImageProps {
  src?: string
  alt?: string
  caption?: string
  width?: string
  height?: string
  fit?: 'contain' | 'cover' | 'fill' | 'none'
  rounded?: boolean
}

export interface VideoProps {
  sourceType?: 'external' | 'asset'
  embedUrl?: string
  assetSrc?: string
  caption?: string
  /** WebVTT, for an uploaded video */
  captions?: string
  captionsLanguage?: string
  autoplay?: boolean
  controls?: boolean
  loop?: boolean
  muted?: boolean
}

export interface TableColumn {
  key: string
  label: string
  width?: string
  align?: 'left' | 'center' | 'right'
  sortable?: boolean
}

export interface TableProps {
  caption?: string
  sortable?: boolean
  striped?: boolean
  bordered?: boolean
  compact?: boolean
  columns?: TableColumn[]
  rows?: Array<Record<string, unknown>>
  headerBg?: string
  headerColor?: string
  fixedHeader?: boolean
  tableHeight?: string
  multiSort?: boolean
  searchable?: boolean
  itemsPerPage?: number
}

export interface PdfViewerProps {
  assetId?: string
  src?: string
  initialPage?: number
  height?: string
  fillContainer?: boolean
  zoom?: number
  showToolbar?: boolean
  allowDownload?: boolean
  caption?: string
}

export interface DownloadProps {
  assetId?: string
  src?: string
  label?: string
  description?: string
  filename?: string
  sizeHint?: string
}

// ── Technical ─────────────────────────────────────────────────────────────────

export interface CodeBlockProps {
  language?: string
  theme?: string
  code?: string
  filename?: string
  highlightLines?: string
  lineHeight?: string
  fontSize?: string
  lineNumbers?: boolean
  showCopy?: boolean
  wrap?: boolean
}

export interface MermaidProps {
  diagram_source?: string
  caption?: string
  theme?: 'neutral' | 'default' | 'dark' | 'forest' | 'base'
}

export interface MathEquationProps {
  latex_source?: string
  display_mode?: boolean
  caption?: string
}

export interface HtmlEmbedProps {
  html?: string
  css?: string
  js?: string
  height?: string
}

// ── Interactive ───────────────────────────────────────────────────────────────

export interface ButtonProps {
  label?: string
  action_type?: 'url' | 'download' | 'scroll'
  url?: string
  new_tab?: boolean
  variant?: 'elevated' | 'flat' | 'tonal' | 'outlined' | 'text' | 'plain'
  color?: string
  size?: 'x-small' | 'small' | 'default' | 'large' | 'x-large'
  rounded?: string
  icon_start?: string
  icon_end?: string
  block?: boolean
  alignment?: 'left' | 'center' | 'right'
  elevation?: number
}

export interface QuizOption {
  id: string
  text: string
  correct?: boolean
}

export interface QuizQuestion {
  id: string
  question_text: string
  type: 'single' | 'multiple'
  options: QuizOption[]
  explanation?: string
}

export interface QuizProps {
  title?: string
  pass_score?: number
  show_answers?: boolean
  retry?: boolean
  randomise?: boolean
  questions?: QuizQuestion[]
}

export interface PollProps {
  question?: string
  options?: string[]
  /** The same options with the IDs that votes are counted by (utils/poll.ts). */
  choices?: { id: string; text: string }[]
  multiple?: boolean
  results_visibility?: 'everyone' | 'voters' | 'nobody'
  /** What results_visibility replaces; still written for the previous release. */
  show_results_after?: boolean
}

export interface TabItem {
  id: string
  label: string
  align?: 'start' | 'center' | 'end'
  blockIds: string[]
}

export interface TabsProps {
  tabs?: TabItem[]
  default_tab?: number
  tab_style?: 'underline' | 'pills' | 'boxed'
  min_height?: string
}

export interface AccordionItem {
  id: string
  title: string
  align?: 'start' | 'center' | 'end'
  blockIds: string[]
}

export interface AccordionProps {
  items?: AccordionItem[]
  multiple?: boolean
  default_open?: string[]
}

export interface TimelineEvent {
  id: string
  title?: string
  body?: string
  opposite?: string
  dot_color?: string
  dot_size?: 'x-small' | 'small' | 'default' | 'large' | 'x-large'
  fill_dot?: boolean
  icon?: string
  hide_dot?: boolean
}

export interface TimelineProps {
  events?: TimelineEvent[]
  direction?: 'vertical' | 'horizontal'
  side?: 'start' | 'end'
  align?: 'center' | 'start'
  density?: 'default' | 'compact' | 'comfortable'
  truncate_line?: 'start' | 'end' | 'both'
  line_inset?: number
  line_color?: string
  card_style?: 'plain' | 'card' | 'alert' | 'colored-card'
}

// ── MQTT / Telemetry ──────────────────────────────────────────────────────────

export interface ThresholdRule {
  value: number
  color: string
  label?: string
}

export interface MqttChartProps {
  brokerId?: string
  topic?: string
  chartType?: 'line' | 'bar' | 'scatter'
  qos?: 0 | 1 | 2
  windowSeconds?: number
  yLabel?: string
  title?: string
  thresholds?: ThresholdRule[]
}

export interface MqttValueProps {
  brokerId?: string
  topic?: string
  label?: string
  unit?: string
  decimals?: number
  thresholds?: ThresholdRule[]
}

export interface MqttGaugeProps {
  brokerId?: string
  topic?: string
  label?: string
  unit?: string
  min?: number
  max?: number
  decimals?: number
  colorLow?: string
  colorMid?: string
  colorHigh?: string
}

export interface SensorFeedProps {
  brokerId?: string
  topics?: string[]
  displayMode?: 'table' | 'cards' | 'list'
  maxMessages?: number
  showTimestamps?: boolean
}

// ── Carousel ──────────────────────────────────────────────────────────────────

export interface CarouselSlide {
  id: string
  assetId?: string
  src?: string
  alt?: string
  caption?: string
  overlayEnabled?: boolean
  authorName?: string
  authorSubtitle?: string
  avatarAssetId?: string
}

export interface CarouselProps {
  slides?: CarouselSlide[]
  direction?: 'horizontal' | 'vertical'
  carouselHeight?: string
  showArrows?: boolean
  showDelimiters?: boolean
  progressBar?: boolean
  progressColor?: string
  cycle?: boolean
  interval?: number
}

// ── Flashcard ─────────────────────────────────────────────────────────────────

export interface FlashCard {
  id: string
  front: string
  back: string
  hint?: string
  tag?: string
}

export interface FlashcardDeckProps {
  cards?: FlashCard[]
  title?: string
  shuffle?: boolean
  show_progress?: boolean
  show_tags?: boolean
}

// ── Step-by-Step Procedure ────────────────────────────────────────────────────

export interface ProcedureStep {
  id: string
  title: string
  body?: string
  callout_type?: 'none' | 'warning' | 'tip' | 'info' | 'danger'
  callout_text?: string
  image_asset_id?: string
  image_caption?: string
}

export interface ProcedureProps {
  title?: string
  steps?: ProcedureStep[]
  numbered?: boolean
  connector?: boolean
  connector_color?: string
  step_color?: string
  step_size?: 'small' | 'default' | 'large'
  density?: 'default' | 'comfortable' | 'compact'
  allow_check_off?: boolean
  require_in_order?: boolean
  show_progress?: boolean
  persist_progress?: boolean
}

// ── Image Hotspot ─────────────────────────────────────────────────────────────

export interface HotspotPin {
  id: string
  x: number // percentage of image width (0–100)
  y: number // percentage of image height (0–100)
  label: string
  description?: string
  color?: string
  image_asset_id?: string
}

export interface ImageHotspotProps {
  asset_id?: string
  src?: string
  alt?: string
  pins?: HotspotPin[]
  pin_style?: 'dot' | 'numbered'
  tooltip_side?: 'top' | 'bottom' | 'auto'
  tooltip_text_config?: import('./textConfig').TextComponentConfig
}

// ── Comparison Table ──────────────────────────────────────────────────────────

export interface ComparisonColumn {
  id: string
  label: string
  subtitle?: string
  image_asset_id?: string
  badge?: string
  badge_color?: string
}

export interface ComparisonCell {
  value: string
  highlight?: 'best' | 'worst' | null
}

export interface ComparisonRow {
  id: string
  label: string
  unit?: string
  cells: ComparisonCell[]
}

export interface ComparisonTableProps {
  title?: string
  title_text_config?: import('./textConfig').TextComponentConfig
  columns?: ComparisonColumn[]
  rows?: ComparisonRow[]
  show_highlight?: boolean
  highlight_best_color?: string
  highlight_worst_color?: string
  sticky_label_col?: boolean
  striped?: boolean
  show_units?: boolean
  header_bg?: string
  header_color?: string
}

// ── Annotated Code ────────────────────────────────────────────────────────────

export interface CodeAnnotation {
  id: string
  line_start: number
  line_end?: number
  label: string
  description?: string
  color: string
}

export interface AnnotatedCodeProps {
  code?: string
  language?: string
  filename?: string
  theme?: string
  line_numbers?: boolean
  annotations?: CodeAnnotation[]
  annotation_style?: 'inline' | 'sidebar'
  line_height?: number
}

// ── Serial Monitor ────────────────────────────────────────────────────────────

export interface SerialLine {
  id: string
  text: string
  delay_ms?: number
  color?: string
}

export interface SerialMonitorProps {
  lines?: SerialLine[]
  baud_rate?: number
  char_delay_ms?: number
  line_delay_ms?: number
  typewriter?: boolean
  cursor_style?: 'block' | 'pipe'
  loop?: boolean
  auto_play?: boolean
  show_toolbar?: boolean
  height?: string
  theme?: 'dark' | 'light' | 'matrix'
  font_size?: number
}

// ── Simulations ───────────────────────────────────────────────────────────────

export type SimulationBlockType =
  'sim_electronics' | 'sim_physics' | 'sim_embedded' | 'sim_signal' | 'sim_weather' | 'sim_control'

export interface SimulationProps {
  /** Older blocks only: the panel's choice was kept here, unread. The block's own `type` is the simulation type. */
  type?: SimulationBlockType
  src?: string
  title?: string
  /** "640px": 200 to 1200 pixels, 480 when unset (utils/simulation.ts). */
  height?: string
  allowFullscreen?: boolean
}
