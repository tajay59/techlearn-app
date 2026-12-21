/// <reference types="vite/client" />
/// <reference types="unplugin-vue-router/client" />

// Material Symbols served by TechLearn (vite-material-symbols.mts)
declare module 'virtual:material-symbols' {
  import type { IconifyJSON } from '@iconify/vue'
  export const ui: IconifyJSON & { width: number; height: number }
  export const chunks: Record<string, () => Promise<{ default: IconifyJSON }>>
}
