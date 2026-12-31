// Captions of an uploaded video. They are part of the page, as WebVTT text in
// the video block, so they go through review and versions like everything else.

export const CAPTIONS_MAX_BYTES = 200_000 // hours of speech; a whole page may have 2 MB

/** The languages on offer, by what <track srclang> calls them. */
export const CAPTION_LANGUAGES = [
  { value: 'en', label: 'English' },
  { value: 'es', label: 'Spanish' },
  { value: 'fr', label: 'French' },
  { value: 'nl', label: 'Dutch' },
  { value: 'pt', label: 'Portuguese' },
]

const TIMING =
  /^((?:\d+:)?\d{1,2}:\d{2})[.,](\d{3})\s+-->\s+((?:\d+:)?\d{1,2}:\d{2})[.,](\d{3})(.*)$/

/** A .vtt or .srt file as WebVTT, or null if it is neither. SubRip has the same
 *  lines, with a comma in the times and without the first line. */
export function toWebVtt(file: string): string | null {
  const lines = file
    .replace(/^\uFEFF/, '')
    .replace(/\r\n?/g, '\n')
    .trim()
    .split('\n')
  const isVtt = /^WEBVTT(\s|$)/.test(lines[0])
  let cues = 0
  const out = lines.map(line => {
    const time = TIMING.exec(line.trim())
    if (!time) return line
    cues++
    return `${time[1]}.${time[2]} --> ${time[3]}.${time[4]}${time[5]}`
  })
  if (!cues) return null
  return (isVtt ? out : ['WEBVTT', '', ...out]).join('\n') + '\n'
}

export function countCaptions(vtt: string | undefined): number {
  return vtt?.split('\n').filter(line => TIMING.test(line)).length ?? 0
}
