<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'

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
          <!-- Button content & action -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Button</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Label</div>
                  <VTextField
                    :model-value="p.label ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="Click here"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('label', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Action type</div>
                  <div class="flex gap-1">
                    <button
                      v-for="at in ACTION_TYPES"
                      :key="at.value"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.action_type ?? 'url') === at.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('action_type', at.value)"
                    >
                      {{ at.label }}
                    </button>
                  </div>
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    {{ (p.action_type ?? 'url') === 'scroll' ? 'Target block ID' : 'URL' }}
                  </div>
                  <VTextField
                    :model-value="p.url ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    :placeholder="(p.action_type ?? 'url') === 'scroll' ? 'block-id' : 'https://'"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('url', v)"
                  />
                  <AddressWarning v-if="p.action_type !== 'scroll'" :value="p.url" kind="link" />
                </div>

                <div
                  v-if="(p.action_type ?? 'url') === 'url'"
                  class="flex items-center justify-between py-1"
                >
                  <span class="text-[13px] text-gray-700">Open in new tab</span>
                  <VSwitch
                    :model-value="p.new_tab !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('new_tab', v)"
                    inset
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Appearance -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Appearance</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <!-- Variant -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Variant</div>
                  <div class="grid grid-cols-3 gap-1">
                    <button
                      v-for="v in VARIANTS"
                      :key="v.value"
                      class="py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.variant ?? 'elevated') === v.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('variant', v.value)"
                    >
                      {{ v.label }}
                    </button>
                  </div>
                </div>

                <!-- Colour -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Colour</div>
                  <VTextField
                    :model-value="p.color ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="primary"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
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
                  <div class="text-[11px] text-gray-500 mb-1.5">Size</div>
                  <div class="flex gap-1">
                    <button
                      v-for="sz in SIZES"
                      :key="sz.value"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.size ?? 'default') === sz.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('size', sz.value)"
                    >
                      {{ sz.label }}
                    </button>
                  </div>
                </div>

                <!-- Rounded -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Rounded</div>
                  <div class="flex gap-1 flex-wrap">
                    <button
                      v-for="r in ROUNDEDS"
                      :key="r.value"
                      class="px-2.5 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.rounded ?? '') === r.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('rounded', p.rounded === r.value ? undefined : r.value)"
                    >
                      {{ r.label }}
                    </button>
                  </div>
                </div>

                <!-- Elevation -->
                <div v-if="(p.variant ?? 'elevated') === 'elevated'">
                  <div class="text-[11px] text-gray-500 mb-1">Elevation</div>
                  <VTextField
                    :model-value="p.elevation ?? ''"
                    type="number"
                    min="0"
                    max="24"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="2"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('elevation', v !== '' ? Number(v) : undefined)"
                  />
                </div>

                <VDivider />

                <!-- Icons -->
                <div class="grid grid-cols-2 gap-2">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Icon (start)</div>
                    <VTextField
                      :model-value="p.icon_start ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      placeholder="e.g. download"
                      class="border rounded-lg border-neutral-300 overflow-hidden"
                      @update:model-value="v => update('icon_start', v || undefined)"
                    >
                      <template v-if="p.icon_start" #append-inner>
                        <AppIcon :icon="p.icon_start" class="text-[14px] text-gray-500" />
                      </template>
                    </VTextField>
                  </div>
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Icon (end)</div>
                    <VTextField
                      :model-value="p.icon_end ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      placeholder="e.g. arrow_forward"
                      class="border rounded-lg border-neutral-300 overflow-hidden"
                      @update:model-value="v => update('icon_end', v || undefined)"
                    >
                      <template v-if="p.icon_end" #append-inner>
                        <AppIcon :icon="p.icon_end" class="text-[14px] text-gray-500" />
                      </template>
                    </VTextField>
                  </div>
                </div>

                <VDivider />

                <!-- Alignment -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Alignment</div>
                  <div class="flex gap-1">
                    <button
                      v-for="a in ALIGNMENTS"
                      :key="a.value"
                      class="flex-1 h-8 flex items-center justify-center rounded-lg border transition-colors"
                      :class="
                        (p.alignment ?? 'left') === a.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('alignment', a.value)"
                    >
                      <AppIcon :icon="a.icon" class="text-[16px]" />
                    </button>
                  </div>
                </div>

                <!-- Full width -->
                <div class="flex items-center justify-between py-1">
                  <div>
                    <span class="text-[13px] text-gray-700">Full width</span>
                    <p class="text-[10px] text-gray-400">Button spans the full container width</p>
                  </div>
                  <VSwitch
                    :model-value="!!p.block"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('block', v || undefined)"
                    inset
                  />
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
