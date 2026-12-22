import { computed, onMounted, onUnmounted, ref, watch, type Ref } from 'vue'

/**
 * Slides that advance by themselves. They stop while a mouse is over them or the
 * keyboard is inside them, and for good with the pause button (WCAG 2.2.2). When
 * the system asks for reduced motion they start paused.
 */
export function useCarousel(count: Ref<number>, interval: number) {
  const index = ref(0)
  const paused = ref(window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const hovered = ref(false)
  const focused = ref(false)
  const mounted = ref(false)
  const running = computed(
    () => mounted.value && !paused.value && !hovered.value && !focused.value && count.value > 1,
  )
  let timer: number | undefined

  function go(n: number) {
    index.value = count.value ? (n + count.value) % count.value : 0
  }

  watch([index, running], () => {
    clearTimeout(timer)
    if (running.value) timer = window.setTimeout(() => go(index.value + 1), interval)
  })
  onMounted(() => {
    mounted.value = true
  })
  onUnmounted(() => {
    clearTimeout(timer)
  })

  return {
    index,
    paused,
    running,
    go,
    next: () => go(index.value + 1),
    prev: () => go(index.value - 1),
    // v-on="hold" on the carousel. Touch is left out: a tap has no "leave".
    hold: {
      pointerenter: (e: PointerEvent) => {
        hovered.value = e.pointerType === 'mouse'
      },
      pointerleave: () => {
        hovered.value = false
      },
      focusin: (e: FocusEvent) => {
        focused.value = (e.target as Element).matches(':focus-visible')
      },
      focusout: () => {
        focused.value = false
      },
    },
  }
}
