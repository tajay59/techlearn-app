import type {
  HeroProps, SectionHeadingProps, HeadingProps, ParagraphProps,
  CalloutProps, NoteProps, ImageProps, VideoProps, TableProps,
  PdfViewerProps, DownloadProps, CodeBlockProps, MermaidProps,
  MathEquationProps, HtmlEmbedProps, ButtonProps, QuizProps, PollProps,
  TabsProps, AccordionProps, TimelineProps, MqttChartProps, MqttValueProps,
  MqttGaugeProps, SensorFeedProps, SimulationProps, CarouselProps,
  FlashcardDeckProps,
  ProcedureProps,
  ImageHotspotProps,
  ComparisonTableProps,
  AnnotatedCodeProps,
  SerialMonitorProps,
} from '@/types/blocks'

export type TutorialStatus = 'draft' | 'in_review' | 'approved' | 'published' | 'archived'

export interface BlockStyle {
  width?: string
  height?: string
  minHeight?: string
  fontFamily?: string
  fontSize?: string
  color?: string
  fontWeight?: string
  backgroundColor?: string
  backgroundImage?: string
  backgroundSize?: string
  backgroundPosition?: string
  borderRadius?: string
  borderTopLeftRadius?: string
  borderTopRightRadius?: string
  borderBottomRightRadius?: string
  borderBottomLeftRadius?: string
  border?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  padding?: string
  paddingTop?: string
  paddingRight?: string
  paddingBottom?: string
  paddingLeft?: string
  margin?: string
  marginTop?: string
  marginRight?: string
  marginBottom?: string
  marginLeft?: string
  display?: string
  flexDirection?: string
  flexWrap?: string
  justifyContent?: string
  alignItems?: string
  alignContent?: string
  gap?: string
  columnGap?: string
  rowGap?: string
  flexGrow?: string
  flexShrink?: string
  flexBasis?: string
  alignSelf?: string
  order?: string
}

export interface ElementStyle {
  fontFamily?: string
  fontSize?: string
  fontWeight?: string
  lineHeight?: string
  letterSpacing?: string
  color?: string
  textAlign?: string
  textDecoration?: string
  backgroundColor?: string
  borderRadius?: string
  borderTopLeftRadius?: string
  borderTopRightRadius?: string
  borderBottomRightRadius?: string
  borderBottomLeftRadius?: string
  border?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  padding?: string
  paddingTop?: string
  paddingRight?: string
  paddingBottom?: string
  paddingLeft?: string
  margin?: string
  marginTop?: string
  marginRight?: string
  marginBottom?: string
  marginLeft?: string
  opacity?: string
  width?: string
  height?: string
  minWidth?: string
  minHeight?: string
  maxWidth?: string
  maxHeight?: string
  display?: string
}

export interface Block<T extends string = string, P = Record<string, unknown>> {
  id: string
  type: T
  grid: { x: number; y: number; w: number; h: number }
  display_order: number
  visible: boolean
  style?: BlockStyle
  props: P
  children: AnyBlock[]
}

