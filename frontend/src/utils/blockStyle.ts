import type { BlockStyle } from '@/types/tutorial'

// What a block's style may set: the builder's own settings, nothing else.
// tutorial-svc drops the same names on save (models/block_style.py); this one
// is for pages stored before that. tests/contracts/block-style.json keeps the
// two in step.
const NAMES: Record<keyof BlockStyle, true> = {
  width: true,
  height: true,
  minHeight: true,
  fontFamily: true,
  fontSize: true,
  color: true,
  fontWeight: true,
  backgroundColor: true,
  backgroundImage: true,
  backgroundSize: true,
  backgroundPosition: true,
  borderRadius: true,
  borderTopLeftRadius: true,
  borderTopRightRadius: true,
  borderBottomRightRadius: true,
  borderBottomLeftRadius: true,
  border: true,
  borderWidth: true,
  borderStyle: true,
  borderColor: true,
  padding: true,
  paddingTop: true,
  paddingRight: true,
  paddingBottom: true,
  paddingLeft: true,
  margin: true,
  marginTop: true,
  marginRight: true,
  marginBottom: true,
  marginLeft: true,
  display: true,
  flexDirection: true,
  flexWrap: true,
  justifyContent: true,
  alignItems: true,
  alignContent: true,
  gap: true,
  columnGap: true,
  rowGap: true,
  flexGrow: true,
  flexShrink: true,
  flexBasis: true,
  alignSelf: true,
  order: true,
}

export const BLOCK_STYLE_NAMES = Object.keys(NAMES)

/** The parts of a block's style that count, without the empty ones. */
export function blockStyle(style: unknown): Record<string, string> {
  return Object.fromEntries(
    Object.entries(style ?? {}).filter(
      ([name, value]) =>
        BLOCK_STYLE_NAMES.includes(name) &&
        (typeof value === 'number' || (typeof value === 'string' && value !== '')),
    ),
  )
}
