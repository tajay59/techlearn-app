<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type {
  TextComponentConfig,
  TypographyConfig,
  LayoutConfig,
  AppearanceConfig,
  AnimationConfig,
  VisibilityConfig,
  AccessibilityConfig,
  TextAlignment,
  SemanticTag,
  TextTransform,
  FontStyle,
  Position,
  Overflow,
  BlendMode,
} from '@/types/blocks/textConfig'
import { VARIABLE_FONT_AXES } from '@/types/blocks/textConfig'
import type { HeroProps } from '@/types/blocks/hero'
import { useBuilderStore } from '@/stores/builder'
import { useEditorPrefsStore } from '@/stores/editorPrefs'
import { FONT_OPTIONS, WEIGHT_OPTIONS } from '@/composables/useBlockPanel'
import ResponsiveInput from './title-config/ResponsiveInput.vue'
import TextShadowInput from './title-config/TextShadowInput.vue'
import AnimationPicker from './title-config/AnimationPicker.vue'
import HoverEffectPicker from './title-config/HoverEffectPicker.vue'
import ContrastChecker from './title-config/ContrastChecker.vue'

const props = defineProps<{
  blockId: string
  configKey: string
  label: string
  modelValue: TextComponentConfig | undefined
  heroProps?: HeroProps
  textValue?: string
  onTextChange?: (value: string) => void
  hideContent?: boolean
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: TextComponentConfig): void
}>()

const builder = useBuilderStore()
const prefs = useEditorPrefsStore()
const mode = ref<'basic' | 'advanced'>('basic')
const search = ref('')
const openSections = ref<string[]>(['typography'])
const showAdvTypo = ref(false)

watch(
  () => props.blockId,
  () => {
    mode.value = 'basic'
    openSections.value = ['typography']
    showAdvTypo.value = false
    radiusLinked.value = true
  },
)

// ── Config accessors ──────────────────────────────────────────────────────────

const cfg = computed<TextComponentConfig>(() => props.modelValue ?? {})
const content = computed(() => cfg.value.content ?? {})
const typo = computed(() => cfg.value.typography ?? {})
const layout = computed(() => cfg.value.layout ?? {})
const appearance = computed(() => cfg.value.appearance ?? {})
const interaction = computed(() => cfg.value.interaction ?? {})
const responsive = computed(() => cfg.value.responsive ?? {})
const a11y = computed(() => cfg.value.accessibility ?? {})

// ── Patch helpers ─────────────────────────────────────────────────────────────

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

function patchContent(update: Partial<typeof content.value>) {
  patch('content', update)
}
function patchTypo(update: Partial<TypographyConfig>) {
  patch('typography', update)
}
function patchLayout(update: Partial<LayoutConfig>) {
  patch('layout', update)
}
function patchAppearance(update: Partial<AppearanceConfig>) {
  patch('appearance', update)
}
function patchInteraction(update: Partial<AnimationConfig>) {
  patch('interaction', update)
}
function patchResponsive(update: Partial<VisibilityConfig>) {
  patch('responsive', update)
}
function patchA11y(update: Partial<AccessibilityConfig>) {
  patch('accessibility', update)
}

// ── Variable font detection ───────────────────────────────────────────────────

