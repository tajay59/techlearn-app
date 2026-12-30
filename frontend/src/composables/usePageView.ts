import { computed, inject, ref, type ComputedRef, type InjectionKey, type Ref } from 'vue'
import type { Breakpoint, VisibilityConfig } from '@/types/blocks/textConfig'

/** How a page is shown, where that isn't simply the window: the builder shows it
 *  as a phone does, and shows hidden texts while they are edited. */
export interface PageView {
  width?: number
  editing?: boolean
}
export const pageViewKey: InjectionKey<Ref<PageView>> = Symbol('page view')

// Up to these widths, in CSS pixels
const MOBILE = 767
const TABLET = 1023

const windowWidth = ref(window.innerWidth)
window.addEventListener('resize', () => (windowWidth.value = window.innerWidth))

/** The size of screen that a text is shown on, and whether its settings hide it
 *  there. By the page's width, not the block's: a text in a tab is narrow on a
 *  computer too. */
export function usePageView() {
  const view = inject(pageViewKey, ref<PageView>({}))
  const screen: ComputedRef<Breakpoint> = computed(() => {
    const width = view.value.width ?? windowWidth.value
    return width <= MOBILE ? 'mobile' : width <= TABLET ? 'tablet' : 'desktop'
  })
  function hides(on: VisibilityConfig | undefined): boolean {
    if (!on || view.value.editing) return false
    return !!{ desktop: on.hideOnDesktop, tablet: on.hideOnTablet, mobile: on.hideOnMobile }[
      screen.value
    ]
  }
  return { screen, hides }
}
