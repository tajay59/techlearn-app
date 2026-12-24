<template>
  <VSheet class="flex-1 overflow-y-auto flex flex-col">
    <VTabs v-model="tab" color="primary" density="compact">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab" class="flex-1">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component" class="flex flex-col">
        <!-- Level selector (standalone, affects whole block) -->
        <div class="px-4 pt-4 pb-3">
          <div class="text-[11px] text-gray-500 mb-1.5">Heading level</div>
          <VBtnToggle
            :model-value="p.level ?? 'h2'"
            mandatory
            density="compact"
            variant="outlined"
            divided
            rounded="lg"
            class="w-full"
            @update:model-value="v => update('level', v)"
          >
            <VBtn value="h2" class="flex-1">H2</VBtn>
            <VBtn value="h3" class="flex-1">H3</VBtn>
          </VBtnToggle>
        </div>

        <VDivider />

        <!-- Number + Title expansion panels -->
        <VExpansionPanels v-model="openSections" multiple variant="accordion">
          <!-- Number -->
          <VExpansionPanel value="number">
            <VExpansionPanelTitle>Number</VExpansionPanelTitle>
            <VExpansionPanelText>
              <TitleConfigPanel
                :blockId="block.id"
                configKey="numberConfig"
                label="Number"
                :modelValue="p.numberConfig"
                :textValue="p.number ?? '01'"
                :onTextChange="(v: string) => update('number', v)"
                @update:modelValue="v => update('numberConfig', v)"
              />
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Section Title -->
          <VExpansionPanel value="title">
            <VExpansionPanelTitle>Section title</VExpansionPanelTitle>
            <VExpansionPanelText>
              <TitleConfigPanel
                :blockId="block.id"
                configKey="textConfig"
                label="Section title"
                :modelValue="p.textConfig"
                :textValue="p.text ?? ''"
                :onTextChange="(v: string) => update('text', v)"
                @update:modelValue="v => update('textConfig', v)"
              />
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

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import TitleConfigPanel from './TitleConfigPanel.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

// ── Tab & accordion state ──────────────────────────────────────────────────
const tab = ref('component')
const openSections = ref<string[]>(['number', 'title'])
</script>

<style scoped>
/* Gradient preview bar */
.grad-preview {
  width: 100%;
  height: 44px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  flex-shrink: 0;
}

/* Angle compass */
.grad-angle-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}
.grad-compass {
  display: grid;
  grid-template-columns: repeat(3, 26px);
  gap: 2px;
  background: #f1f5f9;
  border-radius: var(--brand-radius);
  padding: 2px;
  flex-shrink: 0;
}
.grad-dir-btn {
  width: 26px;
  height: 26px;
  border: none;
  border-radius: var(--brand-radius);
  background: transparent;
  cursor: pointer;
  color: #94a3b8;
  transition: all 0.1s;
  display: flex;
  align-items: center;
  justify-content: center;
}
.grad-dir-btn:hover {
  background: #e2e8f0;
  color: #374151;
}
.grad-dir-btn--on {
  background: #fff;
  color: #2563eb;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
}
.grad-arrow {
  width: 13px;
  height: 13px;
}
.grad-compass-center {
  width: 26px;
  height: 26px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.grad-compass-val {
  font-size: 8px;
  font-weight: 600;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
  line-height: 1;
}
.grad-angle-input-wrap {
  position: relative;
  flex: 1;
  min-width: 0;
}
.grad-deg-unit {
  position: absolute;
  right: 5px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 10px;
  color: #9ca3af;
  pointer-events: none;
}

/* Gradient bar + pips */
.grad-bar {
  width: 100%;
  height: 16px;
  border-radius: var(--brand-radius);
  position: relative;
  margin-bottom: 8px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.06);
}
.grad-pip {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.2);
  pointer-events: none;
}

/* Stop list */
.grad-stop-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.grad-stop-card {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: var(--brand-radius);
  padding: 5px 7px;
}
.grad-swatch {
  position: relative;
  width: 22px;
  height: 22px;
  border-radius: var(--brand-radius);
  border: 2px solid #e2e8f0;
  flex-shrink: 0;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.12s;
}
.grad-swatch:hover {
  border-color: #93c5fd;
}
.grad-swatch-color {
  width: 100%;
  height: 100%;
}
.grad-swatch-picker {
  position: absolute;
  inset: -4px;
  width: calc(100% + 8px);
  height: calc(100% + 8px);
  opacity: 0;
  cursor: pointer;
}
.grad-hex {
  width: 74px;
  flex-shrink: 0;
}
.grad-pos {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: 1;
  min-width: 0;
}
.grad-pos-val {
  width: 30px;
  text-align: right;
  flex-shrink: 0;
  font-size: 10px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

/* Background image animation */
.bg-anim-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 10px;
  border-radius: var(--brand-radius);
  background: #f8fafc;
  border: 1px solid #f1f5f9;
}
.bg-anim-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}
.bg-anim-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 8px 10px;
  border-radius: var(--brand-radius);
  cursor: pointer;
  border: 1.5px solid #e2e8f0;
  background: #fff;
  text-align: left;
  transition: all 0.15s;
}
.bg-anim-card:hover {
  border-color: #93c5fd;
  background: #f0f9ff;
}
.bg-anim-card--on {
  border-color: #3b82f6;
  background: #eff6ff;
}
.bg-anim-icon {
  color: #64748b;
  display: block;
  width: 20px;
  height: 20px;
  margin-bottom: 2px;
}
.bg-anim-card--on .bg-anim-icon {
  color: #2563eb;
}
.bg-anim-name {
  font-size: 11px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.2;
}
.bg-anim-card--on .bg-anim-name {
  color: #1d4ed8;
}
.bg-anim-desc {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.2;
}

/* Background image thumbnail */
.bg-img-thumb {
  position: relative;
  width: 100%;
  aspect-ratio: 16/9;
  border-radius: var(--brand-radius);
  overflow: hidden;
  background: #111827;
}
.bg-img-thumb img,
.bg-img-thumb video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.bg-img-thumb-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: background 0.15s;
}
.bg-img-thumb:hover .bg-img-thumb-overlay {
  background: rgba(0, 0, 0, 0.5);
}
.bg-img-thumb:hover .side-thumb-change,
.bg-img-thumb:hover .side-thumb-remove {
  opacity: 1;
  transform: translateY(0);
}

/* Dashed empty-state pick button */
.pick-img-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px;
  border-radius: var(--brand-radius);
  border: 1.5px dashed #d1d5db;
  background: #f9fafb;
  font-size: 12px;
  font-weight: 500;
  color: #6b7280;
  cursor: pointer;
  transition: all 0.15s;
}
.pick-img-btn:hover {
  border-color: #93c5fd;
  color: #3b82f6;
  background: #eff6ff;
}

/* Thumbnail action buttons */
.side-thumb-change,
.side-thumb-remove {
  opacity: 0;
  transform: translateY(4px);
  transition:
    opacity 0.15s,
    transform 0.15s;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: var(--brand-radius);
  cursor: pointer;
  border: none;
}
.side-thumb-change {
  background: #3b82f6;
  color: white;
}
.side-thumb-change:hover {
  background: #2563eb;
}
.side-thumb-remove {
  background: rgba(255, 255, 255, 0.15);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.25);
}
.side-thumb-remove:hover {
  background: #ef4444;
  border-color: #ef4444;
}
</style>
