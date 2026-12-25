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
          <!-- Events -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>
              Events
              <span class="ml-2 text-[12px] text-b-muted font-normal">{{
                localEvents.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <p v-if="!localEvents.length" class="text-xs text-b-muted italic text-center py-3">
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
                      </div></VExpansionPanelTitle
                    >
                    <div class="insp-actions">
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
                        :disabled="i === localEvents.length - 1"
                        @click="moveDown(i)"
                      >
                        <AppIcon icon="arrow_downward" size="16" />
                      </button>
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove event"
                        aria-label="Remove event"
                        @click="removeEvent(i)"
                      >
                        <AppIcon icon="close" size="16" />
                      </button>
                    </div>

                    <VExpansionPanelText>
                      <div class="space-y-2">
                        <div>
                          <div class="insp-label">Title</div>
                          <VTextField
                            aria-label="Title"
                            :model-value="ev.title"
                            density="compact"
                            hide-details
                            placeholder="Event title"
                            @update:model-value="v => updateEvent(i, 'title', v)"
                          />
                        </div>

                        <div>
                          <div class="insp-label">Opposite (date / label)</div>
                          <VTextField
                            aria-label="Opposite (date / label)"
                            :model-value="ev.opposite"
                            density="compact"
                            hide-details
                            placeholder="e.g. Jan 2024"
                            @update:model-value="v => updateEvent(i, 'opposite', v)"
                          />
                        </div>

                        <div>
                          <div class="insp-label">Body</div>
                          <VTextarea
                            aria-label="Body"
                            :model-value="ev.body"
                            density="compact"
                            hide-details
                            rows="2"
                            placeholder="Event description…"
                            @update:model-value="v => updateEvent(i, 'body', v)"
                          />
                        </div>

                        <VDivider />

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="insp-label">Dot colour</div>
                            <VTextField
                              aria-label="Dot colour"
                              :model-value="ev.dot_color"
                              density="compact"
                              hide-details
                              placeholder="primary"
                              @update:model-value="v => updateEvent(i, 'dot_color', v || undefined)"
                            />
                          </div>
                          <div>
                            <div class="insp-label">Dot size</div>
                            <VSelect
                              aria-label="Dot size"
                              :model-value="ev.dot_size || 'small'"
                              :items="DOT_SIZES"
                              density="compact"
                              hide-details
                              @update:model-value="v => updateEvent(i, 'dot_size', v)"
                            />
                          </div>
                        </div>

                        <div>
                          <div class="insp-label">Icon (material symbol)</div>
                          <VTextField
                            aria-label="Icon (material symbol)"
                            :model-value="ev.icon"
                            density="compact"
                            hide-details
                            placeholder="e.g. star"
                            @update:model-value="v => updateEvent(i, 'icon', v || undefined)"
                          >
                            <template v-if="ev.icon" #append-inner>
                              <AppIcon :icon="ev.icon" class="text-[16px] text-b-muted" />
                            </template>
                          </VTextField>
                        </div>

                        <div class="flex gap-4">
                          <div class="flex items-center justify-between flex-1">
                            <span class="text-[12px] text-b-ink2">Fill dot</span>
                            <VSwitch
                              aria-label="Fill dot"
                              :model-value="!!ev.fill_dot"
                              density="compact"
                              hide-details
                              color="primary"
                              @update:model-value="v => updateEvent(i, 'fill_dot', v)"
                              inset
                            />
                          </div>
                          <div class="flex items-center justify-between flex-1">
                            <span class="text-[12px] text-b-ink2">Hide dot</span>
                            <VSwitch
                              aria-label="Hide dot"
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

                <button type="button" class="add-row" @click="addEvent">
                  <AppIcon icon="add" size="16" />Add event
                </button>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Layout & Style -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Layout &amp; Style</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <!-- Direction -->
                <div>
                  <div class="insp-label">Direction</div>
                  <div class="insp-toggle" role="group" aria-label="Direction">
                    <button
                      type="button"
                      v-for="opt in DIRECTIONS"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('direction', opt.value)"
                      @click="toggle('direction', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Side -->
                <div>
                  <div class="insp-label">Side</div>
                  <div class="insp-toggle" role="group" aria-label="Side">
                    <button
                      type="button"
                      v-for="opt in SIDES"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('side', opt.value)"
                      @click="toggle('side', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Align -->
                <div>
                  <div class="insp-label">Align</div>
                  <div class="insp-toggle" role="group" aria-label="Align">
                    <button
                      type="button"
                      v-for="opt in ALIGNS"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('align', opt.value)"
                      @click="toggle('align', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Density -->
                <div>
                  <div class="insp-label">Density</div>
                  <div class="insp-toggle" role="group" aria-label="Density">
                    <button
                      type="button"
                      v-for="opt in DENSITIES"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('density', opt.value)"
                      @click="toggle('density', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Truncate line -->
                <div>
                  <div class="insp-label">Truncate line</div>
                  <div class="insp-toggle flex-wrap" role="group" aria-label="Truncate line">
                    <button
                      type="button"
                      v-for="opt in TRUNCATES"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('truncate_line', opt.value)"
                      @click="toggle('truncate_line', opt.value)"
                    >
                      {{ opt.label }}
                    </button>
                  </div>
                </div>

                <!-- Line inset -->
                <div>
                  <div class="insp-label">Line inset (px)</div>
                  <VTextField
                    aria-label="Line inset (px)"
                    :model-value="p.line_inset ?? ''"
                    type="number"
                    min="0"
                    density="compact"
                    hide-details
                    placeholder="0"
                    @update:model-value="v => update('line_inset', v ? Number(v) : undefined)"
                  />
                </div>

                <!-- Line colour -->
                <div>
                  <div class="insp-label">Line colour</div>
                  <VTextField
                    aria-label="Line colour"
                    :model-value="p.line_color ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. primary, #cccccc"
                    @update:model-value="v => update('line_color', v || undefined)"
                  />
                </div>

                <VDivider />

                <!-- Card style -->
                <div>
                  <div class="insp-label">Card style</div>
                  <div class="insp-toggle !grid grid-cols-2" role="group" aria-label="Card style">
                    <button
                      type="button"
                      v-for="opt in CARD_STYLES"
                      :key="String(opt.value)"
                      :aria-pressed="isActive('card_style', opt.value)"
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
