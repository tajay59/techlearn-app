import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { chartColor, chartTheme, seriesColor } from './chartTheme'

// happy-dom doesn't let elements inherit custom properties, hence the div
const sheet = document.createElement('style')
beforeEach(() => {
  sheet.textContent = `
    :root, div { --brand-primary: #133250; --chart-2: #0072b2; --chart-3: #c25400; --chart-4: #b4407f;
      --chart-5: #7a5cc2; --chart-6: #8a6d00; --b-card: #ffffff; --b-border: #e4e7ed; }
    [data-theme='dark'] { --brand-primary: #4e93d5; --chart-2: #56b4e9; --b-card: #161a21; --b-border: #2a303a; }`
  document.head.append(sheet)
})
afterEach(() => sheet.remove())

describe('a chart’s colours', () => {
  it('start with the brand colour, which no later series repeats', () => {
    const names = Array.from({ length: 11 }, (_, n) => seriesColor(n))
    expect(names[0]).toBe('var(--brand-primary)')
    expect(names[1]).toBe('var(--chart-2)')
    expect(names[6]).toBe('var(--chart-2)')
    expect(names.slice(1)).not.toContain('var(--brand-primary)')
  })

  it('are looked up, because ECharts cannot read a CSS variable', () => {
    expect(chartColor('var(--chart-2)', '#000')).toBe('#0072b2')
    expect(chartColor('#abcdef', 'var(--chart-2)')).toBe('#abcdef')
  })

  it('fall back when there is none, or the variable is not set', () => {
    expect(chartColor(undefined, 'var(--chart-3)')).toBe('#c25400')
    expect(chartColor('var(--gone)', '#123456')).toBe('#123456')
    expect(chartColor('var(--gone)', 'var(--gone)')).toBe('')
  })
})

describe('the ECharts theme', () => {
  it('follows the mode where the chart is', () => {
    const page = document.createElement('div')
    const night = document.createElement('div')
    night.dataset.theme = 'dark'
    document.body.append(page, night)
    expect(chartTheme(page)).toMatchObject({
      color: ['#133250', '#0072b2', '#c25400', '#b4407f', '#7a5cc2', '#8a6d00'],
      tooltip: { backgroundColor: '#ffffff', borderColor: '#e4e7ed' },
    })
    expect(chartTheme(night).color.slice(0, 2)).toEqual(['#4e93d5', '#56b4e9'])
    expect(chartTheme(night).valueAxis.splitLine.lineStyle.color).toBe('#2a303a')
    page.remove()
    night.remove()
  })
})
