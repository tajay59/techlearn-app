// The props a block component is given (Security model TH-63).
//
// A block's props are author data, saved as free-form JSON. Bound with
// v-bind, a key the component doesn't declare falls through to its root
// element as an HTML attribute or DOM property: an "onmouseover" string
// becomes an inline event handler, "innerHTML" replaces the element's content
// with the author's HTML. Both run as script for every reader. So a component
// gets only the props it declares, matched the way Vue matches them.
//
// Only the component's own declaration is read: a block component declares
// every prop itself with defineProps, never through extends or mixins.
import { camelize, type Component } from 'vue'

// Not cached: it's cheap, and a cache would go stale when Vite's hot reload
// changes a component's props in place.
function declaredNames(component: Component): Set<string> {
  const options = (component as { props?: unknown }).props
  const list = Array.isArray(options) ? options : Object.keys(options ?? {})
  return new Set(list.map(name => camelize(String(name))))
}

/** The entries of props that component declares as props; nothing else. */
export function declaredProps(component: Component, props: unknown): Record<string, any> {
  const names = declaredNames(component)
  const out: Record<string, any> = {}
  if (props && typeof props === 'object') {
    for (const [key, value] of Object.entries(props)) {
      if (names.has(camelize(key))) out[key] = value
    }
  }
  return out
}
