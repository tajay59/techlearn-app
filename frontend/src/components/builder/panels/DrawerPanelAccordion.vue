<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { AccordionItem } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local items state ──────────────────────────────────────────────────────────

const localItems = ref<AccordionItem[]>(JSON.parse(JSON.stringify(p.value.items ?? [])))
const newTitle = ref('')

function pushItems() {
  // Preserve blockIds from store (may have been updated by canvas editing)
  const storeItems = (p.value.items ?? []) as AccordionItem[]
  const merged = localItems.value.map(li => {
    const si = storeItems.find(s => s.id === li.id)
    return { ...li, blockIds: si?.blockIds ?? li.blockIds }
  })
  update('items', merged)
}

function addItem() {
  const text = newTitle.value.trim()
  if (!text) return
  localItems.value.push({
    id: `acc_${Math.random().toString(36).slice(2, 10)}`,
    title: text,
    align: 'start',
    blockIds: [],
  })
  newTitle.value = ''
  pushItems()
}

function removeItem(i: number) {
  localItems.value.splice(i, 1)
  pushItems()
}

function renameItem(i: number, value: string) {
  localItems.value[i] = { ...localItems.value[i], title: value }
  pushItems()
}

function setAlign(i: number, align: 'start' | 'center' | 'end') {
  localItems.value[i] = { ...localItems.value[i], align }
  pushItems()
}

function moveUp(i: number) {
  if (i === 0) return
  ;[localItems.value[i - 1], localItems.value[i]] = [localItems.value[i], localItems.value[i - 1]]
  pushItems()
}

function moveDown(i: number) {
  if (i >= localItems.value.length - 1) return
  ;[localItems.value[i], localItems.value[i + 1]] = [localItems.value[i + 1], localItems.value[i]]
  pushItems()
}

// ── Default open state ─────────────────────────────────────────────────────────

const defaultOpen = ref<string[]>(
  Array.isArray(p.value.default_open) ? [...p.value.default_open] : [],
)

function toggleDefaultOpen(id: string) {
  const idx = defaultOpen.value.indexOf(id)
  if (idx === -1) defaultOpen.value.push(id)
  else defaultOpen.value.splice(idx, 1)
  update('default_open', [...defaultOpen.value])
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
          <!-- Items -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>
              Items
              <span class="ml-2 text-[11px] text-gray-400 font-normal">{{
                localItems.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <p v-if="!localItems.length" class="text-xs text-gray-400 italic text-center py-3">
                  No items yet — add one below.
                </p>

                <!-- Item rows -->
                <div
                  v-for="(item, i) in localItems"
                  :key="item.id"
                  class="rounded-xl border border-neutral-200 overflow-hidden"
                >
                  <!-- Title + reorder/remove -->
                  <div class="flex items-center gap-1.5 px-2 pt-2">
                    <VTextField
                      :model-value="item.title"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      :placeholder="`Item ${i + 1}`"
                      class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                      @update:model-value="v => renameItem(i, v)"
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
                      :disabled="i === localItems.length - 1"
                      @click="moveDown(i)"
                    >
                      <AppIcon icon="arrow_downward" class="text-[13px]" />
                    </button>
                    <button
                      class="w-6 h-6 flex items-center justify-center rounded text-red-300 hover:text-red-600 hover:bg-red-50 transition-colors"
                      @click="removeItem(i)"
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
                          (item.align ?? 'start') === opt.v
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

                <!-- Add item row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newTitle"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="New item title…"
                    class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                    @keydown.enter.prevent="addItem"
                  />
                  <button
                    class="px-3 py-1 rounded-lg bg-blue-500 text-white text-xs font-medium hover:bg-blue-600 transition-colors shrink-0 disabled:opacity-40"
                    :disabled="!newTitle.trim()"
                    @click="addItem"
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
                <div class="flex items-center justify-between py-1">
                  <div>
                    <span class="text-[13px] text-gray-700">Allow multiple open</span>
                    <p class="text-[10px] text-gray-400">
                      Multiple panels can be open simultaneously
                    </p>
                  </div>
                  <VSwitch
                    :model-value="p.multiple !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('multiple', v)"
                    inset
                  />
                </div>

                <VDivider />

                <div v-if="localItems.length">
                  <div class="text-[11px] text-gray-500 mb-1.5">Open by default</div>
                  <div class="space-y-1">
                    <label
                      v-for="item in localItems"
                      :key="item.id"
                      class="flex items-center gap-2 cursor-pointer py-0.5"
                    >
                      <VCheckbox
                        :model-value="defaultOpen.includes(item.id)"
                        density="compact"
                        hide-details
                        color="primary"
                        class="shrink-0"
                        @update:model-value="() => toggleDefaultOpen(item.id)"
                      />
                      <span class="text-[13px] text-gray-700 truncate">{{
                        item.title || `Item`
                      }}</span>
                    </label>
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
