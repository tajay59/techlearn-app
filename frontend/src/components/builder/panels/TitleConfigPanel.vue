<script setup lang="ts">
// The settings of one title or text: its words, font, space, box, animation,
// where it shows, and its accessibility. The parts are in title-config/.
import { ref, computed, watch } from 'vue'
import type { SemanticTag, TextComponentConfig, VisibilityConfig } from '@/types/blocks/textConfig'
import type { HeroProps } from '@/types/blocks/hero'
import { useBuilderStore } from '@/stores/builder'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'
import ContentSection from './title-config/ContentSection.vue'
import TypographySection from './title-config/TypographySection.vue'
import LayoutSection from './title-config/LayoutSection.vue'
import AppearanceSection from './title-config/AppearanceSection.vue'
import AnimationPicker from './title-config/AnimationPicker.vue'
import HoverEffectPicker from './title-config/HoverEffectPicker.vue'
import ContrastChecker from './title-config/ContrastChecker.vue'
import { INHERITED_TEXT } from './title-config/colour'
import { resolveTextContrast } from '@/utils/accessibilityChecks'

const props = defineProps<{
  blockId: string
  configKey: string
  label: string
  modelValue: TextComponentConfig | undefined
  heroProps?: HeroProps
  textValue?: string
  onTextChange?: (value: string) => void
  hideContent?: boolean
  /** See ContentSection */
  defaultTag?: SemanticTag
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: TextComponentConfig): void
}>()

const builder = useBuilderStore()
const mode = ref<'basic' | 'advanced'>('basic')
const MODES = [
  { value: 'basic', label: 'Basic' },
  { value: 'advanced', label: 'Advanced' },
] as const
// The words first; where the panel hasn't got them, their font
const first = () => [props.hideContent ? 'typography' : 'content']
const openSections = ref<string[]>(first())

watch(
  () => props.blockId,
  () => {
    mode.value = 'basic'
    manualBg.value = ''
    openSections.value = first()
  },
)

const cfg = computed<TextComponentConfig>(() => props.modelValue ?? {})
const content = computed(() => cfg.value.content ?? {})
const typo = computed(() => cfg.value.typography ?? {})
const layout = computed(() => cfg.value.layout ?? {})
const appearance = computed(() => cfg.value.appearance ?? {})
const interaction = computed(() => cfg.value.interaction ?? {})
const responsive = computed(() => cfg.value.responsive ?? {})
const a11y = computed(() => cfg.value.accessibility ?? {})

function patch<S extends keyof TextComponentConfig>(
  section: S,
  update: Partial<NonNullable<TextComponentConfig[S]>>,
) {
  const next: TextComponentConfig = {
    ...cfg.value,
    [section]: { ...((cfg.value[section] as object) ?? {}), ...update },
  }
  emit('update:modelValue', next)
  builder.updateProp(props.blockId, props.configKey, next)
}

// ── How well it can be read ─────────────────────────────────────────────────
const manualBg = ref('')
// The hero's text is white unless the author says otherwise
const textColor = computed(() => typo.value.color || (props.heroProps ? '#ffffff' : INHERITED_TEXT))
const isLarge = computed(() => {
  const size = typo.value.fontSize?.desktop
  const px = parseFloat(size ?? '') * (/r?em$/.test(size ?? '') ? 16 : 1)
  if (px) return px >= 24 || (px >= 18.66 && Number(typo.value.fontWeight) >= 700)
  if (props.heroProps) return props.configKey === 'titleConfig'
  const level = (builder.blockById(props.blockId)?.props as { level?: string } | undefined)?.level
  return ['h1', 'h2'].includes(level ?? '')
})
const contrast = computed(() =>
  resolveTextContrast(
    textColor.value,
    builder.blockById(props.blockId) ?? undefined,
    appearance.value.background,
    manualBg.value,
    isLarge.value,
  ),
)

// Other blocks that also use an H1. A block's own level counts where no tag is set.
function isH1(p: Record<string, unknown>, key: string): boolean {
  const tag = (p[key] as TextComponentConfig | undefined)?.content?.semanticTag
  return (tag ?? p.level ?? p.semanticTag) === 'h1'
}
const h1Count = computed(() => {
  const own = builder.blockById(props.blockId)
  if (
    props.hideContent ||
    !own ||
    !isH1({ ...own.props, [props.configKey]: cfg.value }, props.configKey)
  )
    return 0
  return builder.pageTree.layout.filter(
    b =>
      b.id !== props.blockId &&
      ['textConfig', 'titleConfig'].some(key => isH1(b.props as Record<string, unknown>, key)),
  ).length
})

const effectiveText = computed(() => {
  if (props.textValue !== undefined) return props.textValue
  if (props.heroProps) {
    return (
      (props.configKey === 'titleConfig' ? props.heroProps.title : props.heroProps.subtitle) ?? ''
    )
  }
  return ''
})

