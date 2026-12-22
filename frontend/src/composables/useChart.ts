import { onBeforeUnmount, ref, shallowRef, watch, type Ref } from 'vue'
import type { EChartsCoreOption, EChartsType } from 'echarts/core'

/**
 * Draws `option()` in `el` with ECharts, which is downloaded on first use.
 * The chart follows `el` as it appears, resizes and goes away, and is redrawn
 * when anything `option` reads changes.
 *
 * Text authors write goes into ECharts as plain text: use
 * `tooltip.renderMode: 'richText'`, never an HTML tooltip.
 */
export function useChart(el: Ref<HTMLElement | null>, option: () => EChartsCoreOption) {
  const chart = shallowRef<EChartsType | null>(null)
  const failed = ref(false)
  let observer: ResizeObserver | null = null

  function dispose() {
    observer?.disconnect()
    observer = null
    chart.value?.dispose()
    chart.value = null
  }

  async function start(target: HTMLElement) {
    failed.value = false
    try {
      const { init } = await import('@/utils/echarts')
      // The block may have gone, or its element changed, during the download.
      if (el.value !== target || chart.value) return
      const instance = init(target, undefined, { renderer: 'svg' })
      chart.value = instance
      instance.setOption(option())
      observer = new ResizeObserver(() => instance.resize())
      observer.observe(target)
    } catch {
      dispose()
      failed.value = true
    }
  }

  watch(
    el,
    target => {
      dispose()
      if (target) start(target)
    },
    { immediate: true, flush: 'post' },
  )

  watch(option, next => {
    chart.value?.setOption(next, { replaceMerge: ['series'], lazyUpdate: true })
  })

  onBeforeUnmount(dispose)

  return { failed }
}

/** A colour ECharts can use: it can't read CSS variables, so they are looked up. */
export function chartColor(value: string | undefined, fallback: string): string {
  if (!value) return fallback
  const name = /^var\(\s*(--[\w-]+)/.exec(value)?.[1]
  if (!name) return value
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback
}
