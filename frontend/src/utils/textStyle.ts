import type { Breakpoint, TextComponentConfig } from '@/types/blocks/textConfig'
import { resolveResponsive } from '@/types/blocks/textConfig'

/** The CSS of a title's or text's settings (TitleConfigPanel.vue), for one size
 *  of screen: everything that the panel offers. `position` and `zIndex`, which
 *  older pages may have, aren't used: they could lay a text over the page. */
export function textStyle(
  config: TextComponentConfig | undefined,
  at: Breakpoint,
): Record<string, string> {
  if (!config) return {}
  const { typography: t = {}, layout: l = {}, appearance: a = {}, content: c = {} } = config
  const shadow = t.textShadow
  const stroke = t.textStroke
  const axes = Object.entries(t.variableFontAxes ?? {})
  const margin = resolveResponsive(l.margin, at)
  const padding = resolveResponsive(l.padding, at)
  const out: Record<string, string | undefined> = {
    fontFamily: t.fontFamily,
    fontWeight: t.fontWeight,
    color: t.color,
    fontStyle: t.fontStyle,
    textDecoration: t.textDecoration,
    fontSize: resolveResponsive(t.fontSize, at),
    lineHeight: resolveResponsive(t.lineHeight, at),
    letterSpacing: resolveResponsive(t.letterSpacing, at),
    wordSpacing: resolveResponsive(t.wordSpacing, at),
    textAlign: resolveResponsive(t.alignment, at),
    textShadow: shadow && `${shadow.x}px ${shadow.y}px ${shadow.blur}px ${shadow.color}`,
    '-webkit-text-stroke': stroke && `${stroke.width} ${stroke.color}`,
    fontVariationSettings: axes.map(([axis, value]) => `"${axis}" ${value}`).join(', '),
    textTransform: c.textTransform,

    ...(margin
      ? { margin }
      : {
          marginTop: l.marginTop,
          marginRight: l.marginRight,
          marginBottom: l.marginBottom,
          marginLeft: l.marginLeft,
        }),
    ...(padding
      ? { padding }
      : {
          paddingTop: l.paddingTop,
          paddingRight: l.paddingRight,
          paddingBottom: l.paddingBottom,
          paddingLeft: l.paddingLeft,
        }),
    width: resolveResponsive(l.width, at),
    height: resolveResponsive(l.height, at),
    minWidth: l.minWidth,
    maxWidth: resolveResponsive(l.maxWidth, at) || c.maxWidth,
    minHeight: l.minHeight,
    maxHeight: resolveResponsive(l.maxHeight, at),
    overflow: l.overflow,

    background: a.background,
    borderWidth: a.borderWidth,
    borderStyle: a.borderStyle,
    borderColor: a.borderColor,
    borderRadius: a.borderRadius,
    borderTopLeftRadius: a.borderTopLeftRadius,
    borderTopRightRadius: a.borderTopRightRadius,
    borderBottomRightRadius: a.borderBottomRightRadius,
    borderBottomLeftRadius: a.borderBottomLeftRadius,
    // Stored as a percentage
    opacity: a.opacity === undefined ? undefined : String(a.opacity / 100),
    mixBlendMode: a.blendMode,
  }
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v)) as Record<string, string>
}
