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
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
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
              <span class="ml-2 text-[11px] text-gray-400 font-normal">{{ localTabs.length }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <p v-if="!localTabs.length" class="text-xs text-gray-400 italic text-center py-3">
                  No tabs yet — add one below.
                </p>

                <!-- Tab rows -->
                <div
                  v-for="(t, i) in localTabs"
                  :key="t.id"
                  class="rounded-xl border border-neutral-200 overflow-hidden"
                >
                  <!-- Label + reorder/remove row -->
                  <div class="flex items-center gap-1.5 px-2 pt-2">
                    <VTextField
                      :model-value="t.label"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      :placeholder="`Tab ${i + 1}`"
                      class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                      @update:model-value="v => renameTab(i, v)"
                    />
                    <button
                      class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30 transition-colors"
                      :disabled="i === 0"
                      @click="moveUp(i)"
                    >
                      <AppIcon icon="arrow_upward" class="text-[13px]" />
                    </button>
                    <button
                      class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30 transition-colors"
                      :disabled="i === localTabs.length - 1"
                      @click="moveDown(i)"
                    >
                      <AppIcon icon="arrow_downward" class="text-[13px]" />
                    </button>
                    <button
                      class="w-6 h-6 flex items-center justify-center rounded text-red-300 hover:text-red-600 hover:bg-red-50 transition-colors"
                      @click="removeTab(i)"
                    >
                      <AppIcon icon="close" class="text-[13px]" />
                    </button>
                  </div>

                  <!-- Alignment -->
                  <div class="flex items-center gap-1.5 px-2 py-2">
                    <span class="text-[11px] text-gray-500 shrink-0">Align</span>
                    <div class="flex gap-1 flex-1">
                      <button
                        v-for="opt in [
                          { v: 'start', icon: 'align_horizontal_left' },
                          { v: 'center', icon: 'align_horizontal_center' },
                          { v: 'end', icon: 'align_horizontal_right' },
                        ]"
                        :key="opt.v"
                        class="flex-1 h-7 flex items-center justify-center rounded text-[12px] border transition-colors"
                        :class="
                          (t.align ?? 'start') === opt.v
                            ? 'border-blue-500 bg-blue-50 text-blue-700'
                            : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                        "
                        @click="setAlign(i, opt.v as 'start' | 'center' | 'end')"
                      >
                        <AppIcon :icon="opt.icon" class="text-[14px]" />
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Add tab row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newLabel"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="New tab…"
                    class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                    @keydown.enter.prevent="addTab"
                  />
                  <button
                    class="px-3 py-1 rounded-lg bg-blue-500 text-white text-xs font-medium hover:bg-blue-600 transition-colors shrink-0 disabled:opacity-40"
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
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Default active tab</div>
                  <VSelect
                    :model-value="p.default_tab ?? 0"
                    :items="
                      localTabs.map((t, i) => ({ title: t.label || `Tab ${i + 1}`, value: i }))
                    "
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('default_tab', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Min height</div>
                  <VTextField
                    :model-value="p.min_height ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. 200px"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('min_height', v || undefined)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Tab style</div>
                  <div class="flex gap-1.5">
                    <button
                      v-for="style in ['underline', 'pills', 'boxed']"
                      :key="style"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.tab_style ?? 'underline') === style
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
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
