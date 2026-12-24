<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// An embed can't load or send anything elsewhere (Security model SD-3), so say so here
// rather than leave the author with a block that silently doesn't work.
const REMOTE = [
  /<(?:script|link|iframe|audio|video|source|object|embed)\b[^>]*\b(?:src|href|data)\s*=\s*["']?\s*(?:https?:)?\/\//i,
  /<img\b[^>]*\bsrc\s*=\s*["']?\s*(?:https?:)?\/\//i,
  /<a\b[^>]*\bhref\s*=\s*["']?\s*(?:https?:)?\/\//i,
  /<form\b[^>]*\baction\s*=/i,
  /(?:@import\s+(?:url\()?|url\()\s*["']?\s*(?:https?:)?\/\//i,
  /\b(?:fetch|importScripts|import)\s*\(|\bnew\s+(?:XMLHttpRequest|WebSocket|EventSource|Worker)\b/,
  /\bfrom\s+["'](?:https?:)?\/\//,
]
const needsNetwork = computed(() => {
  const code = [p.value.html, p.value.css, p.value.js].filter(v => typeof v === 'string').join('\n')
  return REMOTE.some(re => re.test(code))
})
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <!-- Tabs -->
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VAlert
          v-if="needsNetwork"
          type="warning"
          variant="tonal"
          density="compact"
          class="ma-2 text-xs"
        >
          This code seems to load or send something over the network. Embeds can't: libraries,
          fonts, pictures and forms from other sites, and links to them, won't work. Paste the code
          in here, and use pictures uploaded to TechLearn.
        </VAlert>
        <VExpansionPanels multiple :model-value="[0, 1, 2, 3]">
          <!-- HTML -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>HTML</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <VTextarea
                  :model-value="(p.html as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  rows="8"
                  placeholder="<div>Your HTML here</div>"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  style="font-family: var(--font-mono); font-size: 11px"
                  spellcheck="false"
                  @update:model-value="v => update('html', v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- CSS -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>CSS</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <VTextarea
                  :model-value="(p.css as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  rows="5"
                  placeholder=".my-class { color: red; }"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  style="font-family: var(--font-mono); font-size: 11px"
                  spellcheck="false"
                  @update:model-value="v => update('css', v)"
                />
                <div class="text-[10px] text-gray-400 mt-1">
                  Scoped to this iframe — no leaking into the page.
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- JavaScript -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>JavaScript</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <VTextarea
                  :model-value="(p.js as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  rows="5"
                  placeholder="// Runs on mount"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  style="font-family: var(--font-mono); font-size: 11px"
                  spellcheck="false"
                  @update:model-value="v => update('js', v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Settings -->
          <VExpansionPanel :value="3">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Height</div>
                  <VTextField
                    :model-value="(p.height as string) ?? '300px'"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="300px"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('height', v)"
                  />
                  <div class="text-[10px] text-gray-400 mt-1">CSS value — e.g. 300px, 50vh</div>
                </div>

                <p class="text-[10px] text-gray-400">
                  The embed always runs in a sandbox: its scripts can't reach the page, the reader's
                  session or this site's storage.
                </p>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
      </VTabsWindowItem>

      <!-- ══════════════════════════════════════════════
            CONTAINER TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
