<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'
import SwitchRow from './parts/SwitchRow.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

const VARIANTS = [
  { value: 'elevated', label: 'Elevated' },
  { value: 'flat', label: 'Flat' },
  { value: 'tonal', label: 'Tonal' },
  { value: 'outlined', label: 'Outlined' },
  { value: 'text', label: 'Text' },
  { value: 'plain', label: 'Plain' },
]

const SIZES = [
  { value: 'x-small', label: 'XS' },
  { value: 'small', label: 'S' },
  { value: 'default', label: 'M' },
  { value: 'large', label: 'L' },
  { value: 'x-large', label: 'XL' },
]

const ROUNDEDS = [
  { value: '0', label: '0' },
  { value: 'xs', label: 'XS' },
  { value: 'sm', label: 'SM' },
  { value: 'md', label: 'MD' },
  { value: 'lg', label: 'LG' },
  { value: 'xl', label: 'XL' },
  { value: 'pill', label: 'Pill' },
]

const ACTION_TYPES = [
  { value: 'url', label: 'URL' },
  { value: 'download', label: 'Download' },
  { value: 'scroll', label: 'Scroll' },
]

const ALIGNMENTS = [
  { value: 'left', icon: 'format_align_left' },
  { value: 'center', icon: 'format_align_center' },
  { value: 'right', icon: 'format_align_right' },
]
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
          <!-- Button content & action -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Button</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Label</div>
                  <VTextField
                    aria-label="Label"
                    :model-value="p.label ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Click here"
                    @update:model-value="v => update('label', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Action type</div>
                  <div class="insp-toggle" role="group" aria-label="Action type">
                    <button
                      type="button"
                      v-for="at in ACTION_TYPES"
                      :key="at.value"
                      :aria-pressed="(p.action_type ?? 'url') === at.value"
                      @click="update('action_type', at.value)"
                    >
                      {{ at.label }}
                    </button>
                  </div>
                </div>

                <div>
                  <div class="insp-label">
                    {{ (p.action_type ?? 'url') === 'scroll' ? 'Target block ID' : 'URL' }}
                  </div>
                  <VTextField
                    :model-value="p.url ?? ''"
                    density="compact"
                    hide-details
                    :placeholder="(p.action_type ?? 'url') === 'scroll' ? 'block-id' : 'https://'"
                    @update:model-value="v => update('url', v)"
                  />
                  <AddressWarning v-if="p.action_type !== 'scroll'" :value="p.url" kind="link" />
                </div>

                <SwitchRow
                  v-if="(p.action_type ?? 'url') === 'url'"
                  label="Open in new tab"
                  :on="p.new_tab !== false"
                  @change="v => update('new_tab', v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Appearance -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Appearance</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <!-- Variant -->
                <div>
                  <div class="insp-label">Variant</div>
                  <div class="insp-toggle !grid grid-cols-3" role="group" aria-label="Variant">
                    <button
                      type="button"
                      v-for="v in VARIANTS"
                      :key="v.value"
                      :aria-pressed="(p.variant ?? 'elevated') === v.value"
                      @click="update('variant', v.value)"
                    >
                      {{ v.label }}
                    </button>
                  </div>
                </div>

                <!-- Colour -->
                <div>
                  <div class="insp-label">Colour</div>
                  <VTextField
                    aria-label="Colour"
                    :model-value="p.color ?? ''"
                    density="compact"
                    hide-details
                    placeholder="primary"
                    @update:model-value="v => update('color', v || undefined)"
                  >
                    <template v-if="p.color" #append-inner>
                      <span
                        class="w-4 h-4 rounded-full border border-white shadow shrink-0"
                        :style="
                          p.color.startsWith('#')
                            ? { background: p.color }
                            : { background: `rgb(var(--v-theme-${p.color}))` }
                        "
                      />
                    </template>
                  </VTextField>
                </div>

                <!-- Size -->
                <div>
                  <div class="insp-label">Size</div>
                  <div class="insp-toggle" role="group" aria-label="Size">
                    <button
                      type="button"
                      v-for="sz in SIZES"
                      :key="sz.value"
                      :aria-pressed="(p.size ?? 'default') === sz.value"
                      @click="update('size', sz.value)"
                    >
                      {{ sz.label }}
                    </button>
                  </div>
                </div>

                <!-- Rounded -->
                <div>
                  <div class="insp-label">Rounded</div>
                  <div class="insp-toggle flex-wrap" role="group" aria-label="Rounded">
                    <button
                      type="button"
                      v-for="r in ROUNDEDS"
                      :key="r.value"
                      :aria-pressed="(p.rounded ?? '') === r.value"
                      @click="update('rounded', p.rounded === r.value ? undefined : r.value)"
                    >
                      {{ r.label }}
                    </button>
                  </div>
                </div>

                <!-- Elevation -->
                <div v-if="(p.variant ?? 'elevated') === 'elevated'">
                  <div class="insp-label">Elevation</div>
                  <VTextField
                    aria-label="Elevation"
                    :model-value="p.elevation ?? ''"
                    type="number"
                    min="0"
                    max="24"
                    density="compact"
                    hide-details
                    placeholder="2"
                    @update:model-value="v => update('elevation', v !== '' ? Number(v) : undefined)"
                  />
                </div>

                <VDivider />

                <!-- Icons -->
                <div class="grid grid-cols-2 gap-2">
                  <div>
                    <div class="insp-label">Icon (start)</div>
                    <VTextField
                      aria-label="Icon (start)"
                      :model-value="p.icon_start ?? ''"
                      density="compact"
                      hide-details
                      placeholder="e.g. download"
                      @update:model-value="v => update('icon_start', v || undefined)"
                    >
                      <template v-if="p.icon_start" #append-inner>
                        <AppIcon :icon="p.icon_start" class="text-[14px] text-b-muted" />
                      </template>
                    </VTextField>
                  </div>
                  <div>
                    <div class="insp-label">Icon (end)</div>
                    <VTextField
                      aria-label="Icon (end)"
                      :model-value="p.icon_end ?? ''"
                      density="compact"
                      hide-details
                      placeholder="e.g. arrow_forward"
                      @update:model-value="v => update('icon_end', v || undefined)"
                    >
                      <template v-if="p.icon_end" #append-inner>
                        <AppIcon :icon="p.icon_end" class="text-[14px] text-b-muted" />
                      </template>
                    </VTextField>
                  </div>
                </div>

                <VDivider />

                <!-- Alignment -->
                <div>
                  <div class="insp-label">Alignment</div>
                  <div class="insp-toggle" role="group" aria-label="Alignment">
                    <button
                      type="button"
                      v-for="a in ALIGNMENTS"
                      :key="a.value"
                      :aria-pressed="(p.alignment ?? 'left') === a.value"
                      @click="update('alignment', a.value)"
                      :aria-label="String(a.value)"
                      :title="String(a.value)"
                    >
                      <AppIcon :icon="a.icon" size="18" />
                    </button>
                  </div>
                </div>

                <!-- Full width -->
                <SwitchRow
                  label="Full width"
                  hint="Button spans the full container width"
                  :on="!!p.block"
                  @change="v => update('block', v || undefined)"
                />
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
