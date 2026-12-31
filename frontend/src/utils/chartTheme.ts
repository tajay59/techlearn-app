import { tokenChanges } from '@/utils/cssColour'

/** The colours of a chart's series, in order (design brief 8.2). */
const SERIES = ['--brand-primary', '--chart-2', '--chart-3', '--chart-4', '--chart-5', '--chart-6']

/** The token of the nth series' colour; the brand's is only for the first. */
export const seriesColor = (n: number): string =>
  `var(${SERIES[n === 0 ? 0 : 1 + ((n - 1) % (SERIES.length - 1))]})`

/** A colour ECharts can use: it can't read CSS variables, so they are looked up. */
export function chartColor(value: string | undefined, fallback: string): string {
  // Read, so that a chart's option is made again when the tokens change
  void tokenChanges.value
  const name = value && /^var\(\s*(--[\w-]+)/.exec(value)?.[1]
  const found = name
    ? getComputedStyle(document.documentElement).getPropertyValue(name).trim()
    : value
  if (found) return found
  return fallback === value ? '' : chartColor(fallback, fallback)
}

/**
 * ECharts' theme, from the design tokens where the chart is (design brief 5.3
 * and 8). One function serves light and dark: the tokens differ, not the theme.
 */
export function chartTheme(el: Element) {
  const style = getComputedStyle(el)
  const token = (name: string) => style.getPropertyValue(name).trim()
  const muted = token('--b-muted')
  const border = token('--b-border')
  const label = { color: muted, fontFamily: token('--font-mono'), fontSize: 11 }
  const axis = {
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: label,
    nameTextStyle: { color: muted, fontSize: 11 },
  }
  return {
    color: SERIES.map(token),
    backgroundColor: 'transparent',
    textStyle: { fontFamily: token('--font-sans') },
    legend: { textStyle: { color: muted, fontSize: 11 } },
    timeAxis: { ...axis, splitLine: { show: false } },
    valueAxis: { ...axis, splitLine: { lineStyle: { color: border } } },
    tooltip: {
      backgroundColor: token('--b-card'),
      borderColor: border,
      borderWidth: 1,
      textStyle: { color: token('--b-ink'), fontSize: 12 },
    },
    gauge: {
      axisLine: { lineStyle: { color: [[1, border]] } },
      axisLabel: label,
      detail: { color: token('--b-ink') },
    },
  }
}
