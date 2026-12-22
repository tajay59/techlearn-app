<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { TimelineEvent } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local events state ─────────────────────────────────────────────────────────

const localEvents = ref<TimelineEvent[]>(JSON.parse(JSON.stringify(p.value.events ?? [])))

function pushEvents() {
  update('events', JSON.parse(JSON.stringify(localEvents.value)))
}

function addEvent() {
  localEvents.value.push({
    id: `ev_${Math.random().toString(36).slice(2, 10)}`,
    title: '',
    body: '',
    opposite: '',
    dot_color: 'primary',
    dot_size: 'small',
    fill_dot: false,
    icon: '',
    hide_dot: false,
  })
  pushEvents()
}

function removeEvent(i: number) {
  localEvents.value.splice(i, 1)
  pushEvents()
}

function moveUp(i: number) {
  if (i === 0) return
  ;[localEvents.value[i - 1], localEvents.value[i]] = [
    localEvents.value[i],
    localEvents.value[i - 1],
  ]
  pushEvents()
}

function moveDown(i: number) {
  if (i >= localEvents.value.length - 1) return
  ;[localEvents.value[i], localEvents.value[i + 1]] = [
    localEvents.value[i + 1],
    localEvents.value[i],
  ]
  pushEvents()
}

function updateEvent(i: number, key: keyof TimelineEvent, value: unknown) {
  ;(localEvents.value[i] as any)[key] = value
  pushEvents()
}

// ── Toggle helpers ─────────────────────────────────────────────────────────────

type ToggleOption = { label: string; value: string | undefined }

function toggle(key: string, value: string | undefined) {
  update(key, value)
}

const SIDES: ToggleOption[] = [
  { label: 'Alternate', value: undefined },
  { label: 'Start', value: 'start' },
  { label: 'End', value: 'end' },
]
const ALIGNS: ToggleOption[] = [
  { label: 'Center', value: undefined },
  { label: 'Start', value: 'start' },
]
const DIRECTIONS: ToggleOption[] = [
  { label: 'Vertical', value: undefined },
  { label: 'Horizontal', value: 'horizontal' },
]
const DENSITIES: ToggleOption[] = [
  { label: 'Default', value: undefined },
  { label: 'Compact', value: 'compact' },
  { label: 'Comfortable', value: 'comfortable' },
]
const TRUNCATES: ToggleOption[] = [
  { label: 'None', value: undefined },
  { label: 'Start', value: 'start' },
  { label: 'End', value: 'end' },
  { label: 'Both', value: 'both' },
]
const CARD_STYLES: ToggleOption[] = [
  { label: 'Plain', value: undefined },
  { label: 'Card', value: 'card' },
  { label: 'Alert', value: 'alert' },
  { label: 'Colored', value: 'colored-card' },
]
const DOT_SIZES = ['x-small', 'small', 'default', 'large', 'x-large']

