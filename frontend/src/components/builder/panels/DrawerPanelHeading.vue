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

const tab = ref('component')

const LEVELS = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'] as const
</script>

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
        <!-- Level selector -->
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
            <VBtn v-for="l in LEVELS" :key="l" :value="l" class="flex-1 text-[11px]!">
              {{ l.toUpperCase() }}
            </VBtn>
          </VBtnToggle>
        </div>

        <VDivider />

        <TitleConfigPanel
          :blockId="block.id"
          configKey="textConfig"
          label="Heading"
          :modelValue="p.textConfig"
          :textValue="p.text ?? ''"
          :onTextChange="(v: string) => update('text', v)"
          @update:modelValue="v => update('textConfig', v)"
        />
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
