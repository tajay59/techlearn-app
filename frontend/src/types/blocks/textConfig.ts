// ── Responsive wrapper ────────────────────────────────────────────────────────

/** Wraps any style value so it can vary per breakpoint. */
export type ResponsiveValue<T> = {
  desktop?: T
  tablet?: T
  mobile?: T
}

/** Per-block breakpoint thresholds (px). Values are max-widths. */
export interface BlockBreakpoints {
  /** Max-width that is still considered "tablet". Default: 1280. */
  tablet?: number
  /** Max-width that is still considered "mobile". Default: 768. */
  mobile?: number
}

// ── Literal type aliases ──────────────────────────────────────────────────────

export type SemanticTag      = 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6' | 'p' | 'span'
export type TextTransform    = 'none' | 'uppercase' | 'lowercase' | 'capitalize'
export type TextAlignment    = 'left' | 'center' | 'right' | 'justify'
export type FontStyle        = 'normal' | 'italic' | 'oblique'
export type Position         = 'static' | 'relative' | 'absolute' | 'fixed' | 'sticky'
export type Overflow         = 'visible' | 'hidden' | 'scroll' | 'auto'
export type BlendMode        =
  | 'normal' | 'multiply' | 'screen' | 'overlay'
  | 'darken'  | 'lighten'  | 'color-dodge' | 'color-burn'
  | 'hard-light' | 'soft-light' | 'difference' | 'exclusion'
  | 'hue' | 'saturation' | 'color' | 'luminosity'

export type EntranceAnimationType = 'none' | 'fade' | 'slide' | 'zoom' | 'blur' | 'rotate'
export type AnimationDirection    = 'up' | 'down' | 'left' | 'right'
export type AnimationTrigger      = 'onLoad' | 'onScroll'
export type AnimationEasing       =
  | 'ease' | 'ease-in' | 'ease-out' | 'ease-in-out'
  | 'linear' | 'spring' | 'bounce'
export type HoverAnimationType    = 'none' | 'lift' | 'glow' | 'scale' | 'underline'

// ── Compound value types ──────────────────────────────────────────────────────

export interface TextShadow {
  x: number
  y: number
  blur: number
  color: string
}

export interface TextStroke {
  width: string
  color: string
}

export interface EntranceAnimation {
  type?: EntranceAnimationType
  direction?: AnimationDirection
  /** Seconds before animation starts. */
  delay?: number
  /** Seconds for the animation to complete. */
  duration?: number
  easing?: AnimationEasing
  trigger?: AnimationTrigger
}

export interface HoverAnimation {
  type?: HoverAnimationType
  /** Seconds for the hover transition. */
  duration?: number
}

// ── Section interfaces ────────────────────────────────────────────────────────

/** Basic: text, tag, transform, max-width. */
export interface TextContentConfig {
  text?: string
  semanticTag?: SemanticTag
  textTransform?: TextTransform
  /** CSS max-width value applied to the element wrapper (e.g. "600px", "100%"). */
  maxWidth?: string
}

/**
 * All font and text-styling controls.
 * Responsive fields carry a value per breakpoint; scalar fields apply globally.
 */
export interface TypographyConfig {
  // ── Basic ─────────────────────────────────────────────────────────────────
  fontFamily?: string
  fontWeight?: string
  color?: string
  fontSize?: ResponsiveValue<string>
  lineHeight?: ResponsiveValue<string>
  letterSpacing?: ResponsiveValue<string>
  alignment?: ResponsiveValue<TextAlignment>

  // ── Advanced ──────────────────────────────────────────────────────────────
  fontStyle?: FontStyle
  textDecoration?: string
  wordSpacing?: ResponsiveValue<string>
  textShadow?: TextShadow
  textStroke?: TextStroke
  /**
   * Variable font axes keyed by axis tag, e.g. { wght: 350 }.
   * Only meaningful for variable fonts (Geist, Inter, Caveat, JetBrains Mono).
   */
  variableFontAxes?: Record<string, number>
}

