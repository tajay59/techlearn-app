<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { AccordionItem } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import SwitchRow from './parts/SwitchRow.vue'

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
          <!-- Items -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>
              Items
              <span class="ml-2 text-[12px] text-b-muted font-normal">{{ localItems.length }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <p v-if="!localItems.length" class="text-xs text-b-muted italic text-center py-3">
                  No items yet — add one below.
                </p>

                <!-- Item rows -->
                <div
                  v-for="(item, i) in localItems"
                  :key="item.id"
                  class="rounded-brand border border-b-border overflow-hidden"
                >
                  <!-- Title + reorder/remove -->
                  <div class="flex items-center gap-1.5 px-2 pt-2">
                    <VTextField
                      :model-value="item.title"
                      density="compact"
                      hide-details
                      :placeholder="`Item ${i + 1}`"
                      class="flex-1"
                      @update:model-value="v => renameItem(i, v)"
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
                      :disabled="i === localItems.length - 1"
                      @click="moveDown(i)"
                    >
                      <AppIcon icon="arrow_downward" size="16" />
                    </button>
                    <button
                      type="button"
                      class="insp-icon insp-remove"
                      title="Remove item"
                      aria-label="Remove item"
                      @click="removeItem(i)"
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
                        :aria-pressed="(item.align ?? 'start') === opt.v"
                        @click="setAlign(i, opt.v as 'start' | 'center' | 'end')"
                        :aria-label="String(opt.v)"
                        :title="String(opt.v)"
                      >
                        <AppIcon :icon="opt.icon" size="18" />
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Add item row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newTitle"
                    density="compact"
                    hide-details
                    placeholder="New item title…"
                    class="flex-1"
                    @keydown.enter.prevent="addItem"
                  />
                  <button
                    type="button"
                    class="btn btn-sm shrink-0"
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
              <div class="space-y-3">
                <SwitchRow
                  label="Allow multiple open"
                  hint="Multiple panels can be open simultaneously"
                  :on="p.multiple !== false"
                  @change="v => update('multiple', v)"
                />

                <VDivider />

                <div v-if="localItems.length">
                  <div class="insp-label">Open by default</div>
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
                      <span class="text-[13px] text-b-ink2 truncate">{{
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
