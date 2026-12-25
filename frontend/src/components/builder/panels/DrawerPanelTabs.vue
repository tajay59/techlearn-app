<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { TabItem } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local tabs state ───────────────────────────────────────────────────────────

const localTabs = ref<TabItem[]>(JSON.parse(JSON.stringify(p.value.tabs ?? [])))
const newLabel = ref('')

function pushTabs() {
  // Merge in current blockIds from store to avoid overwriting additions made on canvas
  const storeTabs = (p.value.tabs ?? []) as TabItem[]
  const merged = localTabs.value.map(lt => {
    const st = storeTabs.find(s => s.id === lt.id)
    return { ...lt, blockIds: st?.blockIds ?? lt.blockIds }
  })
  update('tabs', merged)
}

function addTab() {
  const text = newLabel.value.trim()
  if (!text) return
  localTabs.value.push({
    id: `tab_${Math.random().toString(36).slice(2, 10)}`,
    label: text,
    align: 'start',
    blockIds: [],
  })
  newLabel.value = ''
  pushTabs()
}

function removeTab(i: number) {
  localTabs.value.splice(i, 1)
  pushTabs()
}

function renameTab(i: number, value: string) {
  localTabs.value[i] = { ...localTabs.value[i], label: value }
  pushTabs()
}

function setAlign(i: number, align: 'start' | 'center' | 'end') {
  localTabs.value[i] = { ...localTabs.value[i], align }
  pushTabs()
}

function moveUp(i: number) {
  if (i === 0) return
  ;[localTabs.value[i - 1], localTabs.value[i]] = [localTabs.value[i], localTabs.value[i - 1]]
  pushTabs()
}

function moveDown(i: number) {
  if (i >= localTabs.value.length - 1) return
  ;[localTabs.value[i], localTabs.value[i + 1]] = [localTabs.value[i + 1], localTabs.value[i]]
  pushTabs()
}
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <!-- Tabs -->
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-b-border">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VExpansionPanels multiple :model-value="[0, 1]">
          <!-- Tab management -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>
              Tabs
              <span class="ml-2 text-[12px] text-b-muted font-normal">{{ localTabs.length }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <p v-if="!localTabs.length" class="text-xs text-b-muted italic text-center py-3">
                  No tabs yet — add one below.
                </p>

                <!-- Tab rows -->
                <div
                  v-for="(t, i) in localTabs"
                  :key="t.id"
                  class="rounded-brand border border-b-border overflow-hidden"
                >
                  <!-- Label + reorder/remove row -->
                  <div class="flex items-center gap-1.5 px-2 pt-2">
                    <VTextField
                      :model-value="t.label"
                      density="compact"
                      hide-details
                      :placeholder="`Tab ${i + 1}`"
                      class="flex-1"
                      @update:model-value="v => renameTab(i, v)"
                    />
                    <button
                      type="button"
                      class="insp-icon"
                      title="Move up"
                      aria-label="Move up"
                      :disabled="i === 0"
                      @click="moveUp(i)"
                    >
                      <AppIcon icon="arrow_upward" size="16" />
                    </button>
                    <button
                      type="button"
                      class="insp-icon"
                      title="Move down"
                      aria-label="Move down"
                      :disabled="i === localTabs.length - 1"
                      @click="moveDown(i)"
                    >
                      <AppIcon icon="arrow_downward" size="16" />
                    </button>
                    <button
                      type="button"
                      class="insp-icon insp-remove"
                      title="Remove tab"
                      aria-label="Remove tab"
                      @click="removeTab(i)"
                    >
                      <AppIcon icon="close" size="16" />
                    </button>
                  </div>

                  <!-- Alignment -->
                  <div class="flex items-center gap-1.5 px-2 py-2">
                    <span class="text-[12px] text-b-muted shrink-0">Align</span>
                    <div class="insp-toggle flex-1" role="group" aria-label="Alignment">
                      <button
                        type="button"
                        v-for="opt in [
                          { v: 'start', icon: 'align_horizontal_left' },
                          { v: 'center', icon: 'align_horizontal_center' },
                          { v: 'end', icon: 'align_horizontal_right' },
                        ]"
                        :key="opt.v"
                        :aria-pressed="(t.align ?? 'start') === opt.v"
                        @click="setAlign(i, opt.v as 'start' | 'center' | 'end')"
                        :aria-label="String(opt.v)"
                        :title="String(opt.v)"
                      >
                        <AppIcon :icon="opt.icon" size="18" />
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Add tab row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newLabel"
                    density="compact"
                    hide-details
                    placeholder="New tab…"
                    class="flex-1"
                    @keydown.enter.prevent="addTab"
                  />
                  <button
                    type="button"
                    class="btn btn-sm shrink-0"
                    :disabled="!newLabel.trim()"
                    @click="addTab"
                  >
                    Add
                  </button>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Settings -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Default active tab</div>
                  <VSelect
                    aria-label="Default active tab"
                    :model-value="p.default_tab ?? 0"
                    :items="
                      localTabs.map((t, i) => ({ title: t.label || `Tab ${i + 1}`, value: i }))
                    "
                    density="compact"
                    hide-details
                    @update:model-value="v => update('default_tab', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Min height</div>
                  <VTextField
                    aria-label="Min height"
                    :model-value="p.min_height ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. 200px"
                    @update:model-value="v => update('min_height', v || undefined)"
                  />
                </div>

                <div>
                  <div class="insp-label">Tab style</div>
                  <div class="insp-toggle" role="group" aria-label="Tab style">
                    <button
                      type="button"
                      v-for="style in ['underline', 'pills', 'boxed']"
                      :key="style"
                      :aria-pressed="(p.tab_style ?? 'underline') === style"
                      @click="update('tab_style', style)"
                    >
                      {{ style.charAt(0).toUpperCase() + style.slice(1) }}
                    </button>
                  </div>
                </div>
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
