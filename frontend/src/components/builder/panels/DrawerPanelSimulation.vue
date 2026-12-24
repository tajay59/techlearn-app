<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'
import { simHeight, SIM_HEIGHT, simHost, simSiteAllowed } from '@/utils/simulation'
import { isHttps } from '@/utils/safeUrl'
import { useSimulationSites } from '@/composables/useSimulationSites'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// The host, when an https address isn't on an allowed site (Security model SD-7).
const { sites } = useSimulationSites()
const siteRefused = computed(() => {
  const src = typeof p.value.src === 'string' ? p.value.src.trim() : ''
  if (!src || !sites.value || !isHttps(src) || simSiteAllowed(src, sites.value)) return ''
  return simHost(src)
})

// The height readers see: the stored value brought into range, as the viewer reads it.
const height = computed(() => simHeight(p.value.height))
function setHeight(input: HTMLInputElement) {
  const px = simHeight(input.value)
  update('height', `${px}px`)
  input.value = String(px) // show what was kept when the value was out of range
}

const SIM_TYPES = [
  { value: 'sim_electronics', label: 'Electronics' },
  { value: 'sim_physics', label: 'Physics' },
  { value: 'sim_embedded', label: 'Embedded / MCU' },
  { value: 'sim_signal', label: 'Signal processing' },
  { value: 'sim_weather', label: 'Weather model' },
  { value: 'sim_control', label: 'Control system' },
]
</script>

<template>
  <VSheet>
    <VTabs v-model="tab" color="primary">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />
    <VTabsWindow v-model="tab">
      <VTabsWindowItem value="component">
        <div class="flex-1 overflow-y-auto">
          <div class="px-4 py-4 space-y-4">
            <div>
              <label class="field-label">Simulation type</label>
              <div class="grid grid-cols-2 gap-1.5">
                <button
                  v-for="st in SIM_TYPES"
                  :key="st.value"
                  class="px-3 py-2 rounded-lg border text-xs font-medium transition-colors text-left"
                  :class="
                    block.type === st.value
                      ? 'border-blue-400 bg-blue-50 text-blue-700'
                      : 'border-gray-200 text-gray-600 hover:bg-gray-50'
                  "
                  :aria-pressed="block.type === st.value"
                  @click="builder.setSimulationType(block.id, st.value)"
                >
                  {{ st.label }}
                </button>
              </div>
            </div>

            <div>
              <label class="field-label">Embed source URL</label>
              <input
                :value="p.src ?? ''"
                type="text"
                class="sid-input"
                placeholder="https://sim.example.com/embed/…"
                @input="update('src', ($event.target as HTMLInputElement).value)"
              />
              <AddressWarning :value="p.src" kind="frame" />
              <p
                v-if="siteRefused"
                role="alert"
                class="text-st-danger text-[11px] leading-snug mt-1"
              >
                {{ siteRefused }} isn't on the list of simulation sites. The tutorial won't save
                with it; an admin can add the site under Settings, Simulation sites.
              </p>
              <p v-if="sites" class="field-hint">
                Allowed sites: {{ sites.length ? sites.join(', ') : 'none yet' }}.
              </p>
            </div>

            <div>
              <label class="field-label"
                >Title / caption <span class="text-gray-400">(optional)</span></label
              >
              <input
                :value="p.title ?? ''"
                type="text"
                class="sid-input"
                placeholder="Interactive circuit"
                @input="update('title', ($event.target as HTMLInputElement).value)"
              />
            </div>

            <div>
              <label class="field-label" for="sim-height">Height (pixels)</label>
              <input
                id="sim-height"
                :value="height"
                type="number"
                inputmode="numeric"
                class="sid-input"
                :min="SIM_HEIGHT.min"
                :max="SIM_HEIGHT.max"
                step="20"
                @change="setHeight($event.target as HTMLInputElement)"
              />
              <p class="field-hint">{{ SIM_HEIGHT.min }} to {{ SIM_HEIGHT.max }}.</p>
            </div>

            <div class="flex items-center justify-between">
              <span id="sim-fullscreen" class="field-label mb-0">Allow fullscreen</span>
              <button
                type="button"
                role="switch"
                :aria-checked="p.allowFullscreen ?? true"
                aria-labelledby="sim-fullscreen"
                class="w-9 h-5 rounded-full transition-colors relative"
                :class="(p.allowFullscreen ?? true) ? 'bg-blue-500' : 'bg-gray-200'"
                @click="update('allowFullscreen', !(p.allowFullscreen ?? true))"
              >
                <span
                  class="absolute top-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform"
                  :class="(p.allowFullscreen ?? true) ? 'translate-x-4' : 'translate-x-0.5'"
                />
              </button>
            </div>
          </div>
        </div>
      </VTabsWindowItem>
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>

<style scoped>
.sid-input {
  width: 100%;
  padding: 0.375rem 0.625rem;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  font-size: 0.75rem;
  outline: none;
  transition: border-color 0.15s;
}
.sid-input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px #dbeafe;
}
.field-label {
  display: block;
  font-size: 0.75rem;
  color: #4b5563;
  margin-bottom: 0.25rem;
}
.field-hint {
  font-size: 0.6875rem;
  color: #4b5563;
  margin-top: 0.25rem;
}
</style>