function isActive(key: string, value: string | undefined): boolean {
  const cur = p.value[key]
  return value === undefined ? cur === undefined || cur === null || cur === '' : cur === value
}
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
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
          <!-- Events -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>
              Events
              <span class="ml-2 text-[11px] text-gray-400 font-normal">{{
                localEvents.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <p v-if="!localEvents.length" class="text-xs text-gray-400 italic text-center py-3">
                  No events yet — add one below.
                </p>

                <!-- Event cards -->
                <VExpansionPanels variant="accordion">
                  <VExpansionPanel v-for="(ev, i) in localEvents" :key="ev.id">
                    <VExpansionPanelTitle>
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span
                          class="w-3 h-3 rounded-full shrink-0 border border-white shadow"
                          :style="{
                            background: ev.dot_color?.startsWith('#')
                              ? ev.dot_color
                              : `rgb(var(--v-theme-${ev.dot_color || 'primary'}))`,
                          }"
                        />
                        <span class="truncate text-[13px]">{{ ev.title || `Event ${i + 1}` }}</span>
                      </div>
                      <div class="flex gap-1 shrink-0 ml-2" @click.stop>
                        <button
                          class="w-5 h-5 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30"
                          :disabled="i === 0"
                          @click="moveUp(i)"
                        >
                          <AppIcon icon="arrow_upward" class="text-[12px]" />
                        </button>
                        <button
                          class="w-5 h-5 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30"
                          :disabled="i === localEvents.length - 1"
                          @click="moveDown(i)"
                        >
                          <AppIcon icon="arrow_downward" class="text-[12px]" />
                        </button>
                        <button
                          class="w-5 h-5 flex items-center justify-center rounded text-red-300 hover:text-red-600 hover:bg-red-50"
                          @click="removeEvent(i)"
                        >
                          <AppIcon icon="close" class="text-[12px]" />
                        </button>
                      </div>
                    </VExpansionPanelTitle>

                    <VExpansionPanelText>
                      <div class="space-y-2 pb-1">
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Title</div>
                          <VTextField
                            :model-value="ev.title"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="Event title"
                            class="border rounded-lg border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateEvent(i, 'title', v)"
                          />
                        </div>

                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Opposite (date / label)</div>
                          <VTextField
                            :model-value="ev.opposite"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="e.g. Jan 2024"
                            class="border rounded-lg border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateEvent(i, 'opposite', v)"
                          />
                        </div>

                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Body</div>
                          <VTextarea
                            :model-value="ev.body"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            placeholder="Event description…"
                            class="border rounded-lg border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateEvent(i, 'body', v)"
                          />
                        </div>

                        <VDivider />

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Dot colour</div>
                            <VTextField
                              :model-value="ev.dot_color"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              placeholder="primary"
                              class="border rounded-lg border-neutral-300 overflow-hidden"
                              @update:model-value="v => updateEvent(i, 'dot_color', v || undefined)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Dot size</div>
                            <VSelect
                              :model-value="ev.dot_size || 'small'"
                              :items="DOT_SIZES"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-lg border-neutral-300 overflow-hidden"
                              @update:model-value="v => updateEvent(i, 'dot_size', v)"
                            />
                          </div>
                        </div>

                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Icon (material symbol)</div>
                          <VTextField
                            :model-value="ev.icon"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="e.g. star"
                            class="border rounded-lg border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateEvent(i, 'icon', v || undefined)"
                          >
                            <template v-if="ev.icon" #append-inner>
                              <AppIcon :icon="ev.icon" class="text-[16px] text-gray-500" />
                            </template>
                          </VTextField>
                        </div>

                        <div class="flex gap-4">
                          <div class="flex items-center justify-between flex-1">
                            <span class="text-[12px] text-gray-700">Fill dot</span>
                            <VSwitch
                              :model-value="!!ev.fill_dot"
                              density="compact"
                              hide-details
                              color="primary"
                              @update:model-value="v => updateEvent(i, 'fill_dot', v)"
                              inset
                            />
                          </div>
                          <div class="flex items-center justify-between flex-1">
                            <span class="text-[12px] text-gray-700">Hide dot</span>
                            <VSwitch
                              :model-value="!!ev.hide_dot"
                              density="compact"
                              hide-details
                              color="primary"
                              @update:model-value="v => updateEvent(i, 'hide_dot', v)"
                              inset
                            />
                          </div>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <button
                  class="w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-500 hover:border-blue-400 hover:text-blue-600 hover:bg-blue-50 transition-colors flex items-center justify-center gap-1.5"
                  @click="addEvent"
                >
                  <AppIcon icon="add" class="text-[14px]" />
                  Add event
                </button>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Layout & Style -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Layout &amp; Style</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <!-- Direction -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Direction</div>
                  <div class="flex gap-1">
                    <button
                      v-for="opt in DIRECTIONS"
                      :key="String(opt.value)"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('direction', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('direction', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Side -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Side</div>
                  <div class="flex gap-1">
                    <button
                      v-for="opt in SIDES"
                      :key="String(opt.value)"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('side', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('side', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Align -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Align</div>
                  <div class="flex gap-1">
                    <button
                      v-for="opt in ALIGNS"
                      :key="String(opt.value)"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('align', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('align', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Density -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Density</div>
                  <div class="flex gap-1">
                    <button
                      v-for="opt in DENSITIES"
                      :key="String(opt.value)"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('density', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('density', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Truncate line -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Truncate line</div>
                  <div class="flex gap-1 flex-wrap">
                    <button
                      v-for="opt in TRUNCATES"
                      :key="String(opt.value)"
                      class="px-3 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('truncate_line', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('truncate_line', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Line inset -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Line inset (px)</div>
                  <VTextField
                    :model-value="p.line_inset ?? ''"
                    type="number"
                    min="0"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="0"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('line_inset', v ? Number(v) : undefined)"
                  />
                </div>

                <!-- Line colour -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Line colour</div>
                  <VTextField
                    :model-value="p.line_color ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. primary, #cccccc"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('line_color', v || undefined)"
                  />
                </div>

                <VDivider />

                <!-- Card style -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Card style</div>
                  <div class="grid grid-cols-2 gap-1">
                    <button
                      v-for="opt in CARD_STYLES"
                      :key="String(opt.value)"
                      class="py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        isActive('card_style', opt.value)
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="toggle('card_style', opt.value)"
                    >
                      {{ opt.label }}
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