function patchHeroText(value: string) {
  if (props.onTextChange) {
    props.onTextChange(value)
    return
  }
  const field = props.configKey === 'titleConfig' ? 'title' : 'subtitle'
  builder.updateProp(props.blockId, field, value || undefined)
}

const VISIBILITY_ITEMS = [
  { key: 'hideOnDesktop', label: 'Hide on Desktop' },
  { key: 'hideOnTablet', label: 'Hide on Tablet' },
  { key: 'hideOnMobile', label: 'Hide on Mobile' },
] as const satisfies { key: keyof VisibilityConfig; label: string }[]
</script>

<template>
  <div>
    <div class="flex items-center justify-between gap-4 px-4 pb-3 pt-1">
      <span class="insp-name">Mode</span>
      <ChoiceBar v-model="mode" class="w-48" label="Mode" :options="MODES" />
    </div>

    <VExpansionPanels v-model="openSections" multiple variant="accordion" flat>
      <VExpansionPanel v-if="!hideContent" value="content">
        <VExpansionPanelTitle>Content</VExpansionPanelTitle>
        <VExpansionPanelText>
          <ContentSection
            :label="label"
            :text="effectiveText"
            :content="content"
            :default-tag="defaultTag"
            @text="patchHeroText"
            @patch="patch('content', $event)"
          />
        </VExpansionPanelText>
      </VExpansionPanel>

      <VExpansionPanel value="typography">
        <VExpansionPanelTitle>Typography</VExpansionPanelTitle>
        <VExpansionPanelText>
          <TypographySection
            :key="blockId"
            :typo="typo"
            :contrast="contrast"
            :large="isLarge"
            @patch="patch('typography', $event)"
          />
        </VExpansionPanelText>
      </VExpansionPanel>

      <VExpansionPanel value="layout">
        <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
        <VExpansionPanelText>
          <LayoutSection
            :layout="layout"
            :advanced="mode === 'advanced'"
            @patch="patch('layout', $event)"
            @more="mode = 'advanced'"
          />
        </VExpansionPanelText>
      </VExpansionPanel>

      <VExpansionPanel v-if="mode === 'advanced'" value="appearance">
        <VExpansionPanelTitle>Appearance</VExpansionPanelTitle>
        <VExpansionPanelText>
          <AppearanceSection
            :key="blockId"
            :appearance="appearance"
            @patch="patch('appearance', $event)"
          />
        </VExpansionPanelText>
      </VExpansionPanel>

      <!-- Only the hero has animations -->
      <VExpansionPanel v-if="heroProps && mode === 'advanced'" value="interaction">
        <VExpansionPanelTitle>Interaction</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="space-y-4">
            <p class="insp-hint !mt-0">Animations play in Preview and Mobile modes only.</p>
            <div>
              <div class="insp-label">Entrance animation</div>
              <AnimationPicker
                :model-value="interaction.entrance"
                @update:model-value="patch('interaction', { entrance: $event })"
              />
            </div>
            <div class="insp-part">
              <div class="insp-label">Hover animation</div>
              <HoverEffectPicker
                :model-value="interaction.hover"
                @update:model-value="patch('interaction', { hover: $event })"
              />
            </div>
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>

      <VExpansionPanel value="responsive">
        <VExpansionPanelTitle>Responsive</VExpansionPanelTitle>
        <VExpansionPanelText>
          <SwitchRow
            v-for="item in VISIBILITY_ITEMS"
            :key="item.key"
            :label="item.label"
            :on="!!responsive[item.key]"
            @change="patch('responsive', { [item.key]: $event })"
          />
          <p v-if="!heroProps" class="insp-hint">
            A tablet is a window under 1024 px wide, a mobile under 768 px. While you edit, the text
            stays on the page.
          </p>
        </VExpansionPanelText>
      </VExpansionPanel>

      <VExpansionPanel value="accessibility">
        <VExpansionPanelTitle>Accessibility</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="space-y-4">
            <ContrastChecker v-model="manualBg" :text-color="textColor" :result="contrast" />
            <VAlert v-if="h1Count > 0" type="warning" variant="tonal" density="compact">
              {{ h1Count }} other block{{ h1Count > 1 ? 's are' : ' is' }} also using H1
            </VAlert>
            <!-- A paragraph can't have one: screen readers read its text -->
            <VTextField
              v-if="!hideContent"
              :model-value="a11y.ariaLabel ?? ''"
              label="ARIA label"
              placeholder="Describe this element for screen readers"
              @update:model-value="patch('accessibility', { ariaLabel: $event || undefined })"
            />
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>
    </VExpansionPanels>
  </div>
</template>
