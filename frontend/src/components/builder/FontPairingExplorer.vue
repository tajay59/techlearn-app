<script setup lang="ts">
import { ref, computed } from 'vue'
import { useFontPairingStore } from '@/stores/fontPairing'
import { useTutorialStore } from '@/stores/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { useAuthStore } from '@/stores/auth'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { apiErrorMessage } from '@/utils/apiError'
import { FONT_OPTIONS, droppedFont, fontName } from '@/utils/tutorialFonts'
import FontPairCard from './FontPairCard.vue'

const open = defineModel<boolean>({ required: true })
useFocusReturn(open)

const pairingStore = useFontPairingStore()
const tutorialStore = useTutorialStore()
const builder = useBuilderStore()
const auth = useAuthStore()
const readOnly = computed(
  () => tutorialStore.current?.status !== 'draft' && !auth.hasRole('editor', 'admin'),
)
const snackbar = ref({ show: false, text: '', color: 'success' as 'success' | 'error' })
function showToast(text: string, color: 'success' | 'error') {
  snackbar.value = { show: true, text, color }
}

const selectedFont = ref('')
const minScore = ref(70)
const flippedSet = ref(new Set<string>())

const applied = computed(() => {
  const theme = tutorialStore.current?.theme
  if (!theme?.heading_font && !theme?.body_font) return null
  return { heading: theme.heading_font ?? '', body: theme.body_font ?? '' }
})

const appliedDropped = computed(() => {
  const names = [applied.value?.heading, applied.value?.body].flatMap(f => droppedFont(f) ?? [])
  const unique = [...new Set(names)]
  return unique.length ? `${unique.join(' and ')} ${unique.length > 1 ? 'are' : 'is'}` : ''
})

// FONT_OPTIONS values are CSS stacks ("Inter, sans-serif") but the pairing map
// is keyed by plain font name ("Inter"). These two maps bridge that gap.
const selectedFontName = computed(
  () => FONT_OPTIONS.find(f => f.value === selectedFont.value)?.label ?? '',
)
const fontCssMap = computed(() => {
  const m = new Map<string, string>()
  for (const f of FONT_OPTIONS) {
    if (f.value) m.set(f.label, f.value)
  }
  return m
})

const results = computed(() => pairingStore.lookup(selectedFontName.value, minScore.value))

function toggleFlip(font: string) {
  if (flippedSet.value.has(font)) {
    flippedSet.value.delete(font)
  } else {
    flippedSet.value.add(font)
  }
  flippedSet.value = new Set(flippedSet.value)
}

async function onApply(heading: string, body: string) {
  const id = builder.tutorialId
  if (!id) return
  try {
    await tutorialStore.updateTheme(id, { heading_font: heading, body_font: body })
    showToast('Fonts applied', 'success')
  } catch (err) {
    showToast(apiErrorMessage(err) ?? 'Failed to apply fonts', 'error')
  }
}
</script>

<template>
  <VDialog v-model="open" max-width="900" scrollable aria-labelledby="font-explorer-title">
    <VCard class="!text-b-ink">
      <div class="flex items-center gap-3 pb-1 pl-6 pr-3 pt-4">
        <h2 id="font-explorer-title" class="display flex-1 text-[17px] font-semibold">
          Font Pairing Explorer
        </h2>
        <button type="button" class="btn-icon" aria-label="Close" @click="open = false">
          <AppIcon icon="close" size="20" />
        </button>
      </div>

      <!-- Fonts aren't versioned; the server applies the rule (utils/details.py) -->
      <VAlert
        v-if="readOnly"
        type="info"
        variant="tonal"
        density="compact"
        class="mx-6 mb-2 flex-none"
      >
        This tutorial has been submitted, so only editors and admins can change its fonts.
      </VAlert>
      <VAlert
        v-else-if="tutorialStore.current?.status === 'published'"
        type="warning"
        variant="tonal"
        density="compact"
        class="mx-6 mb-2 flex-none"
      >
        This tutorial is published. Readers see new fonts as soon as you apply them.
      </VAlert>

      <div class="flex flex-wrap items-center gap-x-6 gap-y-3 px-6 pb-4 pt-2">
        <VAutocomplete
          :model-value="selectedFont || null"
          :items="FONT_OPTIONS.filter(f => f.value)"
          item-title="label"
          item-value="value"
          aria-label="Font"
          placeholder="Select a font…"
          density="compact"
          hide-details
          class="min-w-56 flex-1"
          @update:model-value="v => (selectedFont = v ?? '')"
        >
          <template #item="{ props, item }">
            <VListItem v-bind="props" :style="{ fontFamily: item.value }" />
          </template>
          <template #selection="{ item }">
            <span :style="{ fontFamily: item.value }">{{ item.label }}</span>
          </template>
        </VAutocomplete>
        <div class="flex items-center gap-2.5 text-[13px]">
          <label for="font-min-score" class="text-b-ink2">Min score</label>
          <input
            id="font-min-score"
            v-model.number="minScore"
            type="range"
            min="0"
            max="100"
            step="5"
            class="w-28 accent-brand"
          />
          <span class="w-9 font-mono text-[13px]">{{ minScore }}+</span>
        </div>
      </div>

      <p
        v-if="applied"
        class="flex items-center gap-2 border-t border-b-border px-6 py-2.5 text-[13px] text-b-ink2"
      >
        <AppIcon icon="check_circle" size="16" class="flex-none text-st-success" />
        <span
          >Applied —
          <strong class="font-semibold">{{ fontName(applied.heading) || 'none' }}</strong> (heading)
          +
          <strong class="font-semibold">{{ fontName(applied.body) || 'none' }}</strong> (body)</span
        >
      </p>
      <p
        v-if="appliedDropped"
        class="flex items-start gap-2 bg-st-warning-tint px-6 py-2.5 text-[13px] leading-5 text-st-warning"
      >
        <AppIcon icon="warning_outline" size="16" class="mt-0.5 flex-none" />
        <span>
          {{ appliedDropped }} no longer offered, so readers see a standard font instead. Apply
          another pair to replace {{ applied && appliedDropped.includes(' and ') ? 'them' : 'it' }}.
        </span>
      </p>

      <div class="min-h-52 overflow-y-auto border-t border-b-border bg-b-surface p-6">
        <p v-if="!selectedFont" class="py-12 text-center text-[14px] text-b-muted">
          Select a font to see its pairings
        </p>
        <div
          v-else-if="results.length === 0"
          class="mx-auto max-w-md py-12 text-center text-[14px] leading-6 text-b-muted"
        >
          <template v-if="pairingStore.lookup(selectedFontName).length">
            <p>No pairings found above score {{ minScore }}</p>
            <button type="button" class="btn btn-sm mt-3" @click="minScore = 0">
              Clear filter
            </button>
          </template>
          <p v-else>
            No pairings for {{ selectedFontName }} yet. An admin can add them under Settings, Font
            Pairings.
          </p>
        </div>
        <div v-else class="grid grid-cols-[repeat(auto-fill,minmax(min(100%,17.5rem),1fr))] gap-4">
          <FontPairCard
            v-for="(r, i) in results"
            :key="r.font + i"
            :selected-font="selectedFont"
            :paired-font="fontCssMap.get(r.font) ?? r.font"
            :score="r.score"
            :flipped="flippedSet.has(r.font)"
            @apply="onApply"
            @flip="toggleFlip(r.font)"
          />
        </div>
      </div>
    </VCard>
  </VDialog>

  <VSnackbar v-model="snackbar.show" :color="snackbar.color" :timeout="3000" location="bottom end">
    {{ snackbar.text }}
  </VSnackbar>
</template>