export type HeroBlock            = Block<'hero',            HeroProps>
export type SectionHeadingBlock  = Block<'section_heading', SectionHeadingProps>
export type HeadingBlock         = Block<'heading',         HeadingProps>
export type ParagraphBlock       = Block<'paragraph',       ParagraphProps>
export type CalloutBlock         = Block<'callout',         CalloutProps>
export type NoteBlock            = Block<'note',            NoteProps>
export type ImageBlock           = Block<'image',           ImageProps>
export type VideoBlock           = Block<'video',           VideoProps>
export type TableBlock           = Block<'table',           TableProps>
export type PdfViewerBlock       = Block<'pdf_viewer',      PdfViewerProps>
export type DownloadBlock        = Block<'download',        DownloadProps>
export type CodeBlockBlock       = Block<'code_block',      CodeBlockProps>
export type MermaidBlock         = Block<'mermaid',         MermaidProps>
export type MathEquationBlock    = Block<'math_equation',   MathEquationProps>
export type HtmlEmbedBlock       = Block<'html_embed',      HtmlEmbedProps>
export type ButtonBlock          = Block<'button',          ButtonProps>
export type QuizBlock            = Block<'quiz',            QuizProps>
export type PollBlock            = Block<'poll',            PollProps>
export type TabsBlock            = Block<'tabs',            TabsProps>
export type AccordionBlock       = Block<'accordion',       AccordionProps>
export type TimelineBlock        = Block<'timeline',        TimelineProps>
export type MqttChartBlock       = Block<'mqtt_chart',      MqttChartProps>
export type MqttValueBlock       = Block<'mqtt_value',      MqttValueProps>
export type MqttGaugeBlock       = Block<'mqtt_gauge',      MqttGaugeProps>
export type SensorFeedBlock      = Block<'sensor_feed',     SensorFeedProps>
export type SimElectronicsBlock  = Block<'sim_electronics', SimulationProps>
export type SimPhysicsBlock      = Block<'sim_physics',     SimulationProps>
export type SimEmbeddedBlock     = Block<'sim_embedded',    SimulationProps>
export type SimSignalBlock       = Block<'sim_signal',      SimulationProps>
export type SimWeatherBlock      = Block<'sim_weather',     SimulationProps>
export type SimControlBlock      = Block<'sim_control',     SimulationProps>
export type CarouselBlock        = Block<'carousel',        CarouselProps>
export type FlashcardDeckBlock   = Block<'flashcard_deck',  FlashcardDeckProps>
export type ProcedureBlock       = Block<'procedure',       ProcedureProps>
export type ImageHotspotBlock      = Block<'image_hotspot',    ImageHotspotProps>
export type ComparisonTableBlock   = Block<'comparison_table', ComparisonTableProps>
export type AnnotatedCodeBlock     = Block<'annotated_code',   AnnotatedCodeProps>
export type SerialMonitorBlock     = Block<'serial_monitor',   SerialMonitorProps>

export type AnyBlock =
  | HeroBlock | SectionHeadingBlock | HeadingBlock | ParagraphBlock
  | CalloutBlock | NoteBlock | ImageBlock | VideoBlock | TableBlock
  | PdfViewerBlock | DownloadBlock | CodeBlockBlock | MermaidBlock
  | MathEquationBlock | HtmlEmbedBlock | ButtonBlock | QuizBlock
  | PollBlock | TabsBlock | AccordionBlock | TimelineBlock
  | MqttChartBlock | MqttValueBlock | MqttGaugeBlock | SensorFeedBlock
  | SimElectronicsBlock | SimPhysicsBlock | SimEmbeddedBlock
  | SimSignalBlock | SimWeatherBlock | SimControlBlock
  | CarouselBlock
  | FlashcardDeckBlock
  | ProcedureBlock
  | ImageHotspotBlock
  | ComparisonTableBlock
  | AnnotatedCodeBlock
  | SerialMonitorBlock
  | Block<string, Record<string, unknown>>

export interface PageTree {
  schema_version: string
  canvas_max_width?: string
  layout: AnyBlock[]
}

export interface TutorialTheme {
  heading_font?: string | null
  body_font?: string | null
}

export type TutorialDifficulty = 'beginner' | 'intermediate' | 'advanced'

export interface Tutorial {
  id: string
  slug: string
  title: string
  subtitle: string
  description: string
  category: string
  tags: string[]
  author_id: string
  author_name: string | null
  status: TutorialStatus
  created_at: string
  updated_at: string
  published_at: string | null
  metadata?: {
    difficulty?: TutorialDifficulty | null
    read_time_minutes?: number
    seo_title?: string
    seo_description?: string
  }
  theme?: TutorialTheme | null
  /** The version readers see (ADR-0009). */
  published_version_id?: string | null
  /** Review state; not sent on public endpoints. */
  workflow?: TutorialWorkflow | null
}

/** Versions pinned by the review workflow (ADR-0009). */
export interface TutorialWorkflow {
  review_version_id?: string | null
  review_version_number?: number | null
  approved_version_id?: string | null
  approved_version_number?: number | null
  submitted_by?: string | null
  submitted_at?: string | null
  changes_requested_by?: string | null
  changes_requested_at?: string | null
}

export interface Track {
  id: string
  name: string
  slug: string
  color: string
  description: string
  order: number
  tutorial_count: number
}

export interface ResumeProgress {
  tutorial_id: string | null
  slug: string | null
  title: string | null
  category: string | null
  read_percentage: number
  last_block_id: string | null
  last_accessed: string | null
}