const variableAxes = computed(() => {
  const family = (typo.value.fontFamily ?? '').split(',')[0].replace(/['"`]/g, '').trim()
  return family ? (VARIABLE_FONT_AXES[family] ?? null) : null
})

// ── Search dim logic ──────────────────────────────────────────────────────────

const SECTION_KEYWORDS: Record<string, string[]> = {
  content: ['text', 'semantic', 'tag', 'transform', 'max-width', 'h1', 'h2', 'uppercase'],
  typography: [
    'font',
    'size',
    'weight',
    'color',
    'alignment',
    'line',
    'letter',
    'shadow',
    'stroke',
    'italic',
  ],
  layout: ['margin', 'padding', 'width', 'height', 'position', 'overflow', 'z-index', 'min', 'max'],
  appearance: ['background', 'border', 'radius', 'opacity', 'blend'],
  interaction: [
    'animation',
    'entrance',
    'hover',
    'fade',
    'slide',
    'zoom',
    'blur',
    'easing',
    'delay',
    'duration',
  ],
  responsive: ['hide', 'desktop', 'tablet', 'mobile', 'breakpoint', 'visibility'],
  accessibility: ['contrast', 'aria', 'wcag', 'role', 'screen reader'],
}

function sectionVisible(key: string): boolean {
  if (!search.value) return true
  const term = search.value.toLowerCase()
  const kw = SECTION_KEYWORDS[key] ?? []
  return key.includes(term) || kw.some(k => k.includes(term))
}

// ── H1 duplicate warning ──────────────────────────────────────────────────────

const h1Count = computed(() => {
  if (content.value.semanticTag !== 'h1') return 0
  return builder.pageTree.layout.filter(b => {
    if (b.id === props.blockId) return false
    const p = b.props as Record<string, unknown>
    const tc = p[props.configKey] as TextComponentConfig | undefined
    return (
      tc?.content?.semanticTag === 'h1' ||
      (p.title !== undefined && !tc && p.semanticTag === 'h1') ||
      (!tc && (p.level === 'h1' || p.semanticTag === 'h1'))
    )
  }).length
})

// ── Pinned fields ─────────────────────────────────────────────────────────────

const pinnedFields = computed(() => prefs.getPinnedFields(`${props.blockId}.${props.configKey}`))
function pinKey(_s: string) {
  return `${props.blockId}.${props.configKey}`
}

// ── Effective text (Content textarea) ─────────────────────────────────────────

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

// ── Appearance: border radius link ────────────────────────────────────────────

const radiusLinked = ref(true)

function setRadius(value: string) {
  if (radiusLinked.value) {
    patchAppearance({
      borderRadius: value,
      borderTopLeftRadius: undefined,
      borderTopRightRadius: undefined,
      borderBottomRightRadius: undefined,
      borderBottomLeftRadius: undefined,
    })
  }
}

// ── Color opacity helpers ─────────────────────────────────────────────────

function colorToBaseHex(color: string): string {
  if (!color) return '#374151'
  if (color.startsWith('#')) return color.slice(0, 7)
  const m = color.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/)
  if (m) {
    const r = parseInt(m[1]),
      g = parseInt(m[2]),
      b = parseInt(m[3])
    return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`
  }
  return color
}

const colorOpacity = computed<number>(() => {
  const c = typo.value.color ?? ''
  const m = c.match(/rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*([\d.]+)\s*\)/)
  if (m) return Math.round(parseFloat(m[1]) * 100)
  if (/^#[0-9a-fA-F]{8}$/.test(c)) return Math.round((parseInt(c.slice(7, 9), 16) / 255) * 100)
  return 100
})

function applyColorOpacity(color: string, pct: number): string {
  const hex = colorToBaseHex(color)
  const r = parseInt(hex.slice(1, 3), 16)
  const g = parseInt(hex.slice(3, 5), 16)
  const b = parseInt(hex.slice(5, 7), 16)
  if (pct >= 100) return hex
  return `rgba(${r}, ${g}, ${b}, ${(pct / 100).toFixed(2)})`
}

// ── Option lists ──────────────────────────────────────────────────────────────

const TEXT_TRANSFORM_OPTIONS: { value: TextTransform; label: string }[] = [
  { value: 'none', label: 'Aa' },
  { value: 'uppercase', label: 'AA' },
  { value: 'lowercase', label: 'aa' },
  { value: 'capitalize', label: 'Aa Cap' },
]

const ALIGNMENT_OPTIONS: { value: TextAlignment; icon: string }[] = [
  { value: 'left', icon: 'format_align_left' },
  { value: 'center', icon: 'format_align_center' },
  { value: 'right', icon: 'format_align_right' },
  { value: 'justify', icon: 'format_align_justify' },
]

const FONT_STYLE_OPTIONS: { label: string; value: FontStyle }[] = [
  { label: 'Normal', value: 'normal' },
  { label: 'Italic', value: 'italic' },
  { label: 'Oblique', value: 'oblique' },
]

const POSITION_OPTIONS: { label: string; value: Position }[] = [
  { label: 'Static', value: 'static' },
  { label: 'Relative', value: 'relative' },
  { label: 'Absolute', value: 'absolute' },
  { label: 'Sticky', value: 'sticky' },
]

const OVERFLOW_OPTIONS: { label: string; value: Overflow }[] = [
  { label: 'Visible', value: 'visible' },
  { label: 'Hidden', value: 'hidden' },
  { label: 'Scroll', value: 'scroll' },
  { label: 'Auto', value: 'auto' },
]

const BLEND_MODE_OPTIONS = [
  'normal',
  'multiply',
  'screen',
  'overlay',
  'darken',
  'lighten',
  'color-dodge',
  'color-burn',
  'hard-light',
  'soft-light',
  'difference',
  'exclusion',
  'hue',
  'saturation',
  'color',
  'luminosity',
]

// Must cover every SemanticTag (types/blocks/textConfig.ts), or saved h5/h6 titles show a blank select.
const SEMANTIC_TAG_OPTIONS = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'span'] as const

const VISIBILITY_ITEMS = [
  { key: 'hideOnDesktop', label: 'Hide on Desktop', icon: 'desktop_windows' },
  { key: 'hideOnTablet', label: 'Hide on Tablet', icon: 'tablet' },
  { key: 'hideOnMobile', label: 'Hide on Mobile', icon: 'smartphone' },
] as const
</script>

<template>
  <div>
    <!-- ── Header ─────────────────────────────────────────────────────────── -->
    <!-- <VSheet class="px-4 py-3 flex items-center gap-3 border-b shrink-0">
      <VAvatar color="primary" size="28" rounded="sm">
        <AppIcon icon="edit" class="text-[15px]!" />
      </VAvatar>
      <div>
        <div class="text-xs font-semibold text-gray-700">{{ label }}</div>
        <div class="text-[9px] text-gray-400 uppercase tracking-wider">Text config</div>
      </div>
    </VSheet> -->

    <div>
      <!-- ── Pinned bar ────────────────────────────────────────────────────── -->
      <VSheet v-if="pinnedFields.length" color="var(--b-surface)" class="px-4 pt-3 pb-2.5 border-b">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-1.5">
            <AppIcon
              icon="push_pin"
              class="text-[14px]! text-amber-400"
              style="font-variation-settings:"
            />
            <span class="text-[10px] font-semibold uppercase tracking-widest text-gray-400"
              >Pinned</span
            >
          </div>
          <VBtn
            variant="plain"
            size="x-small"
            @click="pinnedFields.forEach(f => prefs.togglePin(pinKey(''), f))"
          >
            Clear all
          </VBtn>
        </div>
        <div class="divide-y divide-gray-100">
          <div v-for="field in pinnedFields" :key="field" class="flex items-center h-7 gap-2">
            <span class="flex-1 text-[11px] text-gray-500 truncate">{{ field }}</span>
            <VBtn icon variant="plain" size="x-small" @click="prefs.togglePin(pinKey(''), field)">
              <AppIcon
                icon="push_pin"
                class="text-[12px]! text-amber-400"
                style="font-variation-settings:"
              />
            </VBtn>
          </div>
        </div>
      </VSheet>

      <!-- ── Search ────────────────────────────────────────────────────────── -->
      <!-- <div class="px-4 pt-3 pb-2">
        <VTextField
          v-model="search"
          density="compact"
          variant="solo-inverted"
          placeholder="Search settings…"
          hide-details
          prepend-inner-icon="mdi-magnify"
          class=" "
          rounded="lg"
          flat 
          border
        >
        <template #prepend-inner="{isActive,isFocused}" >          
          <svg class="h-5 w-6 z-10" viewBox="0 0 24 24"> <path d="M0 0h24v24H0z" fill="none" /> <g fill="none" > <path  fill="currentColor" d="M19 11a8 8 0 1 1-16 0a8 8 0 0 1 16 0" opacity=".16" /> <path :class="[isFocused.value ? 'stroke-neutral-300' : 'stroke-neutral-600']" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="m21 21l-4.343-4.343m0 0A8 8 0 1 0 5.343 5.343a8 8 0 0 0 11.314 11.314" /> </g> </svg>
        </template>
      </VTextField>
      </div> -->

      <!-- ── Mode toggle ───────────────────────────────────────────────────── -->
      <VSheet color="var(--b-surface)" class="flex items-center justify-between px-4 py-2 border-y">
        <span class="text-[10px] font-semibold uppercase tracking-widest text-gray-400">Mode</span>
        <VBtnToggle v-model="mode" density="compact" variant="outlined" divided mandatory rounded>
          <VBtn value="basic" size="small">Basic</VBtn>
          <VBtn value="advanced" size="small">Advanced</VBtn>
        </VBtnToggle>
      </VSheet>

      <!-- ── Accordion sections ────────────────────────────────────────────── -->
      <VExpansionPanels v-model="openSections" multiple variant="accordion" flat>
        <!-- 1. Content ─────────────────────────────────────────────────────── -->
        <VExpansionPanel
          v-if="!hideContent"
          value="content"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('content') }"
        >
          <VExpansionPanelTitle>Content</VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <!-- Text -->
              <VTextarea
                :model-value="effectiveText"
                :label="`${label} text`"
                :rows="3"
                density="comfortable"
                variant="solo-inverted"
                hide-details
                auto-grow
                flat
                rounded="lg"
                class="border-2 rounded-2xl border-neutral-300 overflow-hidden"
                @update:model-value="patchHeroText($event)"
              />

              <!-- Semantic tag -->
              <VSelect
                :model-value="content.semanticTag ?? 'h1'"
                :items="SEMANTIC_TAG_OPTIONS"
                label="Semantic tag"
                density="compact"
                variant="solo-inverted"
                hide-details
                flat
                @update:model-value="patchContent({ semanticTag: $event as SemanticTag })"
              />

              <!-- Text transform -->
              <div>
                <div class="field-label">Text transform</div>
                <VBtnToggle
                  :model-value="content.textTransform ?? 'none'"
                  density="compact"
                  variant="outlined"
                  divided
                  mandatory
                  rounded
                  class="w-full"
                  @update:model-value="patchContent({ textTransform: $event as TextTransform })"
                >
                  <VBtn
                    v-for="t in TEXT_TRANSFORM_OPTIONS"
                    :key="t.value"
                    :value="t.value"
                    size="small"
                    class="flex-1"
                  >
                    {{ t.label }}
                  </VBtn>
                </VBtnToggle>
              </div>

              <!-- Max width -->
              <div>
                <div class="field-label">Max width</div>
                <div class="flex items-center gap-2">
                  <VTextField
                    :model-value="content.maxWidth ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    flat
                    placeholder="auto"
                    style="width: 110px; flex-shrink: 0"
                    @update:model-value="patchContent({ maxWidth: $event || undefined })"
                  />
                  <VBtnToggle
                    :model-value="content.maxWidth ?? 'auto'"
                    density="compact"
                    variant="outlined"
                    divided
                    rounded
                    @update:model-value="
                      patchContent({ maxWidth: $event === 'auto' ? undefined : ($event as string) })
                    "
                  >
                    <VBtn
                      v-for="p in ['auto', '600px', '800px', '100%']"
                      :key="p"
                      :value="p"
                      size="x-small"
                      >{{ p }}</VBtn
                    >
                  </VBtnToggle>
                </div>
              </div>
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 2. Typography ──────────────────────────────────────────────────── -->
        <VExpansionPanel
          value="typography"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('typography') }"
        >
          <VExpansionPanelTitle>Typography</VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <!-- Font family -->
              <VAutocomplete
                :model-value="typo.fontFamily ?? null"
                :items="FONT_OPTIONS"
                item-title="label"
                item-value="value"
                label="Font family"
                placeholder="Default"
                density="compact"
                variant="solo-inverted"
                hide-details
                flat
                clearable
                class="border rounded-xl border-neutral-300 overflow-hidden"
                @update:model-value="patchTypo({ fontFamily: $event || undefined })"
              >
                <template #item="{ props: itemProps, item }">
                  <VListItem
                    v-bind="itemProps"
                    :style="item.value ? { fontFamily: item.value } : {}"
                  />
                </template>
              </VAutocomplete>

              <!-- Font weight -->
              <div class="flex gap-2 items-start">
                <VSelect
                  :model-value="typo.fontWeight ?? null"
                  :items="WEIGHT_OPTIONS"
                  item-title="label"
                  item-value="value"
                  label="Font weight"
                  placeholder="Default"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  clearable
                  class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
                  @update:model-value="patchTypo({ fontWeight: $event || undefined })"
                />
                <div
                  class="w-8 h-8 flex items-center justify-center border border-gray-200 rounded bg-gray-50 text-sm shrink-0 mt-1"
                  :style="{ fontFamily: typo.fontFamily, fontWeight: typo.fontWeight }"
                >
                  Aa
                </div>
              </div>

              <!-- Variable font axis -->
              <template v-if="variableAxes?.wght">
                <div class="flex justify-between items-center">
                  <span class="text-xs text-gray-600">Variable weight</span>
                  <span class="text-[10px] font-mono text-gray-400">{{
                    typo.variableFontAxes?.wght ?? variableAxes.wght[2]
                  }}</span>
                </div>
                <VSlider
                  :model-value="typo.variableFontAxes?.wght ?? variableAxes.wght[2]"
                  :min="variableAxes.wght[0]"
                  :max="variableAxes.wght[1]"
                  :step="1"
                  hide-details
                  @update:model-value="
                    patchTypo({
                      variableFontAxes: {
                        ...(typo.variableFontAxes ?? {}),
                        wght: $event as number,
                      },
                    })
                  "
                />
                <VChip color="#7b1fa2" size="small" variant="tonal">
                  <template #prepend>
                    <AppIcon icon="bolt" class="text-[10px]! mr-1" />
                  </template>
                  {{ (typo.fontFamily ?? '').split(',')[0].replace(/['"`]/g, '').trim() }}
                </VChip>
              </template>

              <!-- Size / Line / Spacing -->
              <div class="flex flex-col gap-2">
                <div class="field-label">Size / Line / Spacing</div>
                <ResponsiveInput
                  label="Font size"
                  :modelValue="typo.fontSize"
                  placeholder="2rem"
                  @update:modelValue="patchTypo({ fontSize: $event })"
                />
                <ResponsiveInput
                  label="Line height"
                  :modelValue="typo.lineHeight"
                  placeholder="1.2"
                  @update:modelValue="patchTypo({ lineHeight: $event })"
                />
                <ResponsiveInput
                  label="Letter spacing"
                  :modelValue="typo.letterSpacing"
                  placeholder="0em"
                  @update:modelValue="patchTypo({ letterSpacing: $event })"
                />
              </div>

              <!-- Color -->
              <div>
                <div class="field-label">Color</div>
                <div class="flex items-center gap-2">
                  <div
                    class="w-7 h-7 rounded border border-gray-200 shrink-0 shadow-inner"
                    :style="{ backgroundColor: typo.color || '#374151' }"
                  />
                  <VTextField
                    :model-value="typo.color ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="inherit"
                    class="flex-1 font-mono border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchTypo({ color: $event || undefined })"
                  />
                  <input
                    :value="colorToBaseHex(typo.color || '#374151')"
                    type="color"
                    class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
                    @change="
                      patchTypo({
                        color: applyColorOpacity(
                          ($event.target as HTMLInputElement).value,
                          colorOpacity,
                        ),
                      })
                    "
                  />
                </div>
                <!-- Color opacity -->
                <div class="mt-2">
                  <div class="flex justify-between items-center mb-1">
                    <span class="text-[11px] text-gray-500">Opacity</span>
                    <span class="text-[10px] font-mono text-gray-400">{{ colorOpacity }}%</span>
                  </div>
                  <VSlider
                    :model-value="colorOpacity"
                    :min="0"
                    :max="100"
                    :step="1"
                    hide-details
                    density="compact"
                    color="primary"
                    @update:model-value="
                      v =>
                        patchTypo({
                          color: applyColorOpacity(typo.color || '#374151', v as number),
                        })
                    "
                  />
                </div>
              </div>

              <!-- Alignment -->
              <div>
                <div class="field-label">Alignment</div>
                <VBtnToggle
                  :model-value="typo.alignment?.desktop ?? 'left'"
                  density="compact"
                  variant="outlined"
                  divided
                  mandatory
                  @update:model-value="
                    patchTypo({
                      alignment: { ...(typo.alignment ?? {}), desktop: $event as TextAlignment },
                    })
                  "
                >
                  <VBtn v-for="a in ALIGNMENT_OPTIONS" :key="a.value" :value="a.value" size="small">
                    <AppIcon :icon="a.icon" class="text-[18px]!" />
                  </VBtn>
                </VBtnToggle>
              </div>

              <!-- Advanced typography toggle -->
              <VBtn
                variant="plain"
                size="small"
                class="w-full justify-between px-0!"
                @click="showAdvTypo = !showAdvTypo"
              >
                <span class="text-[11px] text-gray-400">Advanced typography</span>
                <AppIcon
                  icon="chevron_right"
                  class="text-[14px]! text-gray-300 transition-transform"
                  :class="{ 'rotate-90': showAdvTypo }"
                />
              </VBtn>

              <!-- Advanced typography content -->
              <VExpandTransition>
                <div v-if="showAdvTypo" class="space-y-4 pt-2 border-t border-gray-100">
                  <!-- Font style -->
                  <div>
                    <div class="field-label">Font style</div>
                    <VBtnToggle
                      :model-value="typo.fontStyle ?? 'normal'"
                      density="compact"
                      variant="outlined"
                      divided
                      mandatory
                      rounded
                      class="w-full"
                      @update:model-value="patchTypo({ fontStyle: $event as FontStyle })"
                    >
                      <VBtn
                        v-for="o in FONT_STYLE_OPTIONS"
                        :key="o.value"
                        :value="o.value"
                        size="small"
                        class="flex-1"
                        >{{ o.label }}</VBtn
                      >
                    </VBtnToggle>
                  </div>

                  <!-- Text decoration -->
                  <VTextField
                    :model-value="typo.textDecoration ?? ''"
                    label="Text decoration"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="none"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchTypo({ textDecoration: $event || undefined })"
                  />

                  <!-- Word spacing -->
                  <ResponsiveInput
                    label="Word spacing"
                    :modelValue="typo.wordSpacing"
                    placeholder="0em"
                    @update:modelValue="patchTypo({ wordSpacing: $event })"
                  />

                  <!-- Text shadow -->
                  <TextShadowInput
                    :modelValue="typo.textShadow"
                    @update:modelValue="patchTypo({ textShadow: $event })"
                  />

                  <!-- Text stroke -->
                  <div>
                    <div class="field-label">Text stroke</div>
                    <div class="flex items-center gap-2">
                      <VTextField
                        :model-value="typo.textStroke?.width ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        hide-details
                        placeholder="0px"
                        class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
                        @update:model-value="
                          patchTypo({
                            textStroke: {
                              ...(typo.textStroke ?? { color: '#000' }),
                              width: $event,
                            },
                          })
                        "
                      />
                      <input
                        :value="typo.textStroke?.color || '#000000'"
                        type="color"
                        class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
                        @change="
                          patchTypo({
                            textStroke: {
                              ...(typo.textStroke ?? { width: '1px' }),
                              color: ($event.target as HTMLInputElement).value,
                            },
                          })
                        "
                      />
                    </div>
                  </div>
                </div>
              </VExpandTransition>
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 3. Layout ──────────────────────────────────────────────────────── -->
        <VExpansionPanel
          value="layout"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('layout') }"
        >
          <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <!-- Margin box model -->
              <div>
                <div class="field-label">Margin</div>
                <VSheet
                  rounded="xl"
                  color="var(--b-surface)"
                  border
                  class="p-3 flex flex-col items-center gap-2"
                >
                  <VTextField
                    :model-value="layout.marginTop ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchLayout({ marginTop: $event || undefined })"
                  />
                  <div class="flex items-center gap-3">
                    <VTextField
                      :model-value="layout.marginLeft ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="patchLayout({ marginLeft: $event || undefined })"
                    />
                    <VSheet
                      rounded
                      border
                      width="56"
                      height="40"
                      class="flex items-center justify-center"
                    >
                      <span class="text-[8px] font-bold text-gray-300 uppercase tracking-tighter"
                        >Margin</span
                      >
                    </VSheet>
                    <VTextField
                      :model-value="layout.marginRight ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="patchLayout({ marginRight: $event || undefined })"
                    />
                  </div>
                  <VTextField
                    :model-value="layout.marginBottom ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchLayout({ marginBottom: $event || undefined })"
                  />
                </VSheet>
              </div>

              <!-- Padding box model -->
              <div>
                <div class="field-label">Padding</div>
                <VSheet
                  rounded="xl"
                  color="var(--b-surface)"
                  border
                  class="p-3 flex flex-col items-center gap-2"
                >
                  <VTextField
                    :model-value="layout.paddingTop ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchLayout({ paddingTop: $event || undefined })"
                  />
                  <div class="flex items-center gap-3">
                    <VTextField
                      :model-value="layout.paddingLeft ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="patchLayout({ paddingLeft: $event || undefined })"
                    />
                    <VSheet
                      rounded
                      border
                      width="56"
                      height="40"
                      class="flex items-center justify-center"
                    >
                      <span class="text-[8px] font-bold text-gray-300 uppercase tracking-tighter"
                        >Padding</span
                      >
                    </VSheet>
                    <VTextField
                      :model-value="layout.paddingRight ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="patchLayout({ paddingRight: $event || undefined })"
                    />
                  </div>
                  <VTextField
                    :model-value="layout.paddingBottom ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    class="box-input border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchLayout({ paddingBottom: $event || undefined })"
                  />
                </VSheet>
              </div>

              <!-- Width -->
              <ResponsiveInput
                :modelValue="layout.width"
                label="Width"
                placeholder="100%"
                @update:modelValue="patchLayout({ width: $event })"
              />

              <!-- Show more (basic mode) -->
              <div v-if="mode === 'basic'">
                <VBtn
                  variant="plain"
                  size="small"
                  class="w-full justify-between px-0!"
                  @click="mode = 'advanced'"
                >
                  <span class="text-[11px] text-gray-400">Show more</span>
                  <AppIcon icon="chevron_right" class="text-[14px]! text-gray-300" />
                </VBtn>
              </div>

              <!-- Advanced layout fields -->
              <template v-if="mode === 'advanced'">
                <ResponsiveInput
                  :modelValue="layout.height"
                  label="Height"
                  placeholder="auto"
                  @update:modelValue="patchLayout({ height: $event })"
                />

                <div class="grid grid-cols-2 gap-2">
                  <VTextField
                    :model-value="layout.minWidth ?? ''"
                    label="Min W"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    @update:model-value="patchLayout({ minWidth: $event || undefined })"
                  />
                  <VTextField
                    :model-value="layout.maxWidth?.desktop ?? ''"
                    label="Max W"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="none"
                    @update:model-value="
                      patchLayout({ maxWidth: { desktop: $event || undefined } })
                    "
                  />
                  <VTextField
                    :model-value="layout.minHeight ?? ''"
                    label="Min H"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    @update:model-value="patchLayout({ minHeight: $event || undefined })"
                  />
                  <VTextField
                    :model-value="layout.maxHeight?.desktop ?? ''"
                    label="Max H"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="none"
                    @update:model-value="
                      patchLayout({ maxHeight: { desktop: $event || undefined } })
                    "
                  />
                </div>

                <!-- Position -->
                <div>
                  <div class="field-label">Position</div>
                  <VBtnToggle
                    :model-value="layout.position ?? 'static'"
                    density="compact"
                    variant="outlined"
                    divided
                    mandatory
                    rounded
                    class="w-full"
                    @update:model-value="patchLayout({ position: $event as Position })"
                  >
                    <VBtn
                      v-for="o in POSITION_OPTIONS"
                      :key="o.value"
                      :value="o.value"
                      size="small"
                      class="flex-1"
                      >{{ o.label }}</VBtn
                    >
                  </VBtnToggle>
                </div>

                <!-- Z-index -->
                <VNumberInput
                  :model-value="layout.zIndex ?? null"
                  label="Z-index"
                  density="compact"
                  variant="solo-inverted"
                  hide-details
                  :min="-999"
                  :max="9999"
                  control-variant="split"
                  @update:model-value="patchLayout({ zIndex: $event ?? undefined })"
                />

                <!-- Overflow -->
                <div>
                  <div class="field-label">Overflow</div>
                  <VBtnToggle
                    :model-value="layout.overflow ?? 'visible'"
                    density="compact"
                    variant="outlined"
                    divided
                    mandatory
                    rounded
                    class="w-full"
                    @update:model-value="patchLayout({ overflow: $event as Overflow })"
                  >
                    <VBtn
                      v-for="o in OVERFLOW_OPTIONS"
                      :key="o.value"
                      :value="o.value"
                      size="small"
                      class="flex-1"
                      >{{ o.label }}</VBtn
                    >
                  </VBtnToggle>
                </div>
              </template>
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 4. Appearance (advanced only) ─────────────────────────────────── -->
        <VExpansionPanel
          v-if="mode === 'advanced'"
          value="appearance"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('appearance') }"
        >
          <VExpansionPanelTitle>
            Appearance
            <VChip size="x-small" class="ml-2" variant="tonal">Advanced</VChip>
          </VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <!-- Background -->
              <div>
                <div class="field-label">Background</div>
                <div class="flex items-center gap-2">
                  <div
                    class="w-7 h-7 rounded border border-gray-200 shrink-0"
                    :style="{ background: appearance.background || 'transparent' }"
                  />
                  <VTextField
                    :model-value="appearance.background ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="transparent"
                    class="flex-1 font-mono border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchAppearance({ background: $event || undefined })"
                  />
                  <input
                    :value="appearance.background || '#ffffff'"
                    type="color"
                    class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
                    @change="
                      patchAppearance({ background: ($event.target as HTMLInputElement).value })
                    "
                  />
                </div>
              </div>

              <!-- Border -->
              <div>
                <div class="field-label">Border</div>
                <div class="flex items-center gap-2">
                  <VTextField
                    :model-value="appearance.borderWidth ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    placeholder="0px"
                    class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchAppearance({ borderWidth: $event || undefined })"
                  />
                  <VSelect
                    :model-value="appearance.borderStyle ?? 'solid'"
                    :items="['none', 'solid', 'dashed', 'dotted', 'double']"
                    density="compact"
                    variant="solo-inverted"
                    hide-details
                    class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="patchAppearance({ borderStyle: $event || undefined })"
                  />
                  <div
                    class="w-7 h-7 rounded border border-gray-200 shrink-0 overflow-hidden cursor-pointer"
                  >
                    <input
                      :value="appearance.borderColor || '#000000'"
                      type="color"
                      class="w-9 h-9 -m-1 cursor-pointer"
                      @change="
                        patchAppearance({ borderColor: ($event.target as HTMLInputElement).value })
                      "
                    />
                  </div>
                </div>
              </div>

              <!-- Border radius -->
              <div>
                <div class="flex items-center justify-between mb-1.5">
                  <span class="field-label mb-0!">Border radius</span>
                  <VBtn
                    icon
                    variant="plain"
                    size="x-small"
                    :color="radiusLinked ? 'primary' : undefined"
                    @click="radiusLinked = !radiusLinked"
                  >
                    <AppIcon :icon="radiusLinked ? 'link' : 'link_off'" class="text-[14px]!" />
                  </VBtn>
                </div>
                <VTextField
                  v-if="radiusLinked"
                  :model-value="appearance.borderRadius ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  hide-details
                  placeholder="0px"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  @update:model-value="setRadius($event)"
                />
                <div
                  v-else
                  class="grid grid-cols-2 gap-1.5 p-2 bg-gray-50 rounded-lg border border-gray-100"
                >
                  <div class="relative">
                    <VTextField
                      :model-value="appearance.borderTopLeftRadius ?? ''"
                      label="Top left"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      @update:model-value="
                        patchAppearance({ borderTopLeftRadius: $event || undefined })
                      "
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                    />
                  </div>
                  <div class="relative">
                    <VTextField
                      :model-value="appearance.borderTopRightRadius ?? ''"
                      label="Top Right"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      @update:model-value="
                        patchAppearance({ borderTopRightRadius: $event || undefined })
                      "
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                    />
                  </div>
                  <div class="relative">
                    <VTextField
                      :model-value="appearance.borderBottomLeftRadius ?? ''"
                      label="Bottom Left"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      @update:model-value="
                        patchAppearance({ borderBottomLeftRadius: $event || undefined })
                      "
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                    />
                  </div>
                  <div class="relative">
                    <VTextField
                      :model-value="appearance.borderBottomRightRadius ?? ''"
                      label="Bottom Right"
                      density="compact"
                      variant="solo-inverted"
                      hide-details
                      @update:model-value="
                        patchAppearance({ borderBottomRightRadius: $event || undefined })
                      "
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                    />
                  </div>
                </div>
              </div>

              <!-- Opacity -->
              <div>
                <div class="flex justify-between items-center mb-1">
                  <span class="field-label mb-0!">Opacity</span>
                  <span class="text-[10px] font-mono text-gray-400"
                    >{{ appearance.opacity ?? 100 }}%</span
                  >
                </div>
                <VSlider
                  :model-value="appearance.opacity ?? 100"
                  :min="0"
                  :max="100"
                  :step="1"
                  hide-details
                  @update:model-value="patchAppearance({ opacity: $event as number })"
                />
              </div>

              <!-- Blend mode -->
              <VSelect
                :model-value="appearance.blendMode ?? 'normal'"
                :items="BLEND_MODE_OPTIONS"
                label="Blend mode"
                density="compact"
                variant="solo-inverted"
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                @update:model-value="patchAppearance({ blendMode: $event as BlendMode })"
              />
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 5. Interaction (advanced only) ────────────────────────────────── -->
        <VExpansionPanel
          v-if="mode === 'advanced'"
          value="interaction"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('interaction') }"
        >
          <VExpansionPanelTitle>
            Interaction
            <VChip size="x-small" class="ml-2" color="primary" variant="tonal">Advanced</VChip>
          </VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <VAlert type="info" variant="tonal" density="compact" class="text-[11px]">
                Animations play in Preview and Mobile modes only.
              </VAlert>

              <div class="space-y-2">
                <div class="text-[10px] font-semibold uppercase tracking-widest text-gray-400">
                  Entrance animation
                </div>
                <AnimationPicker
                  :modelValue="interaction.entrance"
                  @update:modelValue="patchInteraction({ entrance: $event })"
                />
              </div>

              <div class="pt-3 space-y-2 border-t border-gray-100">
                <div class="text-[10px] font-semibold uppercase tracking-widest text-gray-400">
                  Hover animation
                </div>
                <HoverEffectPicker
                  :modelValue="interaction.hover"
                  @update:modelValue="patchInteraction({ hover: $event })"
                />
              </div>
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 6. Responsive ──────────────────────────────────────────────────── -->
        <VExpansionPanel
          value="responsive"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('responsive') }"
        >
          <VExpansionPanelTitle>Responsive</VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-2 pb-2">
              <div class="text-[10px] font-semibold uppercase tracking-widest text-gray-400 mb-2">
                Visibility
              </div>
              <div
                v-for="item in VISIBILITY_ITEMS"
                :key="item.key"
                class="flex items-center justify-between"
              >
                <div class="flex items-center gap-2">
                  <AppIcon :icon="item.icon" class="text-gray-400 text-[16px]!" />
                  <span class="text-[11px] text-gray-700">{{ item.label }}</span>
                </div>
                <VSwitch
                  :model-value="!!responsive[item.key as keyof VisibilityConfig]"
                  hide-details
                  density="compact"
                  inset
                  @update:model-value="patchResponsive({ [item.key]: $event })"
                />
              </div>
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>

        <!-- 7. Accessibility ───────────────────────────────────────────────── -->
        <VExpansionPanel
          value="accessibility"
          :class="{ 'opacity-30 pointer-events-none': !sectionVisible('accessibility') }"
        >
          <VExpansionPanelTitle>Accessibility</VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-4 pb-2">
              <ContrastChecker
                :textColor="typo.color || '#374151'"
                :heroProps="heroProps"
                :elementBg="appearance.background"
              />

              <VAlert
                v-if="h1Count > 0"
                type="warning"
                variant="tonal"
                density="compact"
                class="text-[11px]"
              >
                {{ h1Count }} other block{{ h1Count > 1 ? 's are' : ' is' }} also using H1
              </VAlert>

              <VTextField
                :model-value="a11y.ariaLabel ?? ''"
                label="ARIA label"
                density="compact"
                variant="solo-inverted"
                hide-details
                placeholder="Describe this element for screen readers"
                class="border rounded-xl border-neutral-300 overflow-hidden"
                @update:model-value="patchA11y({ ariaLabel: $event || undefined })"
              />
              <VTextField
                :model-value="a11y.role ?? ''"
                label="Role"
                density="compact"
                variant="solo-inverted"
                hide-details
                placeholder="e.g. heading, banner"
                class="font-mono border rounded-xl border-neutral-300 overflow-hidden"
                @update:model-value="patchA11y({ role: $event || undefined })"
              />
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>
      </VExpansionPanels>
    </div>
  </div>
</template>

<style scoped>
.field-label {
  display: block;
  font-size: 0.75rem;
  color: #4b5563;
  margin-bottom: 0.375rem;
}

.box-input {
  width: 64px;
  flex-shrink: 0;
}
.box-input :deep(input) {
  text-align: center;
  font-size: 11px;
}
</style>
