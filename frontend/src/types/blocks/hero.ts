import type { ElementStyle } from '@/types/tutorial'
import type { TextComponentConfig, BlockBreakpoints } from './textConfig'

export interface HeroProps {
  title?: string
  subtitle?: string
  subtitleVisible?: boolean

  badgeVisible?: boolean
  badgeText?: string
  badgeColor?: string
  badgeDotColor?: string
  badgeBorderWidth?: string
  badgeBorderStyle?: string
  badgeBorderColor?: string
  badgeBorderRadius?: string
  badgeBorderGradient?: string

  ctaVisible?: boolean
  cta_label?: string
  cta_url?: string
  cta_newTab?: boolean

  cta2_label?: string
  cta2_url?: string
  cta2_newTab?: boolean
  cta2Visible?: boolean

  bgType?: 'solid' | 'gradient' | 'image' | 'video'

  bgImage?: string
  bgFit?: 'cover' | 'contain' | 'center'
  bgImageAnimation?: 'none' | 'ken-burns-in' | 'ken-burns-out' | 'drift' | 'pulse'
  overlayColor?: string
  overlayOpacity?: number

  bgVideoAssetId?: string
  bgVideoPosterAssetId?: string
  bgVideoAutoplay?: boolean
  bgVideoMuted?: boolean
  bgVideoLoop?: boolean

  bgGradient?: string
  bgGradientAngle?: number
  bgGradientStops?: Array<{ color: string; position: number }>

  sideImageAssetId?: string
  sideImagePosition?: 'left' | 'right'
  sideImageSize?: string
  sideImageScale?: string
  sideImageObjectPosition?: string
  contentColPadding?: string
  contentColMargin?: string
  sideImagePadding?: string
  sideImageMargin?: string

  ctaDirection?: 'horizontal' | 'vertical'

  contentAlignment?: 'left' | 'center' | 'right'
  minHeight?: string
  contentPadding?: string
  contentGap?: string
  contentJustifyContent?: string
  contentAlignItems?: string
  contentFlexWrap?: string

  borderRadius?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string

  wrapperPadding?: string
  wrapperPaddingTop?: string
  wrapperPaddingRight?: string
  wrapperPaddingBottom?: string
  wrapperPaddingLeft?: string

  wrapperMargin?: string
  wrapperMarginTop?: string
  wrapperMarginRight?: string
  wrapperMarginBottom?: string
  wrapperMarginLeft?: string

  titleStyle?: ElementStyle
  subtitleStyle?: ElementStyle
  ctaStyle?: ElementStyle
  cta2Style?: ElementStyle

  titleConfig?: TextComponentConfig
  subtitleConfig?: TextComponentConfig
  breakpoints?: BlockBreakpoints
}