/** Spacing, sizing, and positioning controls. */
export interface LayoutConfig {
  // ── Basic ─────────────────────────────────────────────────────────────────
  margin?: ResponsiveValue<string>
  marginTop?: string
  marginRight?: string
  marginBottom?: string
  marginLeft?: string
  padding?: ResponsiveValue<string>
  paddingTop?: string
  paddingRight?: string
  paddingBottom?: string
  paddingLeft?: string
  width?: ResponsiveValue<string>

  // ── Advanced ──────────────────────────────────────────────────────────────
  height?: ResponsiveValue<string>
  minWidth?: string
  maxWidth?: ResponsiveValue<string>
  minHeight?: string
  maxHeight?: ResponsiveValue<string>
  position?: Position
  zIndex?: number
  overflow?: Overflow
}

/** Visual decoration controls. Entirely advanced — hidden in Basic mode. */
export interface AppearanceConfig {
  background?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  /** Shorthand — used when all four corners are equal. */
  borderRadius?: string
  borderTopLeftRadius?: string
  borderTopRightRadius?: string
  borderBottomRightRadius?: string
  borderBottomLeftRadius?: string
  /** 0–100 percentage. */
  opacity?: number
  blendMode?: BlendMode
}

/** GSAP animation controls. Entirely advanced — animations only run outside edit mode. */
export interface AnimationConfig {
  entrance?: EntranceAnimation
  hover?: HoverAnimation
}

/** Per-breakpoint hide/show toggles. */
export interface VisibilityConfig {
  hideOnDesktop?: boolean
  hideOnTablet?: boolean
  hideOnMobile?: boolean
}

/** ARIA and semantic accessibility controls. */
export interface AccessibilityConfig {
  ariaLabel?: string
  role?: string
}

// ── Top-level config ──────────────────────────────────────────────────────────

/**
 * Complete configuration for a text component (title or subtitle).
 * All sections are optional so partial configs are valid at every stage.
 */
export interface TextComponentConfig {
  content?:       TextContentConfig
  typography?:    TypographyConfig
  layout?:        LayoutConfig
  appearance?:    AppearanceConfig
  interaction?:   AnimationConfig
  responsive?:    VisibilityConfig
  accessibility?: AccessibilityConfig
}

// ── Variable font registry ────────────────────────────────────────────────────

/**
 * Maps font family names to the variable axes they expose.
 * Axis values are [min, max, default] tuples.
 */
export const VARIABLE_FONT_AXES: Record<string, Record<string, [number, number, number]>> = {
  'Inter':           { wght: [100, 900, 400] },
  'Inter Tight':     { wght: [100, 900, 400] },
  'Geist':           { wght: [100, 900, 400] },
  'Caveat':          { wght: [400, 700, 400] },
  'JetBrains Mono':  { wght: [100, 800, 400] },
}

/** Returns the variable axes for a given font, or null if it is not variable. */
export function getVariableAxes(fontFamily: string): Record<string, [number, number, number]> | null {
  return VARIABLE_FONT_AXES[fontFamily] ?? null
}

// ── Responsive resolution ─────────────────────────────────────────────────────

export const DEFAULT_BREAKPOINTS: Required<BlockBreakpoints> = {
  tablet: 1280,
  mobile: 768,
}

export type Breakpoint = 'desktop' | 'tablet' | 'mobile'

/**
 * Resolves a responsive value for a given breakpoint with inheritance.
 * Inheritance chain: mobile → tablet → desktop.
 * Returns undefined if no value is set at any level.
 */
export function resolveResponsive<T>(
  value: ResponsiveValue<T> | undefined,
  breakpoint: Breakpoint,
): T | undefined {
  if (!value) return undefined
  if (breakpoint === 'mobile')  return value.mobile  ?? value.tablet  ?? value.desktop
  if (breakpoint === 'tablet')  return value.tablet  ?? value.desktop
  return value.desktop
}
